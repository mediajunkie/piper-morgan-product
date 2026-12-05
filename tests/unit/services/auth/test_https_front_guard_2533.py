"""Issue 2533: a self-hosted copy never listens on a network address over plain HTTP.

Arch's ruling and HOST's guard shapes (2026-12-05); CXO's three lines, final. The guard
(``services/auth/https_front.py``) refuses a non-loopback bind on a self-hosted copy unless
the owner set ``PIPER_HTTPS_FRONT=1`` AND ``PIPER_BASE_URL`` parses to an https address.
With the opt-in set, both session cookies carry ``Secure`` whatever the request says.

LAYER: the guard's functions called directly; ``main.py`` in a child process (the 2474
file's pattern), so the refusal is seen as an exit code and a line on stderr; the cookie
helper with a real Starlette request and response.
DENOMINATOR: hosted and loopback (never refused); the three refusals in their order; the
opt-in's exact value; the base URL's parsed scheme, including a URL with userinfo and one
with https only in its path; no value printed by any line; both cookies; main.py for each
case; the setting appears in no shipped file.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from starlette.requests import Request
from starlette.responses import Response

from services.auth import https_front as hf
from services.auth.session_cookies import (
    AUTH_COOKIE,
    REFRESH_COOKIE,
    is_https_request,
    set_session_cookies,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
WIDE = ["0.0.0.0", "::", "192.168.1.20", "10.0.0.5", "piper.local", "", "example.com"]
LOOPBACK = ["127.0.0.1", "localhost", "::1", "[::1]", "127.0.0.53", "LOCALHOST"]
SECRET = "hunter2-do-not-print"


@pytest.fixture
def self_hosted(monkeypatch):
    monkeypatch.setattr(hf, "is_hosted_deployment", lambda: False)
    monkeypatch.delenv(hf.SETTING, raising=False)
    monkeypatch.delenv(hf.BASE_URL_SETTING, raising=False)


# ── when it refuses ──


@pytest.mark.parametrize("host", LOOPBACK)
def test_a_loopback_bind_is_never_refused_whatever_the_settings(self_hosted, monkeypatch, host):
    assert hf.startup_refusal(host) is None
    monkeypatch.setenv(hf.SETTING, "yes")  # even a wrong value: a loopback bind needs nothing
    monkeypatch.setenv(hf.BASE_URL_SETTING, "http://localhost:8001")
    assert hf.startup_refusal(host) is None


@pytest.mark.parametrize("host", WIDE)
def test_a_hosted_deployment_is_never_refused(monkeypatch, host):
    monkeypatch.setattr(hf, "is_hosted_deployment", lambda: True)
    monkeypatch.delenv(hf.SETTING, raising=False)
    assert hf.startup_refusal(host) is None


@pytest.mark.parametrize("host", WIDE)
def test_a_wide_bind_with_no_opt_in_is_refused(self_hosted, host):
    assert hf.startup_refusal(host) == hf.REFUSED_NO_OPT_IN_LINE


@pytest.mark.parametrize("value", ["true", "yes", "on", "0", "2", "1 1", "TRUE", "01"])
def test_a_value_other_than_one_is_off_and_gets_its_own_line(self_hosted, monkeypatch, value):
    monkeypatch.setenv(hf.SETTING, value)
    monkeypatch.setenv(hf.BASE_URL_SETTING, "https://piper.example")
    assert hf.requested() is False
    assert hf.startup_refusal("0.0.0.0") == hf.REFUSED_SET_BUT_NOT_ONE_LINE


@pytest.mark.parametrize(
    "base_url",
    [
        None,
        "",
        "http://localhost:8001",
        "http://piper.example",
        "piper.example",
        "//piper.example",
        "ftp://piper.example",
        "http://piper.example/https://",
        "http://https://piper.example",
        f"http://owner:{SECRET}@piper.example/https://x",
        "https",
    ],
)
def test_the_opt_in_without_an_https_base_url_is_refused(self_hosted, monkeypatch, base_url):
    monkeypatch.setenv(hf.SETTING, "1")
    if base_url is not None:
        monkeypatch.setenv(hf.BASE_URL_SETTING, base_url)
    assert hf.base_url_is_https() is False
    assert hf.startup_refusal("0.0.0.0") == hf.REFUSED_BASE_URL_NOT_HTTPS_LINE


@pytest.mark.parametrize(
    "base_url",
    [
        "https://piper.example",
        "HTTPS://Piper.Example/",
        "  https://piper.tailnet.example:8443/app  ",
        f"https://owner:{SECRET}@piper.example",
    ],
)
def test_the_opt_in_with_an_https_base_url_starts(self_hosted, monkeypatch, base_url):
    monkeypatch.setenv(hf.SETTING, "1")
    monkeypatch.setenv(hf.BASE_URL_SETTING, base_url)
    assert hf.base_url_is_https() is True
    for host in WIDE:
        assert hf.startup_refusal(host) is None


def test_the_scheme_is_parsed_not_matched_as_a_prefix():
    import inspect

    src = inspect.getsource(hf.base_url_is_https)
    assert "urlsplit(" in src and ".scheme" in src
    assert "startswith" not in src


# ── what the lines say, and what they never print ──


def test_the_three_lines_are_cxos():
    assert hf.REFUSED_NO_OPT_IN_LINE == (
        "Piper didn't start: PIPER_HOST is set to a network address, and without HTTPS "
        "your sign-in would cross the network in the clear. To serve it to other people, "
        "put an HTTPS front in front of Piper and set PIPER_HTTPS_FRONT=1. The guide's "
        '"Serving it to a team" section says how. To use Piper only on this machine, '
        "remove PIPER_HOST."
    )
    # HOST's ruling on the Docker finding (2026-12-05): a container reads as hosted and is
    # never refused, so the line does not send a container's owner to the opt-in.
    assert "container" not in hf.REFUSED_NO_OPT_IN_LINE
    assert hf.REFUSED_BASE_URL_NOT_HTTPS_LINE == (
        "Piper didn't start: PIPER_HTTPS_FRONT says HTTPS ends in front of Piper, but "
        'PIPER_BASE_URL doesn\'t start with "https://". Set PIPER_BASE_URL to the https:// '
        "address people will use."
    )
    assert hf.REFUSED_SET_BUT_NOT_ONE_LINE == (
        "Piper didn't start: PIPER_HTTPS_FRONT is set, but only the value 1 turns it on, "
        "so Piper counts it as off. Set it to 1, or remove it."
    )


def test_no_refusal_prints_a_value(self_hosted, monkeypatch):
    """HOST: not the setting's value, not the base URL's host, path or userinfo."""
    monkeypatch.setenv(hf.SETTING, "1")
    monkeypatch.setenv(hf.BASE_URL_SETTING, f"http://owner:{SECRET}@secret-host.example/p")
    line = hf.startup_refusal("0.0.0.0")
    assert line == hf.REFUSED_BASE_URL_NOT_HTTPS_LINE
    for leak in (SECRET, "secret-host", "owner:"):
        assert leak not in line
    monkeypatch.setenv(hf.SETTING, "a-wrong-value-nobody-should-see")
    assert "a-wrong-value" not in hf.startup_refusal("0.0.0.0")
    for constant in (
        hf.REFUSED_NO_OPT_IN_LINE,
        hf.REFUSED_BASE_URL_NOT_HTTPS_LINE,
        hf.REFUSED_SET_BUT_NOT_ONE_LINE,
    ):
        assert "{" not in constant and "%s" not in constant  # no slot a value could fill


def test_the_opt_in_is_set_in_no_shipped_file():
    """HOST's shape 3: no example env, no default, no compose file turns it on."""
    out = subprocess.run(
        ["git", "grep", "-l", "PIPER_HTTPS_FRONT", "--", "."],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
    ).stdout.split()
    allowed_prefixes = ("services/auth/", "tests/", "main.py", "docs/", "dev/", "mailboxes/")
    assert [p for p in out if not p.startswith(allowed_prefixes)] == []
    assert not any(p.endswith((".env", ".env.example", ".yml", ".yaml", ".toml")) for p in out)


# ── the cookies ──


def _request(scheme="http", forwarded=None):
    headers = [(b"host", b"127.0.0.1:8001")]
    if forwarded is not None:
        headers.append((b"x-forwarded-proto", forwarded.encode()))
    return Request(
        {"type": "http", "scheme": scheme, "headers": headers, "path": "/", "method": "GET"}
    )


def _cookie_flags(request):
    response = Response()
    set_session_cookies(response, request, access_token="a", refresh_token="r")
    cookies = [v.decode() for k, v in response.raw_headers if k == b"set-cookie"]
    by_name = {c.split("=", 1)[0]: c.lower() for c in cookies}
    return {name: "secure" in by_name[name] for name in (AUTH_COOKIE, REFRESH_COOKIE)}


def test_with_the_opt_in_both_cookies_are_secure_whatever_the_request_says(monkeypatch):
    monkeypatch.setenv(hf.SETTING, "1")
    for request in (_request("http"), _request("http", "http"), _request("https")):
        assert is_https_request(request) is True
        assert _cookie_flags(request) == {AUTH_COOKIE: True, REFRESH_COOKIE: True}


@pytest.mark.parametrize("value", [None, "", "true", "0"])
def test_without_the_opt_in_the_cookies_follow_the_request_as_before(monkeypatch, value):
    if value is None:
        monkeypatch.delenv(hf.SETTING, raising=False)
    else:
        monkeypatch.setenv(hf.SETTING, value)
    assert _cookie_flags(_request("http")) == {AUTH_COOKIE: False, REFRESH_COOKIE: False}
    assert _cookie_flags(_request("http", "https")) == {AUTH_COOKIE: True, REFRESH_COOKIE: True}
    assert _cookie_flags(_request("https")) == {AUTH_COOKIE: True, REFRESH_COOKIE: True}
    assert _cookie_flags(_request("https", "http")) == {AUTH_COOKIE: False, REFRESH_COOKIE: False}


# ── main.py ──

_MAIN_CHILD = """
import sys
sys.argv = ["main.py", "--no-browser"]
import main
main.refuse_unsafe_owner_first_signup(main.PIPER_HOST)
main.refuse_plain_http_network_bind(main.PIPER_HOST)
print("STARTED")
"""
_STRIPPED = {
    "FLY_APP_NAME",
    "PIPER_ENVIRONMENT",
    "PIPER_HOST",
    "PIPER_OWNER_FIRST_SIGNUP",
    "PIPER_HTTPS_FRONT",
    "PIPER_BASE_URL",
}


def _run_main(extra_env: dict) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if k not in _STRIPPED}
    env.update(extra_env)
    return subprocess.run(
        [sys.executable, "-c", _MAIN_CHILD],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


@pytest.mark.skipif(os.path.exists("/.dockerenv"), reason="the child would read as hosted")
class TestMainPy:
    def test_the_default_bind_starts(self):
        out = _run_main({})
        assert out.returncode == 0, out.stderr
        assert "STARTED" in out.stdout

    def test_a_wide_bind_is_refused_with_the_named_line(self):
        out = _run_main({"PIPER_HOST": "0.0.0.0"})
        assert out.returncode == 1
        assert hf.REFUSED_NO_OPT_IN_LINE in out.stderr
        assert "STARTED" not in out.stdout

    def test_the_opt_in_with_an_http_base_url_is_refused_and_prints_no_value(self):
        out = _run_main(
            {
                "PIPER_HOST": "0.0.0.0",
                "PIPER_HTTPS_FRONT": "1",
                "PIPER_BASE_URL": f"http://owner:{SECRET}@piper.example",
            }
        )
        assert out.returncode == 1
        assert hf.REFUSED_BASE_URL_NOT_HTTPS_LINE in out.stderr
        assert SECRET not in out.stderr and SECRET not in out.stdout

    def test_a_value_other_than_one_is_refused_on_a_wide_bind(self):
        out = _run_main({"PIPER_HOST": "0.0.0.0", "PIPER_HTTPS_FRONT": "true"})
        assert out.returncode == 1
        assert hf.REFUSED_SET_BUT_NOT_ONE_LINE in out.stderr

    def test_the_opt_in_with_an_https_base_url_starts_on_a_wide_bind(self):
        out = _run_main(
            {
                "PIPER_HOST": "0.0.0.0",
                "PIPER_HTTPS_FRONT": "1",
                "PIPER_BASE_URL": "https://piper.example",
            }
        )
        assert out.returncode == 0, out.stderr
        assert "STARTED" in out.stdout

    def test_a_hosted_signal_on_a_wide_bind_starts_as_before(self):
        out = _run_main({"PIPER_HOST": "0.0.0.0", "PIPER_ENVIRONMENT": "production"})
        assert out.returncode == 0, out.stderr
        assert "STARTED" in out.stdout

    def test_main_calls_the_guard_before_anything_is_served(self):
        src = (REPO_ROOT / "main.py").read_text()
        body = src[src.index("async def main():") :]
        assert body.index("refuse_plain_http_network_bind(PIPER_HOST)") < body.index("uvicorn")
