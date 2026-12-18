"""Issue 2651: where today's counted spend went, by provider and model.

LAYER: three. (1) ``account_spend_store.add_split`` and ``split_view`` against Postgres
(the suite's test database) through the real ``AsyncSessionFactory``. (2) The settle
path in ``services.llm.spend_cap`` with a stand-in store. (3) The words a person reads,
as pure functions. The page itself is in ``tests/unit/web/test_spending_limit_page_2547.py``.
DENOMINATOR: Arch's five pins (mail 01M9PDCF24): a split failure leaves the total
written; owed amounts don't land on a model; two concurrent settles on one model add
up; the provider comes from the leg; "not split" is zero or more and absent under half
a cent. HOST's two (mail 01M9PDX04D): the columns are exactly six; today's rows survive
and older ones go. Plus: another account untouched, the labels' bounds, the erase plan,
the cascade, the counts line, and the migration's shape against the model.
"""

import ast
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import text

from services.database.models import AccountSpendSplitDB
from services.database.session_factory import AsyncSessionFactory
from services.llm import account_spend_store as store
from services.llm import account_spend_words as words
from services.llm import request_key as rk
from services.llm import spend_cap as sc

ROOT = Path(__file__).resolve().parents[4]
DAY1, DAY2 = "2999-01-01", "2999-01-02"  # always after the real today
SONNET, HAIKU = "claude-sonnet-4-6", "claude-haiku-4-5"
SIX = ["user_id", "period_key", "provider", "model", "measured_usd", "estimated_usd"]


@pytest.fixture
async def accounts():
    """Two made-up accounts in the real test database, removed afterwards."""
    ids = [str(uuid4()), str(uuid4())]
    async with AsyncSessionFactory.session_scope() as session:
        for user_id in ids:
            await session.execute(
                text(
                    "INSERT INTO users (id, username, email, password_hash, is_active, "
                    "is_verified, created_at, updated_at, role, is_alpha) "
                    "VALUES (:id, :name, :email, '', true, false, :now, :now, 'user', true)"
                ),
                {
                    "id": user_id,
                    "name": f"s2651_{user_id[:8]}",
                    "email": f"s2651_{user_id[:8]}@example.com",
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
                    text("DELETE FROM users WHERE id = CAST(:u AS uuid)"), {"u": user_id}
                )
            await session.commit()


async def _rows(user_id):
    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(
            text(
                "SELECT period_key, provider, model, measured_usd, estimated_usd "
                "FROM account_spend_split WHERE user_id = CAST(:u AS uuid) "
                "ORDER BY period_key, provider, model"
            ),
            {"u": user_id},
        )
        return [
            (r.period_key, r.provider, r.model, float(r.measured_usd), float(r.estimated_usd))
            for r in result.all()
        ]


# ── the store, against Postgres ──


@pytest.mark.asyncio
async def test_a_first_add_makes_one_row_and_a_second_adds_to_it(accounts):
    me, _ = accounts
    await store.add_split(me, DAY1, "anthropic", SONNET, 0.10, 0.0)
    await store.add_split(me, DAY1, "anthropic", SONNET, 0.05, 0.02)
    assert await _rows(me) == [(DAY1, "anthropic", SONNET, 0.15, 0.02)]


@pytest.mark.asyncio
async def test_two_models_and_two_providers_are_separate_rows(accounts):
    me, _ = accounts
    await store.add_split(me, DAY1, "anthropic", SONNET, 0.10, 0.0)
    await store.add_split(me, DAY1, "anthropic", HAIKU, 0.01, 0.0)
    await store.add_split(me, DAY1, "openai", "gpt-4o", 0.20, 0.0)
    assert [r[1:3] for r in await _rows(me)] == [
        ("anthropic", HAIKU),
        ("anthropic", SONNET),
        ("openai", "gpt-4o"),
    ]


@pytest.mark.asyncio
async def test_concurrent_adds_on_one_model_all_count(accounts):
    me, _ = accounts
    await asyncio.gather(
        *[store.add_split(me, DAY1, "anthropic", SONNET, 0.01, 0.0) for _ in range(12)]
    )
    rows = await _rows(me)
    assert len(rows) == 1
    assert rows[0][3] == pytest.approx(0.12, abs=1e-6)


@pytest.mark.asyncio
async def test_todays_rows_survive_and_earlier_days_go(accounts):
    me, other = accounts
    await store.add_split(me, DAY1, "anthropic", SONNET, 0.10, 0.0)
    await store.add_split(me, DAY1, "openai", "gpt-4o", 0.20, 0.0)
    await store.add_split(other, DAY1, "anthropic", SONNET, 0.30, 0.0)
    await store.add_split(me, DAY2, "anthropic", HAIKU, 0.01, 0.0)
    assert await _rows(me) == [(DAY2, "anthropic", HAIKU, 0.01, 0.0)]
    # Another account's earlier day is not this account's to delete.
    assert await _rows(other) == [(DAY1, "anthropic", SONNET, 0.30, 0.0)]


@pytest.mark.asyncio
async def test_a_late_settle_for_yesterday_never_deletes_today(accounts):
    me, _ = accounts
    await store.add_split(me, DAY2, "anthropic", SONNET, 0.10, 0.0)
    await store.add_split(
        me, DAY1, "anthropic", SONNET, 0.04, 0.0
    )  # a turn that began before midnight
    assert (DAY2, "anthropic", SONNET, 0.10, 0.0) in await _rows(me)
    assert [r.usd for r in await store.split_view(me, DAY2)] == [0.10]


async def _counts_script_number(name):
    from scripts.beta_counts_names_only import QUERIES

    async with AsyncSessionFactory.session_scope() as session:
        return (await session.execute(text(dict(QUERIES)[name]))).scalar_one()


@pytest.mark.asyncio
async def test_the_counts_scripts_two_split_numbers(accounts):
    """The counts script's numbers (Arch and HOST, 12-13): an account with one day of rows, on
    two models, adds one distinct account and no account holding two days; a late settle for
    yesterday is the one way an account holds two days, until its next spend."""
    me, other = accounts
    two_days = "account_spend_split.accounts_holding_more_than_one_day"
    distinct = "account_spend_split.distinct_accounts"
    days_before = await _counts_script_number(two_days)
    distinct_before = await _counts_script_number(distinct)
    await store.add_split(me, DAY1, "anthropic", SONNET, 0.10, 0.0)
    await store.add_split(me, DAY1, "anthropic", HAIKU, 0.01, 0.0)
    await store.add_split(other, DAY1, "anthropic", SONNET, 0.30, 0.0)
    await store.add_split(me, DAY2, "anthropic", SONNET, 0.10, 0.0)
    assert await _counts_script_number(distinct) == distinct_before + 2
    assert await _counts_script_number(two_days) == days_before
    await store.add_split(me, DAY1, "anthropic", SONNET, 0.04, 0.0)  # began before midnight
    assert await _counts_script_number(two_days) == days_before + 1
    await store.add_split(me, DAY2, "anthropic", SONNET, 0.01, 0.0)
    assert await _counts_script_number(two_days) == days_before


@pytest.mark.asyncio
async def test_the_view_is_one_day_only_largest_first(accounts):
    me, other = accounts
    await store.add_split(me, DAY2, "anthropic", HAIKU, 0.01, 0.0)
    await store.add_split(me, DAY2, "openai", "gpt-4o", 0.20, 0.05)
    await store.add_split(other, DAY2, "anthropic", SONNET, 9.0, 0.0)
    view = await store.split_view(me, DAY2)
    assert [(r.provider, r.model, round(r.usd, 6)) for r in view] == [
        ("openai", "gpt-4o", 0.25),
        ("anthropic", HAIKU, 0.01),
    ]
    assert await store.split_view(me, DAY1) == []


@pytest.mark.asyncio
async def test_an_empty_label_is_refused_and_a_long_one_is_cut(accounts):
    me, _ = accounts
    for provider, model in (("", SONNET), ("anthropic", ""), ("  ", SONNET), (None, SONNET)):
        with pytest.raises(ValueError):
            await store.add_split(me, DAY1, provider, model, 0.1, 0.0)
    assert await _rows(me) == []
    await store.add_split(me, DAY1, "p" * 80, "m" * 300, 0.1, 0.0)
    ((_, provider, model, _, _),) = await _rows(me)
    assert provider == "p" * store.SPLIT_PROVIDER_MAX == "p" * 32
    assert model == "m" * store.SPLIT_MODEL_MAX == "m" * 100


@pytest.mark.asyncio
async def test_deleting_the_account_deletes_its_rows(accounts):
    me, _ = accounts
    await store.add_split(me, DAY1, "anthropic", SONNET, 0.10, 0.0)
    async with AsyncSessionFactory.session_scope() as session:
        await session.execute(text("DELETE FROM users WHERE id = CAST(:u AS uuid)"), {"u": me})
        await session.commit()
    assert await _rows(me) == []


# ── HOST's rule: dollars and our own labels only, exactly six columns ──


def test_the_model_has_exactly_the_six_columns():
    assert [c.name for c in AccountSpendSplitDB.__table__.columns] == SIX
    assert [c.name for c in AccountSpendSplitDB.__table__.primary_key.columns] == SIX[:4]
    assert AccountSpendSplitDB.__table__.c.provider.type.length == 32
    assert AccountSpendSplitDB.__table__.c.model.type.length == 100
    doc = " ".join(AccountSpendSplitDB.__doc__.split())
    assert (
        "Dollars and our own labels only, never a prompt, reply, key, key tail or any text "
        "from the person" in doc
    )


@pytest.mark.asyncio
async def test_the_table_in_the_database_has_exactly_the_six_columns():
    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(
            text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name = 'account_spend_split' ORDER BY ordinal_position"
            )
        )
        assert [r[0] for r in result.all()] == SIX


def test_the_migration_matches_the_model_and_only_adds():
    source = (ROOT / "alembic/versions/b2651split_account_spend_split.py").read_text()
    assert 'revision = "b2651split"' in source and 'down_revision = "a2573people"' in source
    for name in SIX:
        assert f'sa.Column("{name}"' in source, name
    assert source.count("sa.Column(") == 6
    assert 'sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE")' in source
    assert "sa.String(length=32)" in source and "sa.String(length=100)" in source
    tree = ast.parse(source)
    calls = [
        n.func.attr
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
        if isinstance(n.func.value, ast.Name) and n.func.value.id == "op"
    ]
    assert calls == ["create_table", "drop_table"]  # upgrade adds one table; downgrade drops it
    assert "if_not_exists" not in source and "has_table" not in source


def test_the_erase_plan_and_the_counts_script_name_the_table():
    erase = (ROOT / "services/account_data/owner_inventory.py").read_text()
    assert '"account_spend_split",\n        _own("user_id"),' in erase
    counts = (ROOT / "scripts/beta_counts_names_only.py").read_text()
    assert '("account_spend_split.rows", "SELECT count(*) FROM account_spend_split")' in counts


# ── the settle path, with a stand-in store ──

ACCOUNT = "11111111-2222-3333-4444-555555555555"


class FakeStore:
    def __init__(self):
        self.adds, self.splits = [], []
        self.fail_add = self.fail_split = False

    async def current_period_key(self, account_id):
        return DAY1

    async def read(self, account_id, period_key):
        return sc.AccountCount(counted_usd=0.0, cap_usd=sc.ACCOUNT_DEFAULT_CAP_USD)

    async def add(self, account_id, period_key, measured, estimated, **kw):
        if self.fail_add:
            raise RuntimeError("database is down")
        self.adds.append((round(measured, 6), round(estimated, 6)))
        return None

    async def add_split(self, account_id, period_key, provider, model, measured, estimated):
        if self.fail_split:
            raise RuntimeError("database is down")
        self.splits.append(
            (account_id, period_key, provider, model, round(measured, 6), round(estimated, 6))
        )


@pytest.fixture
def fake(monkeypatch):
    stand_in = FakeStore()
    monkeypatch.setattr(sc, "_account_store", lambda: stand_in)
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    yield stand_in
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()


def _bound():
    return rk.request_api_key({"anthropic": "person-key"}, account_id=ACCOUNT)


USAGE = {"input_tokens": 1000, "output_tokens": 100}  # sonnet: $0.003 + $0.0015


@pytest.mark.asyncio
async def test_a_settled_call_writes_the_total_then_its_own_split_row(fake):
    with _bound():
        r = await sc.reserve_account_call(SONNET, 3000, 500, provider="anthropic")
        assert r.provider == "anthropic"
        await sc.settle_account_call(r, USAGE)
    assert fake.adds == [(0.0045, 0.0)]
    assert fake.splits == [(ACCOUNT, DAY1, "anthropic", SONNET, 0.0045, 0.0)]


@pytest.mark.asyncio
async def test_a_call_with_no_token_counts_splits_its_estimate(fake):
    with _bound():
        r = await sc.reserve_account_call(SONNET, 3000, 500, provider="anthropic")
        await sc.settle_account_call(r, None)
    assert fake.adds[0][0] == 0.0 and fake.adds[0][1] > 0
    assert fake.splits[0][4:] == (0.0, fake.adds[0][1])


@pytest.mark.asyncio
async def test_a_split_failure_leaves_the_total_written_and_raises_nothing(fake, monkeypatch):
    logged = []
    monkeypatch.setattr(sc, "_log_account", lambda event, account, error: logged.append(event))
    fake.fail_split = True
    with _bound():
        r = await sc.reserve_account_call(SONNET, 3000, 500, provider="anthropic")
        await sc.settle_account_call(r, USAGE)  # must not raise
    assert fake.adds == [(0.0045, 0.0)]
    assert fake.splits == []
    assert logged == ["account_spend_split_write_failed"]
    assert sc._account_unrecorded == {}  # nothing is owed: the total was written


@pytest.mark.asyncio
async def test_owed_amounts_go_to_the_total_and_to_no_model(fake):
    with _bound():
        fake.fail_add = True
        first = await sc.reserve_account_call(SONNET, 3000, 500, provider="anthropic")
        await sc.settle_account_call(first, USAGE)  # its write fails; $0.0045 is owed
        assert fake.splits == []  # no total, so no split row for it either
        fake.fail_add = False
        second = await sc.reserve_account_call(HAIKU, 3000, 500, provider="anthropic")
        await sc.settle_account_call(second, {"input_tokens": 1000, "output_tokens": 0})
    own = sc.usage_usd(HAIKU, {"input_tokens": 1000, "output_tokens": 0})
    assert fake.adds == [(round(own + 0.0045, 6), 0.0)]  # the total carries the owed call
    assert fake.splits == [(ACCOUNT, DAY1, "anthropic", HAIKU, round(own, 6), 0.0)]


@pytest.mark.asyncio
async def test_no_provider_or_not_billed_writes_no_split_row(fake):
    with _bound():
        unnamed = await sc.reserve_account_call(SONNET, 3000, 500)
        assert unnamed.provider is None
        await sc.settle_account_call(unnamed, USAGE)
        refused = await sc.reserve_account_call(SONNET, 3000, 500, provider="anthropic")
        await sc.settle_account_call(refused, None, not_billed=True)
    assert len(fake.adds) == 1 and fake.splits == []


@pytest.mark.asyncio
async def test_the_legs_question_carries_the_provider(fake):
    with _bound():
        held = await sc.areserve_call(SONNET, 3000, 500, provider="openai")
        assert held.account.provider == "openai"
        await sc.asettle_call(held, USAGE)
    assert fake.splits[0][2] == "openai"


def test_each_provider_leg_names_itself_and_nothing_parses_a_model_name():
    """The provider is the leg's own literal, in the order the legs appear in the file:
    the Anthropic leg, then the OpenAI leg. No code derives it from the model string."""
    source = (ROOT / "services/llm/clients.py").read_text()
    tree = ast.parse(source)
    given = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "areserve_call"
        ):
            (provider,) = [k.value for k in node.keywords if k.arg == "provider"]
            assert isinstance(provider, ast.Constant)
            given.append((node.lineno, provider.value))
    assert [name for _, name in sorted(given)] == ["anthropic", "openai"]
    anthropic_line, openai_line = (line for line, _ in sorted(given))
    lines = source.splitlines()
    assert any("anthropic_client_for_request()" in l for l in lines[:anthropic_line])
    assert any("OpenAI(" in l for l in lines[anthropic_line:openai_line])
    cap = (ROOT / "services/llm/spend_cap.py").read_text()
    for guess in ('startswith("claude', 'startswith("gpt', '"claude" in', '"gpt" in'):
        assert guess not in cap, guess


# ── the words ──


def test_the_fixed_lines_are_cxos():
    assert words.SPLIT_HEADING == "Where today's count went"
    assert words.SPLIT_EMPTY_LINE == "Nothing counted yet today."
    assert (
        words.SPLIT_FAILED_LINE
        == "I couldn't read which provider answered. The total above is still right."
    )
    assert words.split_row_line("anthropic", SONNET, 0.42) == f"Anthropic, {SONNET}: about $0.42"
    assert words.split_row_line("openai", "gpt-4o", 1.5) == "OpenAI, gpt-4o: about $1.50"
    assert words.unsplit_line(0.03) == "Not split by model: about $0.03"


def test_rows_then_the_remainder():
    lines = words.split_lines(0.45, [("anthropic", SONNET, 0.42)])
    assert lines == [f"Anthropic, {SONNET}: about $0.42", "Not split by model: about $0.03"]


def test_a_remainder_of_half_a_cent_or_less_shows_no_row():
    rows = [("anthropic", SONNET, 0.42)]
    assert words.split_lines(0.425, rows) == [f"Anthropic, {SONNET}: about $0.42"]
    assert words.split_lines(0.42, rows) == [f"Anthropic, {SONNET}: about $0.42"]
    assert len(words.split_lines(0.4251, rows)) == 2


def test_rows_above_the_total_show_the_rows_and_no_remainder_line():
    rows = [("anthropic", SONNET, 0.42), ("openai", "gpt-4o", 0.20)]
    assert words.split_exceeds_total(0.50, rows) is True
    assert words.split_lines(0.50, rows) == [
        f"Anthropic, {SONNET}: about $0.42",
        "OpenAI, gpt-4o: about $0.20",
    ]
    assert words.split_exceeds_total(0.62, rows) is False
    assert words.split_exceeds_total(0.616, rows) is False  # rounding, not an excess


def _cents(line: str) -> int:
    return int(round(float(line.rsplit("$", 1)[1].replace(",", "")) * 100))


def test_the_shown_rows_add_up_to_the_shown_total():
    """CXO's read of beta, 12-13: $0.06 and $0.01 under a total of $0.08. Each row
    rounded on its own can land a cent short of the rounded total."""
    haiku = "claude-haiku-4-5"
    rows = [("anthropic", SONNET, 0.0640), ("anthropic", haiku, 0.0140)]
    assert words.used_line(0.078).endswith("about $0.08")
    lines = words.split_lines(0.078, rows)
    assert lines == [f"Anthropic, {SONNET}: about $0.07", f"Anthropic, {haiku}: about $0.01"]
    assert sum(_cents(line) for line in lines) == 8


def test_the_missing_cent_goes_to_the_largest_part_left_over():
    rows = [("anthropic", SONNET, 0.0610), ("openai", "gpt-4o", 0.0148)]
    # 7.58 cents shows as $0.08; 6 + 1 is 7, and gpt-4o has the larger part left over.
    assert words.split_lines(0.0758, rows) == [
        f"Anthropic, {SONNET}: about $0.06",
        "OpenAI, gpt-4o: about $0.02",
    ]


def test_the_rows_and_the_not_split_line_add_up_together():
    rows = [("anthropic", SONNET, 0.0649), ("openai", "gpt-4o", 0.0149)]
    lines = words.split_lines(0.1048, rows)  # shows $0.10; 0.025 is not split
    assert lines[-1].startswith("Not split by model: about $")
    assert sum(_cents(line) for line in lines) == 10


def test_adding_up_holds_across_many_amounts():
    import random

    rng = random.Random(2651)
    for _ in range(2000):
        rows = [
            ("anthropic", f"m{i}", rng.randint(0, 99999) / 1e5) for i in range(rng.randint(1, 5))
        ]
        total = sum(usd for _, _, usd in rows) + rng.choice([0.0, 0.0, rng.randint(0, 9999) / 1e5])
        lines = words.split_lines(total, rows)
        assert sum(_cents(line) for line in lines) == _cents(words.used_line(total)), (total, rows)
        for (_, _, usd), line in zip(rows, lines):
            assert abs(_cents(line) - usd * 100) < 1, (usd, line)


def test_nothing_counted_and_a_total_with_no_rows():
    assert words.split_lines(0.0, []) == ["Nothing counted yet today."]
    assert words.split_lines(0.004, []) == ["Nothing counted yet today."]
    assert words.split_lines(0.30, []) == ["Not split by model: about $0.30"]
