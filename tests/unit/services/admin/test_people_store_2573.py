"""Issue 2573: the people store (``services/admin/people_store.py``) on real Postgres.

LAYER: the store's own functions against the suite's Postgres (database 2), with
made-up people (addresses at example.invalid) and made-up accounts, invite tokens,
conversations and turns inserted by the tests and removed after. The migration and the
erase plan are read as source. No route, no page, no browser.
DENOMINATOR: add, list, edit, delete; the address stored lower-cased; a duplicate; every
validator's refusals (fixed message, none of the input); the pasted list (bare, named,
blank, repeated and junk lines, counts only); the invite code (masked and hashed, whole
in no column); linking (by a used invite code, by a verified account's email, not by an
unverified email, idempotent); the four shown statuses; ``counts()``; the CHECK
constraints at the database; the cascade on the account; the erase plan names the table;
the migration matches the model and has no skip-if-exists; one definition of days used.
"""

from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from services.admin import people_store as store
from services.database.models import PersonDB
from tests.db_url import local_db_url

ROOT = Path(__file__).resolve().parents[4]
FAKE_CODE = "FAKECODE2573ABCDEFGH2345"  # 24 characters, made up


def _addr(tag: str = "a") -> str:
    return f"p2573_{tag}{uuid.uuid4().hex[:8]}@example.invalid"


class _Db:
    def __init__(self):
        self.engine = create_async_engine(local_db_url(), echo=False)
        self.factory = sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
        self.users: list[str] = []
        self.tokens: list[str] = []

    async def add_account(self, email: str, verified: bool = True) -> str:
        user_id = str(uuid.uuid4())
        async with self.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO users (id, username, email, is_active, is_verified, "
                    "created_at, updated_at, role, is_alpha, preferences) "
                    "VALUES (:id, :u, :e, true, :v, :now, :now, 'user', true, CAST('{}' AS jsonb))"
                ),
                {
                    "id": user_id,
                    "u": f"p2573_{user_id[:8]}",
                    "e": email,
                    "v": verified,
                    "now": datetime.now(timezone.utc),
                },
            )
            await s.commit()
        self.users.append(user_id)
        return user_id

    async def use_invite(self, user_id: str, token: str):
        async with self.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO invite_tokens (token, created_at, used_at, used_by_user_id) "
                    "VALUES (:t, :now, :now, :u)"
                ),
                {"t": token, "now": datetime.now(timezone.utc), "u": user_id},
            )
            await s.commit()
        self.tokens.append(token)

    async def add_turns(self, user_id: str, when: list[datetime]):
        conv = f"c2573_{uuid.uuid4().hex[:12]}"
        async with self.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO conversations (id, user_id, session_id, title, is_active, "
                    "context, topics) VALUES (:c, :u, 's2573', '', true, CAST('{}' AS jsonb), "
                    "CAST('[]' AS jsonb))"
                ),
                {"c": conv, "u": user_id},
            )
            for i, at in enumerate(when):
                await s.execute(
                    text(
                        "INSERT INTO conversation_turns (id, conversation_id, turn_number, "
                        'user_message, assistant_response, entities, "references", '
                        "context_used, metadata, created_at) VALUES (:t, :c, :n, '', '', "
                        "CAST('[]' AS jsonb), CAST('{}' AS jsonb), CAST('{}' AS jsonb), "
                        "CAST('{}' AS jsonb), :at)"
                    ),
                    {"t": f"t2573_{uuid.uuid4().hex[:12]}", "c": conv, "n": i, "at": at},
                )
            await s.commit()

    async def scalar(self, sql: str, **params):
        async with self.factory() as s:
            return (await s.execute(text(sql), params)).scalar()

    async def row_text(self, person_id: str) -> str:
        """Every column of one people row as one string."""
        return await self.scalar(
            "SELECT p::text FROM people p WHERE id = CAST(:i AS uuid)", i=person_id
        )

    async def close(self):
        async with self.factory() as s:
            await s.execute(text("DELETE FROM people WHERE address LIKE 'p2573\\_%'"))
            await s.execute(
                text("DELETE FROM invite_tokens WHERE token = ANY(:t)"), {"t": self.tokens}
            )
            await s.execute(
                text("DELETE FROM conversations WHERE user_id = ANY(:ids)"), {"ids": self.users}
            )
            await s.execute(text("DELETE FROM users WHERE id = ANY(:ids)"), {"ids": self.users})
            await s.commit()
        await self.engine.dispose()


@pytest.fixture
async def db():
    d = _Db()
    try:
        yield d
    finally:
        await d.close()


async def _add(address=None, **kw):
    args = dict(
        name="Made Up Person",
        source="waitlist",
        status="waitlisted",
        invited_on=None,
        invite_code=None,
        note=None,
    )
    args.update(kw)
    return await store.add_person(address or _addr(), **args)


def _mine(rows, address):
    return next(r for r in rows if r.address == address)


# ── add, list, edit, delete ──


async def test_add_list_edit_delete(db):
    address = _addr("MiXeD")
    pid = await _add("  " + address.upper() + " ", note="a note", invited_on="2026-12-01")
    row = _mine(await store.list_people(), address.lower())
    assert row.id == pid and row.name == "Made Up Person" and row.note == "a note"
    assert row.invited_on == date(2026, 12, 1)  # stored lower-cased and stripped
    assert (row.account_made, row.days_used, row.shown_status) == (False, None, "waitlisted")

    await store.update_person(pid, status="invited", name="", note="changed")
    row = _mine(await store.list_people(), address.lower())
    assert (row.status, row.name, row.note, row.shown_status) == (
        "invited",
        None,
        "changed",
        "invited",
    )

    await store.delete_person(pid)
    assert address.lower() not in [r.address for r in await store.list_people()]
    # a real delete: no row left in the table
    assert await db.scalar("SELECT count(*) FROM people WHERE address = :a", a=address.lower()) == 0
    with pytest.raises(store.PersonNotFound):
        await store.delete_person(pid)
    with pytest.raises(store.PersonNotFound):
        await store.update_person(pid, status="invited")
    with pytest.raises(store.PersonNotFound):
        await store.delete_person("not-a-uuid")


async def test_a_duplicate_address_is_refused_with_the_fixed_message(db):
    address = _addr()
    await _add(address)
    with pytest.raises(store.AlreadyPresent) as raised:
        await _add(address.upper())
    assert str(raised.value) == store.ALREADY_PRESENT and address not in str(raised.value)
    assert raised.value.__cause__ is None
    # an edit onto another row's address is the same refusal
    other = await _add()
    with pytest.raises(store.AlreadyPresent):
        await store.update_person(other, address=address)


async def test_update_refuses_an_unlisted_field(db):
    pid = await _add()
    for fields in ({"user_id": str(uuid.uuid4())}, {"id": str(uuid.uuid4())}, {}):
        with pytest.raises(ValueError) as raised:
            await store.update_person(pid, **fields)
        assert str(raised.value) == store.BAD_FIELD


# ── validators ──


@pytest.mark.parametrize(
    "value",
    [
        "leak_check_2573@example.invalid ",  # padded is fine: see the good case below
    ],
)
def test_a_padded_address_is_accepted_and_cleaned(value):
    assert store.checked_address(value) == "leak_check_2573@example.invalid"


@pytest.mark.parametrize(
    "value",
    [
        "leak_check_2573_no_at.example.invalid",
        "leak_check_2573@@example.invalid",
        "a@b@leak_check_2573.example.invalid",
        "@leak_check_2573.invalid",
        "leak_check_2573@nodot",
        "leak check 2573@example.invalid",
        "leak_check_2573@.invalid",
        "leak_check_2573@example.",
        "x" * 310 + "leak@example.invalid",
        "",
        None,
        12,
    ],
)
def test_checked_address_refuses_with_a_fixed_message(value):
    with pytest.raises(ValueError) as raised:
        store.checked_address(value)
    assert str(raised.value) == store.BAD_ADDRESS
    assert "leak" not in str(raised.value) and "example" not in str(raised.value)


def test_the_other_validators():
    assert store.checked_name("  Made Up Person ") == "Made Up Person"
    assert store.checked_name("  ") is None and store.checked_name(None) is None
    for bad_name in ("n" * 201, 5):
        with pytest.raises(ValueError) as raised:
            store.checked_name(bad_name)
        assert str(raised.value) == store.BAD_NAME
    assert store.checked_name("n" * 200) == "n" * 200
    assert store.checked_note("n" * 500) == "n" * 500
    for bad_note in ("n" * 501, ["x"]):
        with pytest.raises(ValueError) as raised:
            store.checked_note(bad_note)
        assert str(raised.value) == store.BAD_NOTE
    for good in store.SOURCES:
        assert store.checked_source(good) == good
    for bad_source in ("leak_source_2573", "", None, "Waitlist"):
        with pytest.raises(ValueError) as raised:
            store.checked_source(bad_source)
        assert str(raised.value) == store.BAD_SOURCE
    assert store.STATUSES == ("waitlisted", "invited")
    for bad_status in ("leak_status_2573", "account_made", "has_used_piper", None):
        with pytest.raises(ValueError) as raised:
            store.checked_status(bad_status)
        assert str(raised.value) == store.BAD_STATUS
    assert store.checked_invited_on("") is None and store.checked_invited_on(None) is None
    assert store.checked_invited_on("2026-12-07") == date(2026, 12, 7)
    for bad_date in ("12/07/2026", "leak_date_2573", 7):
        with pytest.raises(ValueError) as raised:
            store.checked_invited_on(bad_date)
        assert str(raised.value) == store.BAD_DATE
    for bad_code in ("short", "has a space inside it", "x" * 65, 5):
        with pytest.raises(ValueError) as raised:
            store.checked_invite_code(bad_code)
        assert str(raised.value) == store.BAD_CODE
    assert store.checked_invite_code("  ") is None


# ── the pasted list ──


async def test_add_many_counts_only(db):
    first, second, third = _addr("f"), _addr("s"), _addr("t")
    existing = _addr("e")
    await _add(existing, name="Kept Name")
    lines = "\n".join(
        [
            first,
            "",
            f"Made Up Two <{second}>",
            f'"Made Up Three" <{third.upper()}>',
            f"  {first.upper()}  ",  # a repeat inside the paste
            f"Someone Else <{existing}>",  # already on the list
            "this is not an address",
            "a@b",
            "Name <not an address>",
            "   ",
        ]
    )
    got = await store.add_many(lines, "alpha", "invited")
    assert (got.added, got.already_present, got.not_understood) == (3, 2, 3)
    assert set(vars(got)) == {"added", "already_present", "not_understood"}  # counts only
    rows = await store.list_people()
    assert _mine(rows, second.lower()).name == "Made Up Two"
    assert _mine(rows, third.lower()).name == "Made Up Three"
    assert (_mine(rows, first).source, _mine(rows, first).status) == ("alpha", "invited")
    assert _mine(rows, existing).name == "Kept Name"  # left unchanged
    with pytest.raises(ValueError):
        await store.add_many(lines, "nope", "invited")
    with pytest.raises(ValueError):
        await store.add_many(None, "alpha", "invited")


# ── the invite code ──


async def test_the_invite_code_is_stored_masked_and_hashed_never_whole(db):
    pid = await _add(invite_code=FAKE_CODE.lower())
    assert FAKE_CODE.lower() not in (await db.row_text(pid)).lower()
    assert FAKE_CODE not in await db.row_text(pid)
    row = await db.scalar(
        "SELECT invite_code_masked FROM people WHERE id = CAST(:i AS uuid)", i=pid
    )
    assert row == "FAKE…2345"
    digest = await db.scalar(
        "SELECT invite_code_sha256 FROM people WHERE id = CAST(:i AS uuid)", i=pid
    )
    assert digest == store.code_hash(FAKE_CODE) and len(digest) == 64
    assert FAKE_CODE[4:-4] not in await db.row_text(pid)
    listed = [r for r in await store.list_people() if r.id == pid][0]
    assert listed.invite_code_masked == "FAKE…2345"
    assert FAKE_CODE not in repr(listed)
    # an edit with a new code replaces both; an empty one clears both
    await store.update_person(pid, invite_code="FAKECODE2573ZZZZZZZZ2345")
    assert "FAKE…2345" == await db.scalar(
        "SELECT invite_code_masked FROM people WHERE id = CAST(:i AS uuid)", i=pid
    )
    await store.update_person(pid, invite_code="")
    assert (
        await db.scalar("SELECT invite_code_sha256 FROM people WHERE id = CAST(:i AS uuid)", i=pid)
        is None
    )


# ── linking ──


async def _user_of(db, pid):
    return await db.scalar("SELECT user_id::text FROM people WHERE id = CAST(:i AS uuid)", i=pid)


async def test_link_by_invite_code_even_for_an_unverified_account(db):
    code = f"FAKECODE2573{uuid.uuid4().hex[:12].upper()}"
    account = await db.add_account(_addr("acct"), verified=False)
    await db.use_invite(account, code)
    pid = await _add(invite_code=code.lower())
    await store.link_accounts()
    assert await _user_of(db, pid) == account


async def test_link_by_email_only_for_a_verified_account(db):
    verified_email, unverified_email = _addr("v"), _addr("u")
    verified = await db.add_account(verified_email.upper(), verified=True)
    await db.add_account(unverified_email, verified=False)
    p_verified, p_unverified = await _add(verified_email), await _add(unverified_email)
    await store.link_accounts()
    assert await _user_of(db, p_verified) == verified
    assert await _user_of(db, p_unverified) is None
    rows = await store.list_people()
    assert _mine(rows, unverified_email.lower()).account_made is False
    assert _mine(rows, unverified_email.lower()).shown_status == "waitlisted"


async def test_link_accounts_is_idempotent(db):
    email = _addr("idem")
    account = await db.add_account(email)
    pid = await _add(email)
    assert await store.link_accounts() >= 1
    before = await db.row_text(pid)
    assert await _user_of(db, pid) == account
    await store.link_accounts()
    assert await db.row_text(pid) == before  # nothing changed the second time
    # a linked row is not re-pointed at another account
    await db.add_account(email.upper())
    await store.link_accounts()
    assert await _user_of(db, pid) == account


# ── what a row shows ──


async def test_shown_status_for_each_of_the_four_cases(db):
    now = datetime.now(timezone.utc)
    waiting, invited = _addr("w"), _addr("i")
    made, used = _addr("m"), _addr("us")
    await _add(waiting)
    await _add(invited, status="invited")
    await _add(made, status="invited")
    await _add(used, status="invited")
    await db.add_account(made)
    used_account = await db.add_account(used)
    await db.add_turns(used_account, [now - timedelta(hours=1), now - timedelta(days=3)])
    await store.link_accounts()
    rows = await store.list_people()
    assert _mine(rows, waiting).shown_status == "waitlisted"
    assert _mine(rows, invited).shown_status == "invited"
    got = _mine(rows, made)
    assert (got.shown_status, got.account_made, got.days_used) == ("account_made", True, 0)
    got = _mine(rows, used)
    assert (got.shown_status, got.account_made, got.days_used) == ("has_used_piper", True, 2)
    assert _mine(rows, waiting).days_used is None  # no account: nothing, not a zero


def test_the_one_rule_for_the_shown_status():
    assert store.shown_status("waitlisted", False, 0) == "waitlisted"
    assert store.shown_status("invited", False, 0) == "invited"
    assert store.shown_status("invited", True, 0) == "account_made"
    assert store.shown_status("waitlisted", True, 1) == "has_used_piper"
    assert store.SHOWN_STATUSES == ("waitlisted", "invited", "account_made", "has_used_piper")


async def test_counts_are_numbers_only(db):
    baseline = await store.counts()
    await _add(status="waitlisted", source="alpha")
    await _add(status="invited", source="other")
    after = await store.counts()
    assert after["total"] - baseline["total"] == 2
    assert after["by_status"]["waitlisted"] - baseline["by_status"]["waitlisted"] == 1
    assert after["by_status"]["invited"] - baseline["by_status"]["invited"] == 1
    assert after["by_source"]["alpha"] - baseline["by_source"]["alpha"] == 1
    assert set(after) == {"total", "by_status", "by_source"}
    assert set(after["by_status"]) == set(store.SHOWN_STATUSES)
    assert "@" not in repr(after) and "Made Up" not in repr(after)
    assert not any(isinstance(v, str) for v in after.values())


# ── the database itself ──


async def test_the_check_constraints_refuse_a_status_or_source_outside_the_lists(db):
    async def insert(source, status):
        async with db.factory() as s:
            await s.execute(
                text(
                    "INSERT INTO people (id, address, source, status) "
                    "VALUES (gen_random_uuid(), :a, :s, :t)"
                ),
                {"a": _addr("chk"), "s": source, "t": status},
            )
            await s.commit()

    await insert("alpha", "invited")  # a good one goes in
    for source, status in (
        ("nope", "invited"),
        ("alpha", "account_made"),
        ("alpha", "has_used_piper"),
    ):
        with pytest.raises(IntegrityError):
            await insert(source, status)


async def test_erasing_the_account_removes_its_people_row(db):
    email = _addr("cas")
    account = await db.add_account(email)
    linked = await _add(email)
    other = await _add()
    await store.link_accounts()
    assert await _user_of(db, linked) == account
    async with db.factory() as s:
        await s.execute(text("DELETE FROM users WHERE id = CAST(:u AS uuid)"), {"u": account})
        await s.commit()
    db.users.remove(account)
    remaining = {r.id for r in await store.list_people()}
    assert linked not in remaining and other in remaining


def test_the_erase_plan_names_the_table_and_the_unlinked_case():
    from scripts import erase_user

    step = next(s for s in erase_user.PLAN if s.table == "people")
    assert step.action == "delete"
    assert "user_id" in step.where and "lower(address)" in step.where and "email" in step.where


def test_the_migration_matches_the_model_and_has_no_skip_if_exists():
    source = (ROOT / "alembic" / "versions" / "a2573people_people.py").read_text(encoding="utf-8")
    assert 'revision = "a2573people"' in source and 'down_revision = "z2547spend"' in source
    columns = re.findall(r'sa\.Column\(\s*"(\w+)"', source)
    assert columns == [c.name for c in PersonDB.__table__.columns]
    lowered = source.lower()
    assert "if not exists" not in lowered and "has_table" not in lowered
    assert "inspect(" not in lowered and 'drop_table("people")' in lowered.replace("'", '"')
    assert 'ondelete="cascade"' in lowered


def test_days_used_has_one_definition_in_usage_overview():
    """Architect: the People page writes no days-used query of its own."""
    source = (ROOT / "services" / "admin" / "people_store.py").read_text(encoding="utf-8")
    assert "conversation_turns" not in source and "conversations" not in source
    assert "from services.admin.usage_overview import days_used_by_account" in source
    from services.admin import usage_overview

    assert usage_overview.DAYS_USED_EXPR in usage_overview.USAGE_SQL
    assert usage_overview.DAYS_USED_EXPR in usage_overview.DAYS_USED_BY_ACCOUNT_SQL


async def test_days_used_by_account_agrees_with_the_usage_read(db):
    from services.admin import usage_overview

    # noon UTC, so the two turns of one day cannot straddle midnight whatever the clock
    noon = datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)
    account = await db.add_account(_addr("days"))
    await db.add_turns(
        account, [noon, noon - timedelta(days=2), noon - timedelta(days=2) + timedelta(hours=1)]
    )
    assert await usage_overview.days_used_by_account([account]) == {account: 2}
    assert await usage_overview.days_used_by_account([]) == {}
    overview = await usage_overview.read_usage_overview()
    assert next(r for r in overview.rows if r.account_id == account).days_used == 2
