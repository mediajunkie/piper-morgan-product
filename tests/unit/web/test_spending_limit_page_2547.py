"""Issue 2547: the Settings page "Spending limit" and its two routes.

LAYER: the real ASGI app (``from web.app import app``) through a real TestClient, with
real accounts and real ``account_spend`` rows in the suite's Postgres; a failed read is
forced by replacing the store's ``view``. No browser: the script is checked as source.
DENOMINATOR: no session; the page for an account with no row, with a count, with its
own limit; a failed read (page and route); the words (every sentence from the words
module, CXO's body whole, the card); the read route; a save (applied, read back, said
once it is true); the values that can't be a limit; a failed save; a body that names
another account; another account untouched; a bearer that is not a session token; who
may call the writer. Issue 2651 adds the split under the total: nothing counted; this
account's rows and the remainder; a split that can't be read; no split when the total
can't be read; a label shown as text.
"""

from __future__ import annotations

import re
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from services.auth.container import AuthContainer
from services.llm import account_spend_store as store
from services.llm import account_spend_words as words
from services.llm.spend_cap import ACCOUNT_DEFAULT_CAP_USD, ACCOUNT_WARN_FRACTION
from tests.db_url import local_db_url
from web.app import app

ROOT = Path(__file__).resolve().parents[3]
PAGE = "/settings/spending-limit"
API = "/api/v1/settings/spending-limit"
TEMPLATE = (ROOT / "templates" / "settings_spending_limit.html").read_text(encoding="utf-8")
KW = {"default_cap_usd": ACCOUNT_DEFAULT_CAP_USD, "warn_fraction": ACCOUNT_WARN_FRACTION}

# CXO's body, v3, copied from mail 01M98H67TN.
BODY = (
    "Piper counts what its requests cost on your own keys and stops at about this limit. "
    "The limit is one total for everything Piper runs on your keys. This is Piper's count "
    "of its own requests, not your provider's bill, and two requests at once can run "
    "slightly over. Checking a key when you save it isn't counted, and the limit never "
    "stops it. The limit covers requests made while you're signed in. Check the bill with "
    "your provider."
)


@pytest.fixture(scope="module")
def client():
    if getattr(app.state, "templates", None) is None:
        from fastapi.templating import Jinja2Templates

        app.state.templates = Jinja2Templates(directory=str(ROOT / "templates"))
    return TestClient(app, follow_redirects=False)


def _cookie(user_id: uuid.UUID) -> str:
    return AuthContainer.get_jwt_service().generate_access_token(
        user_id=user_id, user_email=f"p2547_{str(user_id)[:8]}@example.com", scopes=["user"]
    )


class _Db:
    """A separate engine for seeding and reading, as the other real-app tests do."""

    def __init__(self):
        self.engine = create_async_engine(local_db_url(), echo=False)
        self.factory = sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

    async def add_account(self) -> uuid.UUID:
        user_id = uuid.uuid4()
        async with self.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO users (id, username, email, is_active, is_verified, "
                    "created_at, updated_at, role, is_alpha, preferences) "
                    "VALUES (:id, :u, :e, true, true, :now, :now, 'user', true, "
                    "CAST('{}' AS jsonb))"
                ),
                {
                    "id": str(user_id),
                    "u": f"p2547_{str(user_id)[:8]}",
                    "e": f"p2547_{str(user_id)[:8]}@example.com",
                    "now": datetime.now(timezone.utc),
                },
            )
            await s.commit()
        return user_id

    async def cap(self, user_id):
        async with self.factory() as s:
            row = await s.execute(
                text("SELECT cap_usd FROM account_spend WHERE user_id = CAST(:u AS uuid)"),
                {"u": str(user_id)},
            )
            found = row.first()
            return None if found is None or found[0] is None else float(found[0])

    async def close(self, ids):
        async with self.factory() as s:
            for i in ids:
                await s.execute(
                    text("DELETE FROM account_spend WHERE user_id = CAST(:u AS uuid)"),
                    {"u": str(i)},
                )
            await s.execute(
                text("DELETE FROM users WHERE id = ANY(:ids)"), {"ids": [str(i) for i in ids]}
            )
            await s.commit()
        await self.engine.dispose()


@pytest.fixture
async def two():
    db = _Db()
    me = await db.add_account()
    other = await db.add_account()
    try:
        yield db, me, other
    finally:
        await db.close([me, other])


def _call(client, method, path, user_id=None, **kwargs):
    if user_id is not None:
        client.cookies.set("auth_token", _cookie(user_id))
    try:
        return client.request(method, path, **kwargs)
    finally:
        client.cookies.delete("auth_token")


def _visible(html: str) -> str:
    html = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


# ── the auth gate ──


def test_nothing_here_answers_without_a_session(client):
    assert client.get(PAGE).status_code == 401
    assert client.get(API).status_code == 401
    assert client.put(API, json={"limit": 50}).status_code == 401


# ── the page ──


async def test_the_page_for_an_account_with_no_row_shows_the_default_and_zero(client, two):
    _db, me, _other = two
    r = _call(client, "GET", PAGE, me)
    assert r.status_code == 200
    seen = _visible(r.text.replace("&#39;", "'"))
    assert BODY in seen
    assert "Limit for each day" in seen and "Save limit" in seen
    assert "Used so far today: about $0.00" in seen
    assert 'id="limit-input" name="limit" value="10.00"' in r.text


async def test_the_page_shows_the_accounts_own_count_and_limit(client, two):
    _db, me, other = two
    await store.set_cap(str(me), 25)
    await store.add(str(me), await store.current_period_key(str(me)), 1.234, 0.5, **KW)
    await store.add(str(other), await store.current_period_key(str(other)), 7.0, 0.0, **KW)
    r = _call(client, "GET", PAGE, me)
    assert "Used so far today: about $1.73" in r.text
    assert 'value="25.00"' in r.text
    assert "$7.00" not in r.text  # the other account's count


async def test_a_failed_read_shows_no_number_at_all(client, two, monkeypatch):
    _db, me, _other = two

    async def boom(user_id):
        raise RuntimeError("database is down")

    monkeypatch.setattr(store, "view", boom)
    r = _call(client, "GET", PAGE, me)
    assert r.status_code == 200
    assert words.LOAD_FAILED_LINE.replace("'", "&#39;") in r.text
    assert 'id="limit-form"' not in r.text and "Used so far" not in r.text
    assert "10.00" not in r.text


async def test_the_page_never_says_these(client, two):
    _db, me, _other = two
    seen = _visible(_call(client, "GET", PAGE, me).text).lower()
    for word in ("never over", "exact", "guarantee", "your bill", "budget", "coming soon"):
        assert word not in seen, word


# ── issue 2651: where today's count went ──


async def test_the_split_for_an_account_with_nothing_counted(client, two):
    _db, me, _other = two
    seen = _visible(_call(client, "GET", PAGE, me).text.replace("&#39;", "'"))
    assert "Where today's count went" in seen
    assert "Nothing counted yet today." in seen
    assert "Not split by model" not in seen


async def test_the_split_shows_this_accounts_rows_and_what_was_not_split(client, two):
    _db, me, other = two
    today = await store.current_period_key(str(me))
    await store.add(str(me), today, 0.45, 0.0, **KW)
    await store.add_split(str(me), today, "anthropic", "claude-sonnet-4-6", 0.42, 0.0)
    await store.add_split(str(other), today, "openai", "gpt-4o", 7.0, 0.0)
    r = _call(client, "GET", PAGE, me)
    seen = _visible(r.text.replace("&#39;", "'"))
    assert "Used so far today: about $0.45" in seen  # the total is still the headline
    assert "Anthropic, claude-sonnet-4-6: about $0.42" in seen
    assert "Not split by model: about $0.03" in seen
    assert "Nothing counted yet today." not in seen
    assert "gpt-4o" not in r.text and "$7.00" not in r.text  # the other account's row
    assert r.text.index('id="limit-used"') < r.text.index('id="limit-split"')


async def test_a_split_that_cannot_be_read_says_so_and_leaves_the_total(client, two, monkeypatch):
    _db, me, _other = two
    await store.add(str(me), await store.current_period_key(str(me)), 0.45, 0.0, **KW)

    async def boom(user_id, period_key):
        raise RuntimeError("database is down")

    monkeypatch.setattr(store, "split_view", boom)
    r = _call(client, "GET", PAGE, me)
    assert r.status_code == 200
    seen = _visible(r.text.replace("&#39;", "'"))
    assert "Used so far today: about $0.45" in seen
    assert "I couldn't read which provider answered. The total above is still right." in seen
    assert 'id="limit-split-list"' not in r.text and "Not split by model" not in seen


async def test_a_failed_read_of_the_total_shows_no_split_at_all(client, two, monkeypatch):
    _db, me, _other = two

    async def boom(user_id):
        raise RuntimeError("database is down")

    monkeypatch.setattr(store, "view", boom)
    r = _call(client, "GET", PAGE, me)
    assert 'id="limit-split"' not in r.text
    assert "count went" not in r.text and "Nothing counted" not in r.text


async def test_a_model_name_is_shown_as_text(client, two):
    """The label is Piper's own string, but the page still escapes it."""
    _db, me, _other = two
    today = await store.current_period_key(str(me))
    await store.add(str(me), today, 0.10, 0.0, **KW)
    await store.add_split(str(me), today, "anthropic", "<b>m</b>", 0.10, 0.0)
    r = _call(client, "GET", PAGE, me)
    assert "<b>m</b>" not in r.text and "&lt;b&gt;m&lt;/b&gt;" in r.text


def test_every_sentence_on_the_page_comes_from_the_words_module():
    main = TEMPLATE.split("{% block main %}", 1)[1].split("<script>", 1)[0]
    text_nodes = [t.strip() for t in re.findall(r">([^<>{}]+)<", main) if t.strip()]
    assert text_nodes == ["$"]  # the currency sign before the field, and nothing else
    for name in (
        "PAGE_TITLE",
        "PAGE_BODY",
        "LOAD_FAILED_LINE",
        "FIELD_LABEL",
        "SAVE_BUTTON",
        "SPLIT_HEADING",
        "SPLIT_FAILED_LINE",
    ):
        assert f"words.{name}" in TEMPLATE, name
    assert words.PAGE_BODY == BODY


def test_the_script_shows_only_what_the_server_sent():
    script = TEMPLATE.split("<script>", 1)[1]
    assert "fetch('/api/v1/settings/spending-limit'" in script and "method: 'PUT'" in script
    assert "JSON.stringify({ limit: input.value.trim() })" in script  # the number, nothing else
    assert "body.message" in script and "body.used_line" in script
    assert "input.value = saved" in script  # a failure puts the field back
    # CXO (mail 01M98KARY1): a save whose answer was lost says neither "saved" nor "it
    # is still $X", and never the line about reading the limit.
    assert "words.SAVE_UNCONFIRMED_LINE | tojson" in script
    assert "LOAD_FAILED_LINE" not in script
    assert words.SAVE_UNCONFIRMED_LINE == (
        "I couldn't confirm that your limit was saved. "
        "Reload this page to see the limit in force."
    )
    for written_here in ("Limit saved", "couldn't save", "Used so far"):
        assert written_here not in script, written_here


def test_the_settings_page_links_to_it(client):
    r = _call(client, "GET", "/settings", uuid.uuid4())
    assert r.status_code == 200
    assert 'href="/settings/spending-limit"' in r.text
    assert (
        words.CARD_DESCRIPTION.replace("'", "&#39;") in r.text or words.CARD_DESCRIPTION in r.text
    )


# ── the read route ──


async def test_the_read_route_says_what_the_page_says(client, two):
    _db, me, _other = two
    await store.add(str(me), await store.current_period_key(str(me)), 2.0, 0.0, **KW)
    body = _call(client, "GET", API, me).json()
    assert body == {
        "limit": 10.0,
        "is_default": True,
        "used_line": "Used so far today: about $2.00",
        "field_label": "Limit for each day",
    }


async def test_a_failed_read_is_an_error_not_a_default(client, two, monkeypatch):
    _db, me, _other = two

    async def boom(user_id):
        raise RuntimeError("database is down")

    monkeypatch.setattr(store, "view", boom)
    r = _call(client, "GET", API, me)
    assert (r.status_code, r.json()["detail"]) == (503, words.LOAD_FAILED_LINE)


# ── the save route ──


async def test_a_save_is_applied_read_back_and_then_said(client, two):
    db, me, other = two
    r = _call(client, "PUT", API, me, json={"limit": "25.5"})
    assert r.status_code == 200
    body = r.json()
    assert (body["saved"], body["limit"], body["is_default"]) == (True, 25.5, False)
    assert body["message"] == "Limit saved. It applies from your next message."
    assert await db.cap(me) == 25.5
    assert await db.cap(other) is None
    # and the cap the next call reads is the new one
    assert (await store.read(str(me), await store.current_period_key(str(me)))).cap_usd == 25.5


@pytest.mark.parametrize("bad", [0, -5, "abc", "", None, 10_000.01, [5], {"a": 1}, True])
async def test_a_value_that_cannot_be_a_limit_changes_nothing_and_says_what_it_still_is(
    client, two, bad
):
    db, me, _other = two
    await store.set_cap(str(me), 40)
    r = _call(client, "PUT", API, me, json={"limit": bad})
    body = r.json()
    assert (r.status_code, body["saved"], body["limit"]) == (200, False, 40.0)
    assert body["message"] == "I couldn't save that limit. It is still $40.00. Please try again."
    assert await db.cap(me) == 40.0


async def test_a_save_that_fails_says_so_and_changes_nothing(client, two, monkeypatch):
    db, me, _other = two

    async def boom(user_id, cap):
        raise RuntimeError("database is down")

    monkeypatch.setattr(store, "set_cap", boom)
    r = _call(client, "PUT", API, me, json={"limit": 50})
    body = r.json()
    assert (r.status_code, body["saved"], body["limit"]) == (200, False, 10.0)
    assert body["message"] == "I couldn't save that limit. It is still $10.00. Please try again."
    assert await db.cap(me) is None


async def test_a_failed_save_that_cannot_read_the_limit_back_gives_no_figure(
    client, two, monkeypatch
):
    """CXO (mail 01M98HWGWR): the figure is the limit read back from the row; if the row
    can't be read, the count-unreadable line and no figure."""
    _db, me, _other = two
    real_view, calls = store.view, {"n": 0}

    async def view_then_fail(user_id):
        calls["n"] += 1
        if calls["n"] > 1:
            raise RuntimeError("database is down")
        return await real_view(user_id)

    monkeypatch.setattr(store, "view", view_then_fail)
    r = _call(client, "PUT", API, me, json={"limit": "abc"})
    assert (r.status_code, r.json()["detail"]) == (503, words.LOAD_FAILED_LINE)
    assert "$" not in r.text


async def test_a_body_that_names_an_account_is_refused_and_writes_nothing(client, two):
    """HOST's condition 4: no account id is taken from the request body."""
    db, me, other = two
    for extra in ({"account_id": str(other)}, {"user_id": str(other)}):
        r = _call(client, "PUT", API, me, json={"limit": 99, **extra})
        assert r.status_code == 422
    assert await db.cap(me) is None and await db.cap(other) is None


async def test_one_account_cannot_change_anothers(client, two):
    db, me, other = two
    await store.set_cap(str(other), 15)
    assert _call(client, "PUT", API, me, json={"limit": 500}).status_code == 200
    assert await db.cap(other) == 15.0 and await db.cap(me) == 500.0


async def test_a_bearer_that_is_not_a_session_token_cannot_read_or_write(client, two):
    """An MCP or connector caller holds an opaque access token, not this app's session
    token. Such a bearer gets no account here."""
    db, me, _other = two
    for bearer in ("pm_mcp_0123456789abcdef0123456789abcdef", "not.a.jwt", ""):
        headers = {"Authorization": f"Bearer {bearer}"}
        assert client.put(API, json={"limit": 50}, headers=headers).status_code == 401
        assert client.get(API, headers=headers).status_code == 401
    assert await db.cap(me) is None


def test_no_chat_handler_model_path_or_mcp_tool_can_change_a_limit():
    """The only caller of the limit's writer is the save route. Chat text, a model's
    output, an MCP tool, a connector and an agent have no path to it."""

    def _files(pattern):
        return sorted(
            subprocess.run(
                ["git", "grep", "-l", "-E", pattern, "--", "services", "web", "cli", "main.py"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            ).stdout.split()
        )

    assert _files(r"set_cap\(") == [
        "services/llm/account_spend_store.py",
        "web/api/routes/spending_limit.py",
    ]
    # the one SQL statement that writes the limit column
    assert _files(r"cap_usd = CAST") == ["services/llm/account_spend_store.py"]
    # who imports the store at all: the cap, this page and its routes
    assert _files(r"import account_spend_store") == [
        "services/llm/spend_cap.py",
        "web/api/routes/spending_limit.py",
        "web/api/routes/ui.py",
    ]
