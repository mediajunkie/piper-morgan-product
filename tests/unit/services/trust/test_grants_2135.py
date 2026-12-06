"""Issue 2135, ADR-086: ``services.trust.grants``, the one reader and writer of grants.

LAYER: Postgres (the suite's test database) through the real ``AsyncSessionFactory``
for every stored case; plain calls for the refusals that happen before storage; a
replaced session factory for the failed-read cases. No route, no page, no model: this
change is storage and one boolean, and no gate reads it yet.
DENOMINATOR: the registry (three names, closed); ``has_grant`` (granted, never
granted, revoked, another account's grant, no account, a malformed id, an unknown
capability, a storage error); ``act_without_asking`` read from the working mode and
never from a row; ``grant`` (both ways of saying yes, the refusals, evidence kept and
evidence refused); ``revoke`` (a grant, nothing to revoke, the working mode, a failed
working-mode write); the 14-day cooling (inside, at the edge, after, and a granted
capability); ``list_grants``; the erase plan; the migration's shape against the model.
"""

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import text

from services.database.models import UserGrantDB
from services.database.session_factory import AsyncSessionFactory
from services.trust import grants

ROOT = Path(__file__).resolve().parents[4]
NOW = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
async def accounts():
    """Two made-up accounts in the real test database, removed afterwards."""
    ids = [str(uuid4()), str(uuid4())]
    async with AsyncSessionFactory.session_scope() as session:
        for user_id in ids:
            await session.execute(
                text(
                    """
                    INSERT INTO users (id, username, email, password_hash, is_active,
                                       is_verified, created_at, updated_at, role, is_alpha)
                    VALUES (:id, :name, :email, '', true, false, :now, :now, 'user', true)
                    """
                ),
                {
                    "id": user_id,
                    "name": f"g2135_{user_id[:8]}",
                    "email": f"g2135_{user_id[:8]}@example.com",
                    "now": datetime.now(timezone.utc),
                },
            )
        await session.commit()
    try:
        yield ids
    finally:
        async with AsyncSessionFactory.session_scope() as session:
            await session.execute(
                text("DELETE FROM user_grants WHERE user_id = ANY(:ids)"), {"ids": ids}
            )
            await session.execute(text("DELETE FROM users WHERE id = ANY(:ids)"), {"ids": ids})
            await session.commit()


async def _rows(user_id):
    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(
            text("SELECT capability, state, granted_how FROM user_grants WHERE user_id = :u"),
            {"u": user_id},
        )
        return sorted(tuple(r) for r in result.all())


# ── the registry ──


def test_the_registry_is_the_three_ruled_capabilities():
    assert grants.CAPABILITIES == ("act_without_asking", "unprompted_updates", "hints")
    assert grants.NOT_GRANTABLE == {"act_without_asking"}
    assert grants.DECLINE_COOLING_DAYS == 14


# ── has_grant ──


@pytest.mark.asyncio
async def test_nothing_is_granted_until_the_person_says_yes(accounts):
    a, _b = accounts
    for capability in grants.CAPABILITIES:
        assert await grants.has_grant(a, capability) is False
    assert await _rows(a) == []


@pytest.mark.asyncio
async def test_a_grant_is_read_back_and_belongs_to_one_account_only(accounts):
    a, b = accounts
    await grants.grant(a, grants.HINTS, grants.HOW_PAGE, now=NOW)
    assert await grants.has_grant(a, grants.HINTS) is True
    assert await grants.has_grant(a, grants.UNPROMPTED_UPDATES) is False
    assert await grants.has_grant(b, grants.HINTS) is False
    assert await _rows(b) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("user_id", [None, "", "not-a-uuid", 7])
async def test_no_account_or_a_malformed_id_is_not_granted(user_id):
    assert await grants.has_grant(user_id, grants.HINTS) is False


@pytest.mark.asyncio
async def test_a_capability_outside_the_registry_is_never_granted(accounts):
    a, _b = accounts
    assert await grants.has_grant(a, "suggestions") is False
    assert await grants.has_grant(a, "delete_without_asking") is False


@pytest.mark.asyncio
async def test_a_failed_read_is_not_granted_and_does_not_raise(accounts, monkeypatch):
    a, _b = accounts
    await grants.grant(a, grants.HINTS, grants.HOW_PAGE)

    def _broken():
        raise RuntimeError("database is away")

    # A context, so the real factory is back before the fixture removes the accounts.
    with monkeypatch.context() as patched:
        patched.setattr(AsyncSessionFactory, "session_scope", staticmethod(_broken))
        assert await grants.has_grant(a, grants.HINTS) is False
        assert await grants.may_propose(a, grants.UNPROMPTED_UPDATES) is False
    assert await grants.has_grant(a, grants.HINTS) is True  # the grant itself was never lost


# ── act_without_asking is the declared working mode, never a row ──


@pytest.mark.asyncio
async def test_acting_without_asking_follows_the_working_mode(accounts):
    from services.intent_service.collaboration_gate import WorkingMode, set_working_mode

    a, b = accounts
    assert await grants.has_grant(a, grants.ACT_WITHOUT_ASKING) is False
    assert await set_working_mode(a, WorkingMode.EXECUTE) is True
    assert await grants.has_grant(a, grants.ACT_WITHOUT_ASKING) is True
    assert await grants.has_grant(b, grants.ACT_WITHOUT_ASKING) is False
    assert await _rows(a) == []  # nothing was copied into the table


@pytest.mark.asyncio
async def test_acting_without_asking_cannot_be_turned_on_here(accounts):
    a, _b = accounts
    for how in (grants.HOW_PAGE, grants.HOW_OFFER):
        with pytest.raises(grants.GrantRefused, match="can't be turned on from here"):
            await grants.grant(a, grants.ACT_WITHOUT_ASKING, how)
    assert await grants.has_grant(a, grants.ACT_WITHOUT_ASKING) is False
    assert await grants.may_propose(a, grants.ACT_WITHOUT_ASKING) is False


@pytest.mark.asyncio
async def test_turning_off_acting_without_asking_sets_the_mode_back(accounts):
    from services.intent_service.collaboration_gate import (
        WorkingMode,
        get_working_mode,
        set_working_mode,
    )

    a, _b = accounts
    assert await grants.revoke(a, grants.ACT_WITHOUT_ASKING) is True  # nothing to turn off
    await set_working_mode(a, WorkingMode.EXECUTE)
    assert await grants.revoke(a, grants.ACT_WITHOUT_ASKING) is True
    assert await get_working_mode(a) is WorkingMode.COLLABORATE
    assert await grants.has_grant(a, grants.ACT_WITHOUT_ASKING) is False


@pytest.mark.asyncio
async def test_a_working_mode_write_that_fails_is_not_reported_as_turned_off(accounts, monkeypatch):
    from services.intent_service import collaboration_gate
    from services.intent_service.collaboration_gate import WorkingMode, set_working_mode

    a, _b = accounts
    await set_working_mode(a, WorkingMode.EXECUTE)

    async def _not_saved(user_id, mode):
        return False

    monkeypatch.setattr(collaboration_gate, "set_working_mode", _not_saved)
    assert await grants.revoke(a, grants.ACT_WITHOUT_ASKING) is False
    assert await grants.has_grant(a, grants.ACT_WITHOUT_ASKING) is True


# ── grant ──


@pytest.mark.asyncio
async def test_a_yes_to_an_offer_keeps_when_how_and_the_counts(accounts):
    a, _b = accounts
    made = await grants.grant(
        a,
        grants.UNPROMPTED_UPDATES,
        grants.HOW_OFFER,
        {"standups_drafted": 10, "used_unchanged": 8, "since": "2026-11-20"},
        now=NOW,
    )
    assert made.granted and made.granted_at == NOW and made.granted_how == "offer"
    listed = {g.capability: g for g in await grants.list_grants(a)}
    kept = listed[grants.UNPROMPTED_UPDATES]
    assert kept.granted is True and kept.granted_how == "offer" and kept.granted_at == NOW
    assert kept.evidence == {"standups_drafted": 10, "used_unchanged": 8, "since": "2026-11-20"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "capability, how, message",
    [
        ("suggestions", "page", "not something Piper can be granted"),
        ("hints", "chat", "not a way a person says yes"),
        ("hints", "migration", "not a way a person says yes"),
        ("hints", "mcp", "not a way a person says yes"),
        ("hints", "", "not a way a person says yes"),
    ],
)
async def test_a_grant_is_refused_before_anything_is_stored(accounts, capability, how, message):
    a, _b = accounts
    with pytest.raises(grants.GrantRefused, match=message):
        await grants.grant(a, capability, how)
    assert await _rows(a) == []


@pytest.mark.asyncio
async def test_a_grant_with_no_account_is_refused():
    with pytest.raises(grants.GrantRefused, match="no account"):
        await grants.grant(None, grants.HINTS, grants.HOW_PAGE)
    with pytest.raises(grants.GrantRefused, match="no account"):
        await grants.grant("not-a-uuid", grants.HINTS, grants.HOW_PAGE)


@pytest.mark.asyncio
async def test_an_account_that_does_not_exist_cannot_hold_a_grant():
    with pytest.raises(Exception) as exc:  # the foreign key refuses it
        await grants.grant(str(uuid4()), grants.HINTS, grants.HOW_PAGE)
    assert not isinstance(exc.value, grants.GrantRefused)


@pytest.mark.parametrize(
    "evidence",
    [
        {"note": "you used eight of your last ten standups unchanged"},  # a sentence
        {"standups_drafted": 10.5},
        {"standups_drafted": -1},
        {"standups_drafted": True},
        {"standups_drafted": [1, 2]},
        {"Standups Drafted": 10},
        {f"k{i}": i for i in range(13)},
        ["standups_drafted", 10],
        {"ref": "x" * 65},
    ],
    ids=[
        "a-sentence",
        "a-fraction",
        "negative",
        "a-boolean",
        "a-list",
        "a-name-with-spaces",
        "too-many",
        "not-a-mapping",
        "a-long-reference",
    ],
)
def test_evidence_is_counts_and_short_references_never_content(evidence):
    with pytest.raises(grants.GrantRefused):
        grants.checked_evidence(evidence)


def test_evidence_that_is_counts_and_references_is_kept_as_given():
    evidence = {"standups_drafted": 10, "used_unchanged": 8, "since": "2026-11-20"}
    assert grants.checked_evidence(evidence) == evidence
    assert grants.checked_evidence(None) is None


@pytest.mark.asyncio
async def test_refused_evidence_stores_nothing(accounts):
    a, _b = accounts
    with pytest.raises(grants.GrantRefused):
        await grants.grant(a, grants.HINTS, grants.HOW_OFFER, {"note": "some message text"})
    assert await _rows(a) == []


# ── revoke ──


@pytest.mark.asyncio
async def test_a_revoke_is_true_on_the_next_read_and_keeps_the_record(accounts):
    a, b = accounts
    await grants.grant(a, grants.HINTS, grants.HOW_PAGE, now=NOW)
    await grants.grant(b, grants.HINTS, grants.HOW_PAGE, now=NOW)
    later = NOW + timedelta(hours=1)
    assert await grants.revoke(a, grants.HINTS, now=later) is True
    assert await grants.has_grant(a, grants.HINTS) is False
    assert await grants.has_grant(b, grants.HINTS) is True  # the other account is untouched
    assert await _rows(a) == [("hints", "revoked", "page")]
    kept = {g.capability: g for g in await grants.list_grants(a)}[grants.HINTS]
    assert kept.granted is False and kept.revoked_at == later and kept.granted_at == NOW


@pytest.mark.asyncio
async def test_revoking_what_was_never_granted_writes_nothing(accounts):
    a, _b = accounts
    assert await grants.revoke(a, grants.HINTS) is True
    assert await _rows(a) == []
    with pytest.raises(grants.GrantRefused):
        await grants.revoke(a, "suggestions")


@pytest.mark.asyncio
async def test_granting_again_after_a_revoke_clears_the_revoke(accounts):
    a, _b = accounts
    await grants.grant(a, grants.HINTS, grants.HOW_PAGE, now=NOW)
    await grants.revoke(a, grants.HINTS, now=NOW + timedelta(hours=1))
    await grants.grant(a, grants.HINTS, grants.HOW_OFFER, {"offers_taken": 3}, now=NOW)
    assert await _rows(a) == [("hints", "granted", "offer")]
    kept = {g.capability: g for g in await grants.list_grants(a)}[grants.HINTS]
    assert kept.revoked_at is None and kept.evidence == {"offers_taken": 3}


# ── the cooling period ──


@pytest.mark.asyncio
async def test_a_decline_cools_for_fourteen_days(accounts):
    a, b = accounts
    capability = grants.UNPROMPTED_UPDATES
    assert await grants.may_propose(a, capability, now=NOW) is True
    await grants.record_decline(a, capability, now=NOW)
    assert await grants.has_grant(a, capability) is False  # a decline grants nothing
    assert await _rows(a) == [("unprompted_updates", "none", None)]
    edge = NOW + timedelta(days=14)
    assert await grants.may_propose(a, capability, now=NOW + timedelta(minutes=1)) is False
    assert await grants.may_propose(a, capability, now=edge - timedelta(seconds=1)) is False
    assert await grants.may_propose(a, capability, now=edge) is True
    # Another capability and another account are not cooled by it.
    assert await grants.may_propose(a, grants.HINTS, now=NOW) is True
    assert await grants.may_propose(b, capability, now=NOW) is True


@pytest.mark.asyncio
async def test_what_is_already_granted_is_not_proposed_and_a_decline_never_revokes(accounts):
    a, _b = accounts
    await grants.grant(a, grants.HINTS, grants.HOW_PAGE, now=NOW)
    assert await grants.may_propose(a, grants.HINTS, now=NOW + timedelta(days=30)) is False
    await grants.record_decline(a, grants.HINTS, now=NOW)
    assert await grants.has_grant(a, grants.HINTS) is True


@pytest.mark.asyncio
async def test_a_revoked_capability_may_be_proposed_again_unless_it_is_cooling(accounts):
    a, _b = accounts
    await grants.grant(a, grants.HINTS, grants.HOW_PAGE, now=NOW)
    await grants.revoke(a, grants.HINTS, now=NOW)
    assert await grants.may_propose(a, grants.HINTS, now=NOW) is True
    await grants.record_decline(a, grants.HINTS, now=NOW)
    assert await grants.may_propose(a, grants.HINTS, now=NOW + timedelta(days=13)) is False


@pytest.mark.asyncio
@pytest.mark.parametrize("user_id", [None, "not-a-uuid"])
async def test_no_proposal_without_an_account(user_id):
    assert await grants.may_propose(user_id, grants.HINTS) is False
    assert await grants.may_propose(str(uuid4()), "suggestions") is False


# ── the page's read ──


@pytest.mark.asyncio
async def test_the_list_is_every_capability_in_registry_order(accounts):
    a, _b = accounts
    listed = await grants.list_grants(a)
    assert [g.capability for g in listed] == list(grants.CAPABILITIES)
    assert [g.granted for g in listed] == [False, False, False]


@pytest.mark.asyncio
async def test_the_list_raises_rather_than_show_everything_off(accounts, monkeypatch):
    a, _b = accounts

    def _broken():
        raise RuntimeError("database is away")

    with monkeypatch.context() as patched:
        patched.setattr(AsyncSessionFactory, "session_scope", staticmethod(_broken))
        with pytest.raises(RuntimeError):
            await grants.list_grants(a)


# ── custody: the erase plan, and no grant by migration ──


def test_the_erase_plan_deletes_an_accounts_grants():
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import erase_user

    steps = {s.table: s for s in erase_user.PLAN}
    assert "user_grants" in steps
    assert steps["user_grants"].action == "delete"
    assert "user_id" in steps["user_grants"].where
    tables = [s.table for s in erase_user.PLAN]
    assert tables.index("user_grants") < tables.index("users")


@pytest.mark.asyncio
async def test_deleting_the_account_removes_its_grants():
    user_id = str(uuid4())
    async with AsyncSessionFactory.session_scope() as session:
        await session.execute(
            text(
                """
                INSERT INTO users (id, username, email, password_hash, is_active,
                                   is_verified, created_at, updated_at, role, is_alpha)
                VALUES (:id, :name, :email, '', true, false, :now, :now, 'user', true)
                """
            ),
            {
                "id": user_id,
                "name": f"g2135_{user_id[:8]}",
                "email": f"g2135_{user_id[:8]}@example.com",
                "now": datetime.now(timezone.utc),
            },
        )
        await session.commit()
    await grants.grant(user_id, grants.HINTS, grants.HOW_PAGE)
    async with AsyncSessionFactory.session_scope() as session:
        await session.execute(text("DELETE FROM users WHERE id = :u"), {"u": user_id})
        await session.commit()
    assert await _rows(user_id) == []


def test_the_migration_adds_one_table_and_writes_no_row():
    src = (ROOT / "alembic" / "versions" / "y2135grants_user_grants.py").read_text("utf-8")
    code = src.split('"""', 2)[2]
    assert 'down_revision = "x2457extid"' in code
    assert code.count("op.create_table(") == 1
    for forbidden in ("op.execute", "bulk_insert", "INSERT", "UPDATE ", "op.add_column", "alter"):
        assert forbidden not in code, forbidden
    assert 'op.drop_table("user_grants")' in code
    # The migration and the model name the same columns.
    in_migration = set(re.findall(r'sa\.Column\("([a-z_]+)"', code))
    assert in_migration == {c.name for c in UserGrantDB.__table__.columns}


def test_nothing_else_reads_or_writes_the_table():
    """The one door. A second reader would be a second answer to 'may Piper do this?'."""
    import subprocess

    found = subprocess.run(
        ["git", "grep", "-l", "-e", "UserGrantDB", "-e", "user_grants", "--", "services", "web"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.split()
    assert sorted(found) == ["services/database/models.py", "services/trust/grants.py"]
