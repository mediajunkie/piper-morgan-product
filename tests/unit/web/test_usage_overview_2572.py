"""Issue 2572: the admin Usage page and the read behind it.

LAYER: the real ASGI app (``from web.app import app``) through a real TestClient: the
real auth middleware and ``require_admin`` (a live ``users.is_admin`` read), a real
token from the app's own JWT service, the real route, the real template on disk, the
real SQL on Postgres, and made-up accounts, conversations and turns inserted by the
tests and removed after. The page's CSS is NOT rendered (needs a browser).
DENOMINATOR: the auth gate (signed out, non-admin, admin); the row numbers for five
made-up kinds of account; the headline difference against a baseline read taken before
the test's own rows went in (the test database may hold other rows, so only own rows
by label and headline differences are asserted); the invite flag; the 7 and 30 day
windows; a failed read; the SQL text; every sentence on the page; the Settings card;
and ``account_kind``.
"""

from __future__ import annotations

import html
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from services.admin import usage_overview, usage_words
from services.admin.usage_overview import USAGE_SQL, account_kind
from services.auth.container import AuthContainer
from tests.db_url import local_db_url
from web.app import app

ROOT = Path(__file__).resolve().parents[3]
PAGE = "/settings/usage"
TEMPLATE = (ROOT / "templates" / "settings_usage.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def client():
    if getattr(app.state, "templates", None) is None:
        from fastapi.templating import Jinja2Templates

        app.state.templates = Jinja2Templates(directory=str(ROOT / "templates"))
    return TestClient(app, follow_redirects=False)


def _cookie(user_id: uuid.UUID) -> str:
    return AuthContainer.get_jwt_service().generate_access_token(
        user_id=user_id, user_email=f"u2572_{str(user_id)[:8]}@example.com", scopes=["user"]
    )


def _get(client, path, user_id=None):
    if user_id is not None:
        client.cookies.set("auth_token", _cookie(user_id))
    try:
        return client.get(path)
    finally:
        client.cookies.delete("auth_token")


class _Db:
    def __init__(self):
        self.engine = create_async_engine(local_db_url(), echo=False)
        self.factory = sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
        self.users: list[uuid.UUID] = []
        self.tokens: list[str] = []

    async def add_account(self, name: str, is_admin: bool = False) -> uuid.UUID:
        user_id = uuid.uuid4()
        label = f"{name}_{str(user_id)[:8]}"
        async with self.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO users (id, username, email, is_active, is_verified, "
                    "created_at, updated_at, role, is_alpha, is_admin, preferences) "
                    "VALUES (:id, :u, :e, true, true, :now, :now, 'user', true, :a, "
                    "CAST('{}' AS jsonb))"
                ),
                {
                    "id": str(user_id),
                    "u": label,
                    "e": f"{label}@example.com",
                    "now": datetime.now(timezone.utc),
                    "a": is_admin,
                },
            )
            await s.commit()
        self.users.append(user_id)
        return user_id

    async def label(self, user_id) -> str:
        async with self.factory() as s:
            r = await s.execute(
                text("SELECT username FROM users WHERE id = :u"), {"u": str(user_id)}
            )
            return r.scalar_one()

    async def add_turns(self, user_id, when: list[datetime]):
        """One conversation for the account, with a turn at each time."""
        conv = f"c2572_{uuid.uuid4().hex[:12]}"
        async with self.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO conversations (id, user_id, session_id, title, is_active, context, topics) "
                    "VALUES (:c, :u, 's2572', '', true, CAST('{}' AS jsonb), CAST('[]' AS jsonb))"
                ),
                {"c": conv, "u": str(user_id)},
            )
            for i, at in enumerate(when):
                await s.execute(
                    text(
                        "INSERT INTO conversation_turns (id, conversation_id, turn_number, "
                        'user_message, assistant_response, entities, "references", context_used, metadata, created_at) '
                        "VALUES (:t, :c, :n, '', '', CAST('[]' AS jsonb), CAST('{}' AS jsonb), "
                        "CAST('{}' AS jsonb), CAST('{}' AS jsonb), :at)"
                    ),
                    {"t": f"t2572_{uuid.uuid4().hex[:12]}", "c": conv, "n": i, "at": at},
                )
            await s.commit()

    async def use_invite(self, user_id):
        token = f"T2572{uuid.uuid4().hex[:20]}".upper()
        async with self.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO invite_tokens (token, created_at, used_at, used_by_user_id) "
                    "VALUES (:t, :now, :now, :u)"
                ),
                {"t": token, "now": datetime.now(timezone.utc), "u": str(user_id)},
            )
            await s.commit()
        self.tokens.append(token)

    async def close(self):
        ids = [str(i) for i in self.users]
        async with self.factory() as s:
            await s.execute(
                text("DELETE FROM invite_tokens WHERE token = ANY(:t)"), {"t": self.tokens}
            )
            await s.execute(
                text("DELETE FROM conversations WHERE user_id = ANY(:ids)"), {"ids": ids}
            )
            await s.execute(text("DELETE FROM users WHERE id = ANY(:ids)"), {"ids": ids})
            await s.commit()
        await self.engine.dispose()


@pytest.fixture
async def db():
    d = _Db()
    try:
        yield d
    finally:
        await d.close()


def _by_label(overview, label):
    return next(r for r in overview.rows if r.label == label)


# ── the gate ──


def test_signed_out_is_refused(client):
    assert _get(client, PAGE).status_code == 401


async def test_a_non_admin_is_refused_and_an_admin_is_served(client, db):
    person = await db.add_account("person")
    admin = await db.add_account("adm", is_admin=True)
    assert _get(client, PAGE, person).status_code == 403
    r = _get(client, PAGE, admin)
    assert r.status_code == 200
    assert 'id="usage-table"' in r.text


# ── the numbers ──


async def test_rows_and_headline_difference(db):
    baseline = await usage_overview.read_usage_overview()
    now = datetime.now(timezone.utc)
    two_days = await db.add_account("two")
    one_day = await db.add_account("one")
    none = await db.add_account("none")
    seat = await db.add_account("seat-x")
    admin = await db.add_account("adm", is_admin=True)
    await db.add_turns(two_days, [now - timedelta(hours=1), now - timedelta(days=2)])
    await db.add_turns(one_day, [now - timedelta(hours=2), now - timedelta(hours=3)])
    for _ in range(5):
        await db.add_turns(seat, [now - timedelta(hours=1)] * 4)
    await db.add_turns(admin, [now - timedelta(minutes=5)])

    after = await usage_overview.read_usage_overview()
    row = {
        k: _by_label(after, await db.label(v))
        for k, v in dict(two=two_days, one=one_day, none=none, seat=seat, admin=admin).items()
    }

    assert (row["two"].kind, row["two"].conversations, row["two"].session_days) == ("person", 1, 2)
    assert (row["two"].turns_7d, row["two"].turns_30d) == (2, 2)
    assert row["two"].last_turn is not None
    assert (row["one"].kind, row["one"].session_days, row["one"].turns_7d) == ("person", 1, 2)
    assert (row["none"].conversations, row["none"].session_days, row["none"].turns_30d) == (0, 0, 0)
    assert row["none"].last_turn is None
    assert (row["seat"].kind, row["seat"].conversations, row["seat"].turns_7d) == ("seat", 5, 20)
    assert (row["admin"].kind, row["admin"].session_days, row["admin"].turns_7d) == ("admin", 1, 1)

    # Four non-seat accounts were added; of them only "two" has two or more session days;
    # three have a message in the last 7 days (two, one, admin).
    assert after.accounts - baseline.accounts == 4
    assert after.more_than_one_session - baseline.more_than_one_session == 1
    assert after.active_7d - baseline.active_7d == 3


async def test_the_invite_flag(db):
    invited = await db.add_account("inv")
    plain = await db.add_account("plain")
    await db.use_invite(invited)
    got = await usage_overview.read_usage_overview()
    assert _by_label(got, await db.label(invited)).from_invite is True
    assert _by_label(got, await db.label(plain)).from_invite is False


async def test_seven_and_thirty_day_windows(db):
    now = datetime.now(timezone.utc)
    acct = await db.add_account("win")
    await db.add_turns(acct, [now - timedelta(days=8), now - timedelta(days=31)])
    got = _by_label(await usage_overview.read_usage_overview(now), await db.label(acct))
    assert got.turns_7d == 0  # 8 days ago is outside 7
    assert got.turns_30d == 1  # 8 days ago is inside 30; 31 days ago is not
    assert got.session_days == 2  # both days still count as session days


# ── a failed read ──


async def test_a_failed_read_shows_the_line_and_no_numbers(client, db, monkeypatch):
    admin = await db.add_account("adm", is_admin=True)

    async def boom(now=None):
        raise RuntimeError("storage down")

    monkeypatch.setattr(usage_overview, "read_usage_overview", boom)
    r = _get(client, PAGE, admin)
    assert r.status_code == 200
    assert usage_words.LOAD_FAILED_LINE in html.unescape(r.text)
    assert "<table" not in r.text
    assert 'id="usage-headline"' not in r.text
    main = r.text.split('id="usage-page"', 1)[1].split(usage_words.COUNTS_ONLY_LINE, 1)[0]
    body = html.unescape(re.sub(r"<[^>]+>", " ", main))
    assert not re.search(r"\d", body)


# ── the SQL and the words ──


def test_the_sql_selects_no_text_a_person_wrote():
    low = USAGE_SQL.lower()
    for word in ("message", "response", "title", "email", "preferences", "content", "filename"):
        assert word not in low, word
    assert "username" in low


def test_the_sql_reads_only_the_allowed_columns():
    """Arch's pin (mail 01M98SS0KM): the columns the read names are checked against an
    allowlist, not only against words that must be absent. A column added to the read
    fails here until it is added to this list on purpose."""
    allowed = {
        "u.id", "u.username", "u.is_admin", "u.created_at", "u.last_login_at",
        "i.used_by_user_id",
        "c.id", "c.user_id",
        "ct.id", "ct.conversation_id", "ct.created_at",
        # the read's own aggregates, by the names it gives them
        "t.owner", "t.conversations", "t.session_days", "t.turns_7d", "t.turns_30d",
        "t.last_turn",
    }  # fmt: skip
    named = set(re.findall(r"\b(?:u|i|c|ct|t)\.\w+", USAGE_SQL))
    assert len(named) >= 12, "the pattern no longer finds the read's columns"
    assert named <= allowed, sorted(named - allowed)
    assert "*" not in USAGE_SQL.replace("COUNT(*)", "")
    # every table the read touches, and no other
    tables = set(re.findall(r"(?:FROM|JOIN)\s+(\w+)", USAGE_SQL))
    assert tables == {"conversations", "conversation_turns", "invite_tokens", "users", "turns"}


def test_one_service_function_owns_the_read():
    """Arch: the routes call the service; nothing else holds the query."""
    import subprocess

    found = subprocess.run(
        ["git", "grep", "-l", "-E", "read_usage_overview|USAGE_SQL", "--", "services", "web"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.split()
    assert sorted(found) == ["services/admin/usage_overview.py", "web/api/routes/ui.py"]


def test_every_sentence_on_the_page_comes_from_the_words_module():
    main = TEMPLATE.split("{% block main %}", 1)[1]
    text_nodes = [t.strip() for t in re.findall(r">([^<>{}]+)<", main) if t.strip()]
    assert text_nodes == []  # no sentence or label is written in the template
    for name in (
        "PAGE_TITLE",
        "PAGE_INTRO",
        "LOAD_FAILED_LINE",
        "COUNTS_ONLY_LINE",
        "COLUMNS",
        "DEFINITION_SESSION",
        "DEFINITION_MORE_THAN_ONE",
        "DEFINITION_ACTIVE_7D",
        "SEAT_AND_ADMIN_LINE",
        "headline",
        "kind_label",
        "date_or_never",
        "YES",
        "NO",
    ):
        assert f"words.{name}" in TEMPLATE, name


async def test_the_rendered_page_has_the_words_and_dates(client, db):
    admin = await db.add_account("adm", is_admin=True)
    acct = await db.add_account("dated")
    when = datetime(2026, 11, 3, 23, 30, tzinfo=timezone.utc)
    await db.add_turns(acct, [when])
    page = _get(client, PAGE, admin).text
    for line in (
        usage_words.DEFINITION_SESSION,
        usage_words.DEFINITION_MORE_THAN_ONE,
        usage_words.DEFINITION_ACTIVE_7D,
        usage_words.COUNTS_ONLY_LINE,
    ):
        assert line in page
    row = re.search(r'<tr data-account="%s".*?</tr>' % re.escape(await db.label(acct)), page, re.S)
    assert "2026-11-03" in row.group(0)
    assert "—" not in page.split('id="usage-page"', 1)[1]


def test_the_words_functions():
    assert usage_words.headline(1, 0, 1).startswith("1 account:")
    assert usage_words.date_or_never(None) == "never"


# ── the settings index ──


async def test_the_settings_index_shows_the_card_to_an_admin_only(client, db):
    admin = await db.add_account("adm", is_admin=True)
    person = await db.add_account("person")
    as_admin = _get(client, "/settings", admin).text
    as_person = _get(client, "/settings", person).text
    assert 'href="/settings/usage"' in as_admin
    assert usage_words.CARD_DESCRIPTION in as_admin
    assert 'href="/settings/usage"' not in as_person


# ── account_kind ──


@pytest.mark.parametrize(
    "name,admin,kind",
    [
        ("seat-a", False, "seat"),
        ("seat-a", True, "seat"),
        ("alice", True, "admin"),
        ("alice", False, "person"),
        ("seatbelt", False, "person"),
        ("", False, "person"),
    ],
)
def test_account_kind(name, admin, kind):
    assert account_kind(name, admin) == kind
