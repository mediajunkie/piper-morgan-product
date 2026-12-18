"""Issue 2547: ``services.llm.account_spend_store``, the stored count and limit.

LAYER: Postgres (the suite's test database) through the real ``AsyncSessionFactory``.
DENOMINATOR: no row; the first add; a second add in the same period; the rollover by
period key (totals restart, the limit stays, the 80% mark clears); the 80% mark set
once and only by the add that crosses it, against the default and against a person's
own limit; ``set_cap`` (insert, update, its refusals, another account untouched);
``view``; numbers-only columns; the migration's shape against the model; the erase plan.
"""

import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import text

from services.database.models import AccountSpendDB
from services.database.session_factory import AsyncSessionFactory
from services.llm import account_spend_store as store
from services.llm.spend_cap import ACCOUNT_DEFAULT_CAP_USD, ACCOUNT_WARN_FRACTION

ROOT = Path(__file__).resolve().parents[4]
# Two consecutive days that are always AFTER the real today. ``set_cap`` stamps a row with
# the real current day, and the store never moves a row's period backwards, so a fixed
# date that the calendar has passed would be the "older key" case and not the one these
# tests mean. (The first version used 2026-12-07 and -08 and began failing the moment UTC
# reached the 8th, caught by a full suite that afternoon.)
DAY1, DAY2 = "2999-01-01", "2999-01-02"
KW = {"default_cap_usd": ACCOUNT_DEFAULT_CAP_USD, "warn_fraction": ACCOUNT_WARN_FRACTION}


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
                    "name": f"s2547_{user_id[:8]}",
                    "email": f"s2547_{user_id[:8]}@example.com",
                    "now": datetime.now(timezone.utc),
                },
            )
        await session.commit()
    try:
        yield ids
    finally:
        async with AsyncSessionFactory.session_scope() as session:
            for user_id in ids:
                await session.execute(
                    text("DELETE FROM account_spend WHERE user_id = CAST(:u AS uuid)"),
                    {"u": user_id},
                )
                await session.execute(
                    text("DELETE FROM users WHERE id = CAST(:u AS uuid)"), {"u": user_id}
                )
            await session.commit()


async def _row(user_id):
    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(
            text("SELECT * FROM account_spend WHERE user_id = CAST(:u AS uuid)"), {"u": user_id}
        )
        return result.mappings().first()


@pytest.mark.asyncio
async def test_no_row_reads_as_zero_against_the_default(accounts):
    count = await store.read(accounts[0], DAY1)
    assert (count.counted_usd, count.cap_usd) == (0.0, ACCOUNT_DEFAULT_CAP_USD)


@pytest.mark.asyncio
async def test_adds_in_one_period_accumulate_per_account(accounts):
    me, other = accounts
    assert await store.add(me, DAY1, 0.25, 0.0, **KW) is None
    assert await store.add(me, DAY1, 0.50, 0.125, **KW) is None
    await store.add(other, DAY1, 1.0, 0.0, **KW)
    assert (await store.read(me, DAY1)).counted_usd == pytest.approx(0.875)
    assert (await store.read(other, DAY1)).counted_usd == pytest.approx(1.0)
    row = await _row(me)
    assert (float(row["measured_usd"]), float(row["estimated_usd"])) == (0.75, 0.125)


@pytest.mark.asyncio
async def test_a_row_from_an_earlier_period_reads_as_zero_and_the_next_add_restarts_it(accounts):
    me = accounts[0]
    await store.set_cap(me, 20)
    await store.add(me, DAY1, 17.0, 0.0, **KW)  # crosses 80% of 20
    assert (await _row(me))["warned_at"] is not None
    # read time: the row still says day 1, so day 2 counts as zero, with no job run
    count = await store.read(me, DAY2)
    assert (count.counted_usd, count.cap_usd) == (0.0, 20.0)
    assert await store.add(me, DAY2, 0.5, 0.0, **KW) is None
    row = await _row(me)
    assert row["period_key"] == DAY2
    assert float(row["measured_usd"]) == 0.5 and float(row["estimated_usd"]) == 0.0
    assert row["warned_at"] is None  # a new period can warn again
    assert float(row["cap_usd"]) == 20.0  # the person's limit outlives the period


@pytest.mark.asyncio
async def test_a_late_add_after_the_rollover_never_moves_the_row_backwards(accounts):
    """Arch's pin (mail 01M98HY5Y2). A turn that fixed yesterday's key settles after
    another turn has moved the row to today: its dollars are added to today's row, the
    row stays on today, and nothing already counted today is lost."""
    me = accounts[0]
    await store.add(me, DAY1, 3.0, 0.0, **KW)
    await store.add(me, DAY2, 9.0, 0.0, **KW)  # another turn starts the new day: $9, marked
    marked = (await _row(me))["warned_at"]
    assert marked is not None
    assert await store.add(me, DAY1, 0.75, 0.0, **KW) is None  # the late settle
    row = await _row(me)
    assert row["period_key"] == DAY2
    assert float(row["measured_usd"]) == 9.75
    assert row["warned_at"] == marked
    assert (await store.read(me, DAY2)).counted_usd == pytest.approx(9.75)


@pytest.mark.asyncio
async def test_a_timezone_moved_west_reads_and_adds_against_the_row_as_it_stands(accounts):
    """Arch's pin: the person's day key steps back (their zone moved west). The row is
    newer than the call's key, so it counts in full and is not reset: the cap can't be
    emptied by changing a timezone."""
    me = accounts[0]
    await store.add(me, DAY2, 9.5, 0.0, **KW)
    assert (await store.read(me, DAY1)).counted_usd == pytest.approx(9.5)
    await store.add(me, DAY1, 0.25, 0.0, **KW)
    row = await _row(me)
    assert (row["period_key"], float(row["measured_usd"])) == (DAY2, 9.75)


@pytest.mark.asyncio
async def test_the_same_day_adds_and_keeps_its_mark(accounts):
    """Arch's pin, the plain case: same key, the totals add and the mark stays."""
    me = accounts[0]
    assert await store.add(me, DAY1, 8.5, 0.0, **KW) == 85
    marked = (await _row(me))["warned_at"]
    assert await store.add(me, DAY1, 0.5, 0.25, **KW) is None
    row = await _row(me)
    assert (row["period_key"], float(row["measured_usd"]), float(row["estimated_usd"])) == (
        DAY1,
        9.0,
        0.25,
    )
    assert row["warned_at"] == marked


@pytest.mark.asyncio
async def test_the_80_percent_mark_is_set_once_by_the_add_that_crosses_it(accounts):
    me = accounts[0]
    assert await store.add(me, DAY1, 7.99, 0.0, **KW) is None  # $7.99 of $10
    assert await store.add(me, DAY1, 0.01, 0.0, **KW) == 80  # $8.00: this one crosses
    assert await store.add(me, DAY1, 0.50, 0.0, **KW) is None  # already marked
    assert await store.add(me, DAY1, 5.00, 0.0, **KW) is None  # past the limit, still once


@pytest.mark.asyncio
async def test_a_first_add_that_alone_crosses_the_mark_says_so(accounts):
    assert await store.add(accounts[0], DAY1, 0.0, 8.5, **KW) == 85


@pytest.mark.asyncio
async def test_the_mark_follows_the_persons_own_limit(accounts):
    me = accounts[0]
    await store.set_cap(me, 100)
    assert await store.add(me, DAY1, 79.0, 0.0, **KW) is None
    assert await store.add(me, DAY1, 1.0, 0.0, **KW) == 80


@pytest.mark.asyncio
async def test_set_cap_writes_only_that_account_and_keeps_the_totals(accounts):
    me, other = accounts
    await store.add(me, await store.current_period_key(me), 1.5, 0.0, **KW)
    assert await store.set_cap(me, "25.509") == 25.51
    assert await _row(other) is None
    seen = await store.view(me)
    assert (seen.used_usd, seen.cap_usd, seen.is_default) == (1.5, 25.51, False)
    assert (await store.view(other)).is_default is True


@pytest.mark.parametrize("bad", [0, -1, "abc", None, True, float("nan"), 10_000.01, [5]])
def test_a_limit_must_be_a_number_above_zero_and_at_most_ten_thousand(bad):
    with pytest.raises(ValueError):
        store.checked_cap(bad)


@pytest.mark.asyncio
async def test_the_period_is_the_persons_day(accounts, monkeypatch):
    late = datetime(2026, 12, 8, 6, 30, tzinfo=timezone.utc)  # 22:30 on the 7th in Los Angeles

    async def los_angeles(user_id):
        return "America/Los_Angeles"

    async def unknown(user_id):
        return None

    monkeypatch.setattr("services.utils.user_timezone.get_user_timezone", los_angeles)
    assert await store.current_period_key(accounts[0], now=late) == "2026-12-07"
    monkeypatch.setattr("services.utils.user_timezone.get_user_timezone", unknown)
    assert await store.current_period_key(accounts[0], now=late) == "2026-12-08"


def test_the_table_holds_numbers_only():
    """HOST's condition 1: no column that could hold text from a turn, or a key."""
    columns = {c.name: str(c.type) for c in AccountSpendDB.__table__.columns}
    assert set(columns) == {
        "id", "user_id", "period_key", "measured_usd", "estimated_usd", "cap_usd",
        "warned_at", "created_at", "updated_at",
    }  # fmt: skip
    assert columns["period_key"] == "VARCHAR(10)"  # a date, nothing longer fits


def test_the_migration_matches_the_model():
    source = (ROOT / "alembic/versions/z2547spend_account_spend.py").read_text()
    assert 'down_revision = "y2135grants"' in source
    assert "has_table" not in source and "IF NOT EXISTS" not in source  # issue 2372
    named = set(re.findall(r'sa\.Column\("(\w+)"', source))
    assert named == {c.name for c in AccountSpendDB.__table__.columns}


def test_the_erase_plan_deletes_the_row():
    source = (ROOT / "services/account_data/owner_inventory.py").read_text()
    assert 'Step("account_spend", _own("user_id")' in source
