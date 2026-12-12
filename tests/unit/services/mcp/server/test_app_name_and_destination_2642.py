"""Issue 2642 (HOST and CXO, 2026-12-12): bounds on a registering app's name, and the consent
page states where an approval sends the person.

LAYER: alpha's real app over ASGI with the in-memory store the OAuth unit tests use (their
fixtures are imported), and the two pure functions directly. Not a browser; nothing served.
"""

from __future__ import annotations

import html
import re
from urllib.parse import urlsplit

import pytest

from services.mcp.server.oauth_provider import MAX_CLIENT_NAME_LENGTH
from tests.unit.services.mcp.server.test_oauth_as_unit4 import (  # noqa: F401  (fixtures)
    _CONSENT_TOKEN_RE,
    USER_A,
    _consent,
    _every_account_is_listed,
    _get_consent_page,
    _pkce,
    _register_client,
    _reset_sse_starlette_loop_singleton,
    _rows,
    alpha_client,
    store,
    wired,
)
from web.routers import mcp_oauth
from web.routers.mcp_oauth import redirect_destination

pytestmark = pytest.mark.asyncio

_LINE = re.compile(r"<p>If you approve, it sends you back to (.*?)</p>", re.S)


class TestTheNameCap:
    async def test_a_name_over_the_cap_is_refused_and_nothing_is_stored(self, wired) -> None:
        from services.database.models import MCPOAuthClient

        async with alpha_client() as client:
            resp = await client.post(
                mcp_oauth.REGISTER_PATH,
                json={
                    "redirect_uris": ["https://app.test/cb"],
                    "client_name": "n" * (MAX_CLIENT_NAME_LENGTH + 1),
                },
            )
        assert resp.status_code == 400, resp.text
        assert resp.json()["error"] == "invalid_client_metadata"
        assert str(MAX_CLIENT_NAME_LENGTH) in resp.json()["error_description"]
        assert await _rows(wired[0], MCPOAuthClient) == []

    async def test_a_name_at_the_cap_and_no_name_both_register(self, wired) -> None:
        async with alpha_client() as client:
            await _register_client(client, name="n" * MAX_CLIENT_NAME_LENGTH)
            resp = await client.post(
                mcp_oauth.REGISTER_PATH, json={"redirect_uris": ["https://app.test/cb"]}
            )
        assert resp.status_code == 201, resp.text

    @pytest.mark.parametrize(
        "hidden",
        ["\u202e", "\u200d", "\u200b", "\x07", "\n"],
        ids=["right-to-left-override", "zero-width-joiner", "zero-width-space", "bell", "newline"],
    )
    async def test_a_name_with_a_control_or_format_character_is_refused(
        self, wired, hidden
    ) -> None:
        from services.database.models import MCPOAuthClient

        async with alpha_client() as client:
            resp = await client.post(
                mcp_oauth.REGISTER_PATH,
                json={"redirect_uris": ["https://app.test/cb"], "client_name": f"My{hidden}App"},
            )
        assert resp.status_code == 400, resp.text
        assert resp.json()["error"] == "invalid_client_metadata"
        assert "control or formatting" in resp.json()["error_description"]
        assert await _rows(wired[0], MCPOAuthClient) == []

    async def test_ordinary_names_in_other_scripts_and_with_marks_still_register(
        self, wired
    ) -> None:
        async with alpha_client() as client:
            for name in [
                "Caf\u00e9 Notes",
                "\u65e5\u672c\u8a9e\u30a2\u30d7\u30ea",
                'A & B\'s "tool"',
            ]:
                await _register_client(client, name=name)

    async def test_an_address_with_a_user_name_before_the_host_is_refused(self, wired) -> None:
        from services.database.models import MCPOAuthClient

        async with alpha_client() as client:
            resp = await client.post(
                mcp_oauth.REGISTER_PATH,
                json={"redirect_uris": ["https://familiar.test@other.test/cb"]},
            )
        assert resp.status_code == 400, resp.text
        assert resp.json()["error"] == "invalid_redirect_uri"
        assert await _rows(wired[0], MCPOAuthClient) == []


class TestRedirectDestination:
    """The pure function: HOST's five rulings."""

    def test_the_host_comes_from_the_parser_not_from_the_text(self) -> None:
        assert redirect_destination("https://familiar.test@other.test/cb") == (
            "other.test",
            False,
            False,
        )
        assert redirect_destination("https://a.test/cb?next=https://b.test") == (
            "a.test",
            False,
            False,
        )

    def test_a_port_that_is_not_the_schemes_own_is_shown(self) -> None:
        assert redirect_destination("https://app.test:8443/cb") == ("app.test:8443", False, False)
        assert redirect_destination("https://app.test:443/cb") == ("app.test", False, False)

    def test_this_computer_is_recognised_in_its_three_forms(self) -> None:
        assert redirect_destination("http://localhost:33418/cb") == ("localhost:33418", True, False)
        assert redirect_destination("http://127.0.0.1:5000/cb") == ("127.0.0.1:5000", True, False)
        assert redirect_destination("http://[::1]:5000/cb") == ("[::1]:5000", True, False)

    def test_an_international_name_is_shown_in_its_ascii_form(self) -> None:
        assert redirect_destination("https://b\u00fccher.test/cb") == (
            "xn--bcher-kva.test",
            False,
            False,
        )
        assert redirect_destination("https://xn--bcher-kva.test/cb") == (
            "xn--bcher-kva.test",
            False,
            False,
        )

    def test_a_long_host_is_shown_whole(self) -> None:
        host = ".".join(["a" * 60] * 4) + ".test"
        assert redirect_destination(f"https://{host}/cb") == (host, False, False)

    def test_plain_http_elsewhere_says_so_and_no_host_raises(self) -> None:
        assert redirect_destination("http://old.test/cb") == ("old.test", False, True)
        assert mcp_oauth._destination_html("http://old.test/cb") == (
            "<p>If you approve, it sends you back to <code>old.test</code>, "
            "over a connection that is not secure.</p>"
        )
        # CXO: only plain http is called not secure; another scheme with a host is not.
        assert redirect_destination("myapp://example.test/cb") == ("example.test", False, False)
        assert mcp_oauth._destination_html("myapp://example.test/cb") == (
            "<p>If you approve, it sends you back to <code>example.test</code>.</p>"
        )
        with pytest.raises(ValueError):
            redirect_destination("myapp:/cb")


class TestTheConsentPageStatesTheDestination:
    @pytest.mark.parametrize(
        "redirect_uri, local",
        [
            ("https://chatgpt.test/oauth/callback", False),
            ("http://localhost:33418/callback", True),
            ("https://xn--bcher-kva.test/cb", False),
        ],
    )
    async def test_the_host_on_the_page_is_the_host_the_approval_redirects_to(
        self, wired, redirect_uri, local
    ) -> None:
        async with alpha_client(cookie_user=USER_A) as client:
            registration = await _register_client(client, redirect_uri=redirect_uri)
            _verifier, challenge = _pkce()
            page = await _get_consent_page(
                client,
                client_id=registration["client_id"],
                challenge=challenge,
                redirect_uri=redirect_uri,
                state="st",
            )
            assert page.status_code == 200, page.text
            line = _LINE.search(page.text)
            assert line, "the destination sentence is on the page"
            shown = html.unescape(re.search(r"<code>(.*?)</code>", line.group(1)).group(1))
            assert ("an app on this computer" in line.group(1)) is local
            # CXO: directly under the heading, before the list of what it can read.
            assert (
                page.text.index("</h1>")
                < line.start()
                < page.text.index("If you approve, it will be able to read:")
            )
            approved = await _consent(
                client,
                client_id=registration["client_id"],
                challenge=challenge,
                redirect_uri=redirect_uri,
                state="st",
                consent_token=_CONSENT_TOKEN_RE.search(page.text).group(1),
            )
        assert approved.status_code == 302, approved.text
        went_to = urlsplit(approved.headers["location"])
        assert went_to.netloc == shown, "the page names the host the redirect uses"

    async def test_an_address_with_no_usable_host_gets_no_consent_page(
        self, wired, monkeypatch
    ) -> None:
        def _no_host(_uri: str):
            raise ValueError("no host")

        monkeypatch.setattr(mcp_oauth, "redirect_destination", _no_host)
        async with alpha_client(cookie_user=USER_A) as client:
            registration = await _register_client(client)
            _verifier, challenge = _pkce()
            page = await _get_consent_page(
                client,
                client_id=registration["client_id"],
                challenge=challenge,
                redirect_uri="https://chatgpt.test/oauth/callback",
                state="st",
            )
        assert page.status_code == 400
        assert page.json()["error"] == "invalid_request"

    async def test_the_line_is_escaped_and_the_not_offered_page_has_none(self) -> None:
        line = mcp_oauth._destination_html("https://app.test/cb")
        assert line == "<p>If you approve, it sends you back to <code>app.test</code>.</p>"
        assert "sends you back" not in mcp_oauth._NOT_OFFERED_PAGE
