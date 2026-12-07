"""Issue 2135, ADR-086: the "What Piper may do" page and its two API routes.

LAYER: the real ASGI app (``from web.app import app``) through a real TestClient: the
real auth middleware and ``get_current_user``, a real token from the app's own JWT
service, the real routes, the real template on disk, and real Postgres rows (the
account, its declared working mode, its audit rows). The page's JavaScript is NOT run
(that needs a browser); what it sends and reads is pinned as source.
DENOMINATOR: the auth gate (page and both routes); the page for an account with the
row off, for one with it on, and when the read fails; the words that must not appear
with the delete promise (pinned true in test_delete_still_asks_2135.py); the Settings card; the read route;
turning off (the reply, the stored mode, the record, a second press, a failure); what
is not offered (no turn-on route, no route for a row that is not shown); and HOST's
writer pins (another account, an MCP-style bearer, and no caller outside this route).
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
from services.trust import grant_words, grants
from tests.db_url import local_db_url
from web.app import app

ROOT = Path(__file__).resolve().parents[3]
PAGE = "/settings/what-piper-may-do"
API = "/api/v1/settings/grants"
CAPABILITY = "act_without_asking"
TEMPLATE = (ROOT / "templates" / "settings_what_piper_may_do.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def client():
    if getattr(app.state, "templates", None) is None:
        from fastapi.templating import Jinja2Templates

        app.state.templates = Jinja2Templates(directory=str(ROOT / "templates"))
    return TestClient(app, follow_redirects=False)


def _cookie(user_id: uuid.UUID) -> str:
    return AuthContainer.get_jwt_service().generate_access_token(
        user_id=user_id, user_email=f"w2135_{str(user_id)[:8]}@example.com", scopes=["user"]
    )


class _Db:
    """A separate engine for seeding and reading, as the other real-app tests do."""

    def __init__(self):
        self.engine = create_async_engine(local_db_url(), echo=False)
        self.factory = sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)

    async def add_account(self, mode=None) -> uuid.UUID:
        user_id = uuid.uuid4()
        prefs = "{}" if mode is None else '{"working_mode": "%s"}' % mode
        async with self.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO users (id, username, email, is_active, is_verified, "
                    "created_at, updated_at, role, is_alpha, preferences) "
                    "VALUES (:id, :u, :e, true, true, :now, :now, 'user', true, "
                    "CAST(:p AS jsonb))"
                ),
                {
                    "id": str(user_id),
                    "u": f"w2135_{str(user_id)[:8]}",
                    "e": f"w2135_{str(user_id)[:8]}@example.com",
                    "now": datetime.now(timezone.utc),
                    "p": prefs,
                },
            )
            await s.commit()
        return user_id

    async def mode(self, user_id) -> str | None:
        async with self.factory() as s:
            row = await s.execute(
                text("SELECT preferences->>'working_mode' FROM users WHERE id = :u"),
                {"u": str(user_id)},
            )
            return row.scalar_one_or_none()

    async def audit(self, user_id) -> list:
        async with self.factory() as s:
            rows = await s.execute(
                text(
                    "SELECT action, resource_id, details->>'how' FROM audit_logs "
                    "WHERE user_id = :u AND event_type = 'grant'"
                ),
                {"u": str(user_id)},
            )
            return [tuple(r) for r in rows.all()]

    async def close(self, ids):
        async with self.factory() as s:
            await s.execute(
                text("DELETE FROM users WHERE id = ANY(:ids)"), {"ids": [str(i) for i in ids]}
            )
            await s.commit()
        await self.engine.dispose()


@pytest.fixture
async def two():
    """Account ``on`` has said "just do things directly"; account ``off`` has not."""
    db = _Db()
    on = await db.add_account("execute")
    off = await db.add_account()
    try:
        yield db, on, off
    finally:
        await db.close([on, off])


def _get(client, path, user_id=None, **kwargs):
    if user_id is not None:
        client.cookies.set("auth_token", _cookie(user_id))
    try:
        return client.get(path, **kwargs)
    finally:
        client.cookies.delete("auth_token")


def _post(client, path, user_id=None, **kwargs):
    if user_id is not None:
        client.cookies.set("auth_token", _cookie(user_id))
    try:
        return client.post(path, **kwargs)
    finally:
        client.cookies.delete("auth_token")


# ── the auth gate ──


def test_nothing_here_answers_without_a_session(client):
    assert client.get(PAGE).status_code == 401
    assert client.get(API).status_code == 401
    assert client.post(f"{API}/{CAPABILITY}/turn-off").status_code == 401


# ── the page ──


async def test_the_page_for_an_account_with_nothing_on(client, two):
    _db, _on, off = two
    r = _get(client, PAGE, off)
    assert r.status_code == 200, r.text[:300]
    body = r.text
    assert "<h1>What Piper may do</h1>" in body
    assert (
        "This is what Piper may do without being asked. Anything not listed, Piper "
        "doesn&#39;t do. Piper will still always ask before deleting or cancelling your "
        "to-dos and reminders, or unlinking a repository." in body
    )
    assert body.count('class="grant-row"') == 1  # one row: the one a person can meet
    assert "<h2>Doing routine things without asking first</h2>" in body
    assert (
        "Piper may do small routine changes without checking with you each time. It will "
        "still always ask before deleting or cancelling your to-dos and reminders, or "
        "unlinking a repository." in body
    )
    assert '<p class="grant-state" data-role="state">Off</p>' in body
    assert "You can&#39;t turn this on from here right now." in body
    assert 'data-role="turn-off"' not in body.split("<script>")[0]  # no button when off
    assert "Turn on" not in body
    assert "Apps you&#39;ve connected to Piper, such as Claude, are managed under" in body
    assert 'href="/settings/connected-apps"' in body


async def test_the_page_for_an_account_that_said_just_do_things_directly(client, two):
    _db, on, _off = two
    body = _get(client, PAGE, on).text
    assert '<p class="grant-state" data-role="state">On</p>' in body
    assert "Piper has been doing this since you said so." in body
    assert (
        '<button type="button" class="grant-turn-off" data-role="turn-off">Turn off</button>'
        in (body)
    )
    assert "You can&#39;t turn this on from here right now." not in body


async def test_a_failed_read_shows_no_state_at_all(client, two, monkeypatch):
    _db, on, _off = two

    async def _away(user_id):
        raise RuntimeError("database is away")

    monkeypatch.setattr(grants, "list_grants", _away)
    r = _get(client, PAGE, on)
    assert r.status_code == 200
    body = r.text
    assert "I couldn&#39;t read what Piper may do just now, so nothing is shown here." in body
    assert 'class="grant-row"' not in body
    assert 'data-role="state"' not in body.split("<script>")[0]


async def test_the_page_never_says_these(client, two):
    """CXO's list of words that must not appear."""
    db, on, off = two
    for user in (on, off):
        visible = re.sub(
            r"<script.*?</script>|<style.*?</style>", "", _get(client, PAGE, user).text, flags=re.S
        )
        visible = re.sub(r"<[^>]+>", " ", visible).lower()
        for word in ("trust level", "trust stage", "score", "earned", "autonomy", "coming soon"):
            assert word not in visible, word
        assert "deleting anything" not in visible  # the promise is narrower than that


def test_every_sentence_on_the_page_comes_from_the_words_module():
    """The template writes no sentence of its own, so the page and the API agree."""
    main = TEMPLATE.split("{% block main %}", 1)[1].split("<script>", 1)[0]
    text_nodes = [t.strip() for t in re.findall(r">([^<>{}]+)<", main) if t.strip()]
    assert text_nodes == ["Connected apps"]  # the link's own label, and nothing else
    for name in ("PAGE_TITLE", "PAGE_INTRO", "LOAD_FAILED_LINE", "CONNECTED_APPS_LINE"):
        assert f"words.{name}" in TEMPLATE, name


def test_the_script_shows_only_what_the_server_sent():
    script = TEMPLATE.split("<script>", 1)[1]
    assert (
        "'/api/v1/settings/grants/' + encodeURIComponent(section.dataset.capability) + '/turn-off'"
        in script
    )
    assert "method: 'POST'" in script
    assert "body.on !== false" in script  # the row changes only when the server says off
    assert "body.row.state" in script and "body.message" in script
    assert "words.TURN_OFF_FAILED_LINE | tojson" in script
    assert "confirm(" not in script  # turning off needs no confirm
    for written_here in ("Turned off", "Off'", '"Off"'):
        assert written_here not in script, written_here


def test_the_settings_page_links_to_it(client):
    r = _get(client, "/settings", uuid.uuid4())
    assert r.status_code == 200
    assert 'href="/settings/what-piper-may-do"' in r.text
    assert "See what Piper may do without being asked, and turn any of it off" in r.text


# ── the read route ──


async def test_the_read_route_returns_the_same_rows_as_the_page(client, two):
    _db, on, off = two
    got = _get(client, API, on).json()
    assert got["title"] == "What Piper may do"
    assert got["intro"] == grant_words.PAGE_INTRO
    assert [r["capability"] for r in got["rows"]] == [CAPABILITY]
    row = got["rows"][0]
    assert row["on"] is True and row["state"] == "On" and row["can_turn_off"] is True
    assert row["how_line"] == "Piper has been doing this since you said so."
    assert row["turn_off_button"] == "Turn off"
    other = _get(client, API, off).json()["rows"][0]
    assert other["on"] is False and other["state"] == "Off" and other["can_turn_off"] is False
    assert other["turn_off_button"] is None


async def test_a_failed_read_is_an_error_not_a_list_of_offs(client, two, monkeypatch):
    _db, on, _off = two

    async def _away(user_id):
        raise RuntimeError("database is away")

    monkeypatch.setattr(grants, "list_grants", _away)
    r = _get(client, API, on)
    assert r.status_code == 503
    assert r.json()["detail"] == grant_words.LOAD_FAILED_LINE


# ── turning off ──


async def test_turning_off_changes_the_mode_says_so_and_leaves_one_record(client, two):
    db, on, _off = two
    r = _post(client, f"{API}/{CAPABILITY}/turn-off", on)
    assert r.status_code == 200, r.text[:300]
    got = r.json()
    assert got["on"] is False
    assert got["message"] == (
        "Turned off. Piper will stop doing small routine changes without asking first "
        "from your next message."
    )
    assert got["row"]["state"] == "Off" and got["row"]["can_turn_off"] is False
    assert await db.mode(on) == "collaborate"
    assert await db.audit(on) == [("grant_revoked", CAPABILITY, "page")]
    # The page now shows it off, and the gate reads it off.
    assert '<p class="grant-state" data-role="state">Off</p>' in _get(client, PAGE, on).text
    assert await grants.has_grant(on, CAPABILITY) is False
    # A second press changes nothing and writes no second record.
    again = _post(client, f"{API}/{CAPABILITY}/turn-off", on)
    assert again.status_code == 200 and again.json()["on"] is False
    assert await db.audit(on) == [("grant_revoked", CAPABILITY, "page")]


async def test_a_turn_off_that_fails_says_so_and_changes_nothing(client, two, monkeypatch):
    db, on, _off = two

    async def _fails(user_id, capability, **kwargs):
        raise RuntimeError("could not save")

    with monkeypatch.context() as patched:
        patched.setattr(grants, "revoke", _fails)
        r = _post(client, f"{API}/{CAPABILITY}/turn-off", on)
    assert r.status_code == 503
    assert r.json()["detail"] == (
        "I couldn't turn that off just now. It is still on. Please try again."
    )
    assert await db.mode(on) == "execute"
    assert await db.audit(on) == []


async def test_a_turn_off_the_service_reports_as_not_applied_is_not_called_turned_off(
    client, two, monkeypatch
):
    db, on, _off = two

    async def _not_applied(user_id, capability, **kwargs):
        return False

    with monkeypatch.context() as patched:
        patched.setattr(grants, "revoke", _not_applied)
        r = _post(client, f"{API}/{CAPABILITY}/turn-off", on)
    assert r.status_code == 503 and "Turned off" not in r.text
    assert await db.mode(on) == "execute"


# ── what is not offered ──


async def test_there_is_no_way_to_turn_anything_on_here(client, two):
    db, _on, off = two
    for path in (f"{API}/{CAPABILITY}/turn-on", f"{API}/{CAPABILITY}", f"{API}/hints/turn-on"):
        assert _post(client, path, off).status_code in (404, 405), path
    assert _post(client, API, off, json={"capability": CAPABILITY, "on": True}).status_code in (
        404,
        405,
    )
    assert await db.mode(off) is None
    paths = sorted(r.path for r in app.routes if getattr(r, "path", "").startswith(API))
    assert paths == [API, API + "/{capability}/turn-off"]


@pytest.mark.parametrize("capability", ["hints", "unprompted_updates", "suggestions", "nope"])
async def test_a_row_that_is_not_shown_has_no_route(client, two, capability):
    db, on, _off = two
    assert _post(client, f"{API}/{capability}/turn-off", on).status_code == 404
    assert await db.audit(on) == []


# ── HOST's writer pins: only the signed-in person, on their own account ──


async def test_one_account_cannot_change_anothers(client, two):
    """The account comes from the session and nowhere else: naming another account in
    the query or the body changes the caller's own row and leaves the other alone."""
    db = two[0]
    on, _off = two[1], two[2]
    other = await db.add_account("execute")
    try:
        r = _post(
            client,
            f"{API}/{CAPABILITY}/turn-off?user_id={other}",
            on,
            json={"user_id": str(other), "account": str(other)},
        )
        assert r.status_code == 200
        assert await db.mode(on) == "collaborate"
        assert await db.mode(other) == "execute"
        assert await db.audit(other) == []
        assert _get(client, f"{API}?user_id={other}", on).json()["rows"][0]["on"] is False
    finally:
        await db.close([other])


async def test_a_bearer_that_is_not_a_session_token_cannot_write(client, two):
    """An MCP or connector caller holds an opaque access token, not this app's session
    token. Such a bearer gets no account here, so nothing is read or written.
    LIMIT: this shows the main app's routes refuse it; the MCP app exposes no grants
    tool at all (the source pin below)."""
    db, on, _off = two
    for bearer in ("pm_mcp_0123456789abcdef0123456789abcdef", "not.a.jwt", ""):
        headers = {"Authorization": f"Bearer {bearer}"}
        assert client.post(f"{API}/{CAPABILITY}/turn-off", headers=headers).status_code == 401
        assert client.get(API, headers=headers).status_code == 401
    assert await db.mode(on) == "execute"


def test_no_chat_handler_model_path_or_mcp_tool_can_write_a_grant():
    """The only callers of the write functions are this route and the module itself.
    A model's output, chat text, an MCP tool or a connector has no path to them."""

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

    writers = _files(r"grants\.(grant|revoke|record_decline)\(")
    assert writers == ["web/api/routes/grants.py"]
    importers = _files(r"from services\.trust\.grants import|from services\.trust import .*grants")
    assert importers == [
        "services/intent/intent_service.py",
        "services/mux/push_mode.py",
        "services/trust/grant_words.py",
        "web/api/routes/grants.py",
        "web/api/routes/ui.py",
    ]
    # The two gates that moved off the trust stage (Arch's reader ruling,
    # 2026-12-06) import the module to READ one capability each. Each import line
    # names ``has_grant`` and a capability constant, and nothing that writes.
    for reader, capability in (
        ("services/intent/intent_service.py", "HINTS"),
        ("services/mux/push_mode.py", "UNPROMPTED_UPDATES"),
    ):
        lines = [
            line.strip()
            for line in (ROOT / reader).read_text(encoding="utf-8").splitlines()
            if "services.trust.grants import" in line
        ]
        assert lines == [f"from services.trust.grants import {capability}, has_grant"], reader
    # The page route reads; it never writes.
    ui = (ROOT / "web" / "api" / "routes" / "ui.py").read_text(encoding="utf-8")
    for write in ("grants.revoke", "grants.grant(", "record_decline"):
        assert write not in ui, write
    ui_imports = sorted(
        line.strip() for line in ui.splitlines() if "services.trust.grants import" in line
    )
    assert "from services.trust.grants import UNPROMPTED_UPDATES, has_grant" in ui_imports
