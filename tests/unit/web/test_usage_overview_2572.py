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
    assert 'class="usage-table"' in r.text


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
    # Two turns on ONE UTC day, whatever the hour the test runs at. (The first version
    # used two and three hours ago, which are two different UTC days for the three hours
    # after midnight UTC: it failed main's full suite on 2026-12-08 UTC.)
    yesterday_noon = (now - timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0)
    await db.add_turns(one_day, [yesterday_noon, yesterday_noon + timedelta(hours=1)])
    for _ in range(5):
        await db.add_turns(seat, [now - timedelta(hours=1)] * 4)
    await db.add_turns(admin, [now - timedelta(minutes=5)])

    after = await usage_overview.read_usage_overview()
    row = {
        k: _by_label(after, await db.label(v))
        for k, v in dict(two=two_days, one=one_day, none=none, seat=seat, admin=admin).items()
    }

    assert (row["two"].kind, row["two"].conversations, row["two"].days_used) == ("person", 1, 2)
    assert (row["two"].messages_7d, row["two"].messages_30d) == (2, 2)
    assert (row["one"].kind, row["one"].days_used, row["one"].messages_7d) == ("person", 1, 2)
    assert (row["none"].conversations, row["none"].days_used, row["none"].messages_30d) == (0, 0, 0)
    assert (row["seat"].kind, row["seat"].conversations, row["seat"].messages_7d) == ("seat", 5, 20)
    assert (row["admin"].kind, row["admin"].days_used, row["admin"].messages_7d) == ("admin", 1, 1)

    # PPM (mail 01M98T6WTA): the seat and the admin are shown and left out of all three
    # numbers. Three people were added; only "two" used Piper on two or more days; two
    # of them sent a message in the last 7 days (two, one).
    assert after.accounts - baseline.accounts == 3
    assert after.more_than_one_day - baseline.more_than_one_day == 1
    assert after.sent_in_7_days - baseline.sent_in_7_days == 2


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
    assert got.messages_7d == 0  # 8 days ago is outside 7
    assert got.messages_30d == 1  # 8 days ago is inside 30; 31 days ago is not
    assert got.days_used == 2  # both days still count as session days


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
    main = r.text.split('id="usage-page"', 1)[1].split("</main>", 1)[0].split("<script", 1)[0]
    body = html.unescape(re.sub(r"<[^>]+>", " ", main))
    assert not re.search(r"\d", body)


# ── the SQL and the words ──


def test_the_sql_selects_no_text_a_person_wrote():
    low = USAGE_SQL.lower()
    for word in (
        "user_message",
        "assistant_response",
        "response",
        "title",
        "email",
        "preferences",
        "content",
        "filename",
    ):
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
        "t.owner", "t.conversations", "t.days_used", "t.messages_7d", "t.messages_30d",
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


def test_xians_test_account_is_marked_and_left_out_of_the_headline():
    """xian named his own test account (Exec, mail 01M98TNEPW). One predicate decides
    the headline for every kind."""
    assert account_kind("mvp-tester", False) == "test"
    assert account_kind("mvp-tester", True) == "test"  # the name wins over the admin flag
    assert account_kind("mvp-tester-2", False) == "person"  # the whole name, not a prefix
    # xian's own list of beta's test accounts (Exec, mail 01M98X6RTG), fifteen names
    # besides the two seat- ones the prefix rule covers.
    xians = (
        "web-scn-a-1020 sc-a3 test-acct-2078 web-seed-1386 web-openai-run scenario-a sc4 "
        "betaxian mvp-tester web-oauth-test web-pat-test web-fresh-test web-agent "
        "drive_test_1812 xian-dryrun"
    ).split()
    # and his own two, named after his first read of the page (Exec, mail 01M99142CG)
    xians += ["xian", "hosted-xian"]
    # and Piper Zero's served-run account, which he saw counted as a person on 12-13
    # (Comms, mail 01M9R8H3MP)
    xians += ["pz-q8-fresh"]
    # and Web's account for one served OpenAI turn, named before it is made (mail 01M9R9VCEV)
    xians += ["web-openai-1213"]
    assert usage_overview.TEST_ACCOUNT_NAMES == frozenset(xians) and len(xians) == 19
    assert account_kind("web-openai-1213", False) == "test"
    assert account_kind("pz-q8-fresh", False) == "test"
    assert account_kind("xian", True) == "test"  # even where it is an admin
    # which is why the block says an account on the seat or test list is shown there
    # even if it is also an admin (found 12-07 when xian read the page for 2573)
    assert account_kind("seat-anything", True) == "seat"
    assert account_kind("xiang", False) == "person"  # the whole name, never a prefix
    for name in xians:
        assert account_kind(name, False) == "test", name
    for name in ("seat-tester-1", "seat-github-1"):
        assert account_kind(name, False) == "seat", name
    counted = [
        k for k in ("person", "seat", "test", "admin") if usage_overview.counts_in_headline(k)
    ]
    assert counted == ["person"]


def test_nothing_writes_a_turn_piper_started():
    """Arch's condition (mail 01M98TEYQX): a turn row is the person's message and
    Piper's reply together, so counting rows counts the person's messages, as long as
    no writer stores a turn Piper started. These are the writers and the callers that
    lead to them, traced 2026-12-07. A new one fails here and has to be looked at: if
    it can write a row with no message from the person, the read must exclude it by a
    non-text marker, never by reading the message."""
    import subprocess

    def files(pattern):
        return sorted(
            subprocess.run(
                ["git", "grep", "-l", "-E", pattern, "--", "services", "web"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            ).stdout.split()
        )

    # who saves a row to conversation_turns
    assert files(r"repo\.save_turn\(") == [
        "services/conversation/conversation_manager.py",
        "web/api/routes/intent.py",
    ]
    # who reaches the manager's save: the end of process_intent, and nobody else
    assert files(r"conversation_manager\.save_conversation_turn\(") == [
        "services/intent/intent_service.py"
    ]
    # who starts a turn: the chat route and Slack's two entries, each on a person's message
    assert files(r"intent_service\.process_intent\(") == [
        "services/integrations/slack/response_handler.py",
        "services/integrations/slack/socket_mode_runner.py",
        "web/api/routes/intent.py",
    ]


def test_every_sentence_on_the_page_comes_from_the_words_module():
    main = TEMPLATE.split("{% block main %}", 1)[1]
    text_nodes = [t.strip() for t in re.findall(r">([^<>{}]+)<", main) if t.strip()]
    assert text_nodes == []  # no sentence or label is written in the template
    for name in (
        "PAGE_TITLE",
        "LOAD_FAILED_LINE",
        "NO_ACCOUNTS_LINE",
        "DEFINITIONS",
        "GROUP_HEADINGS",
        "COLUMNS",
        "headline",
        "date_or_none_recorded",
        "YES",
        "NO",
    ):
        assert f"words.{name}" in TEMPLATE, name


def test_the_words_are_cxos():
    """CXO's words (mail 01M98SZC0X), whole. The definitions block also carries PPM's
    ruling (admins left out, mail 01M98T6WTA) and the seat rule HOST asked to be on
    the page; that block awaits CXO's pass. A change here goes back to CXO."""
    assert usage_words.PAGE_TITLE == usage_words.CARD_TITLE == "Usage"
    assert usage_words.CARD_DESCRIPTION == (
        "See how many accounts there are and how often each has been used"
    )
    assert usage_words.headline(9, 2, 3) == (
        "9 accounts. 2 have used Piper on more than one day. "
        "3 sent a message in the last 7 days."
    )
    assert usage_words.headline(1, 1, 0) == (
        "1 account. 1 has used Piper on more than one day. " "0 sent a message in the last 7 days."
    )
    assert usage_words.COLUMNS == (
        "Account",
        "Created",
        "Last sign-in",
        "From an invite",
        "Conversations",
        "Days used",
        "Messages, last 7 days",
        "Messages, last 30 days",
    )
    assert usage_words.LOAD_FAILED_LINE == (
        "I couldn't read the usage figures just now. Please try again in a little while."
    )
    assert usage_words.NO_ACCOUNTS_LINE == "There are no accounts to show."
    assert usage_words.date_or_none_recorded(None) == "None recorded"
    # CXO's block, whole, v5 (mails 01M991T6Z2 and 01M99NBZS8).
    assert usage_words.DEFINITIONS == (
        "A day used is a day (UTC) on which the account sent at least one message. "
        "All dates are UTC. "
        "Seat, test and admin accounts are listed in groups below the counted ones and "
        "left out of the three numbers above. "
        "An account on the seat or test list is shown there even if it is also an admin. "
        "A seat account is one whose name starts with seat-. "
        "A test account is one named on a short list of xian's own and the team's "
        "accounts, which may not yet name every one. "
        "Piper's replies don't count as use."
    )
    assert "session" not in (usage_words.DEFINITIONS + " ".join(usage_words.COLUMNS)).lower()
    # CXO's four headings, as passed, in the order the page shows them
    assert [usage_words.GROUP_HEADINGS[k] for k in usage_overview.GROUP_ORDER] == [
        "Counted in the numbers above",
        "Seat accounts",
        "Test accounts",
        "Admin accounts",
    ]
    assert not hasattr(usage_words, "mark")  # no per-row mark: the group heading says it


async def test_the_rendered_page_has_the_words_marks_and_dates(client, db):
    admin = await db.add_account("adm", is_admin=True)
    acct = await db.add_account("dated")
    seat = await db.add_account("seat-y")
    await db.add_turns(acct, [datetime.now(timezone.utc)])
    page = html.unescape(_get(client, PAGE, admin).text)
    assert usage_words.DEFINITIONS in page
    for column in usage_words.COLUMNS:
        assert f'<th scope="col">{column}</th>' in page

    async def row_of(account):
        found = re.search(
            r'<tr data-account="%s".*?</tr>' % re.escape(await db.label(account)), page, re.S
        )
        return found.group(0)

    person_row = await row_of(acct)
    assert datetime.now(timezone.utc).strftime("%Y-%m-%d") in person_row  # created, in UTC
    assert "None recorded" in person_row  # a made-up account has never signed in
    for row in (person_row, await row_of(seat), await row_of(admin)):
        assert "usage-mark" not in row  # CXO: no per-row mark, the heading says it
    body = page.split('id="usage-page"', 1)[1]
    assert "—" not in body and "session" not in body.lower()


async def test_the_rows_are_grouped_counted_first_then_seat_test_admin(client, db):
    """xian's ask (Exec, mail 01M99142CG): group the accounts by their marking, the
    ones the headline counts first, each group under its own heading."""
    admin = await db.add_account("adm", is_admin=True)
    person = await db.add_account("grouped")
    seat = await db.add_account("seat-z")
    page = html.unescape(_get(client, PAGE, admin).text)
    order = re.findall(r'<h2 class="usage-group-heading" data-group="(\w+)">', page)
    assert order == [k for k in ("person", "seat", "test", "admin") if k in order]
    assert order[0] == "person" and {"seat", "admin"} <= set(order)

    def group_of(label):
        table = re.search(
            r'<table class="usage-table" data-group="(\w+)">(?:(?!</table>).)*?data-account="%s"'
            % re.escape(label),
            page,
            re.S,
        )
        return table.group(1)

    assert await _group(group_of, db, person) == "person"
    assert await _group(group_of, db, seat) == "seat"
    assert await _group(group_of, db, admin) == "admin"
    for kind in order:
        assert usage_words.GROUP_HEADINGS[kind] in page
    # a group with no rows has no heading and no empty table
    got = usage_overview.UsageOverview(rows=[])
    assert got.groups() == []


async def _group(group_of, db, account):
    return group_of(await db.label(account))


async def test_an_empty_read_says_there_are_no_accounts(client, db, monkeypatch):
    admin = await db.add_account("adm", is_admin=True)

    async def nobody(now=None):
        return usage_overview.UsageOverview()

    monkeypatch.setattr(usage_overview, "read_usage_overview", nobody)
    page = html.unescape(_get(client, PAGE, admin).text)
    assert usage_words.NO_ACCOUNTS_LINE in page
    assert "<table" not in page and 'id="usage-headline"' not in page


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
