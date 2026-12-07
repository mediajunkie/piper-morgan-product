"""Issue 2547: the account spend cap, the in-memory half and the provider legs' hooks.

LAYER: ``services.llm.spend_cap`` with a stand-in for the stored row (the store has its
own file against Postgres), and the Anthropic leg with a stand-in SDK client. No
route, no page, no words: this change counts and refuses; nothing a person reads yet.
DENOMINATOR: who is counted (an account, nobody, a shadow task); a call under the
limit; the limit reached on a turn's first call and part way; per-call refusal; calls
in flight; an unreadable count; a call that can't be recorded; no token counts; a
model the provider refused to the key; the 80% mark; the run cap beside it; the leg
sending nothing on a refusal; every app model priced.
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from services.llm import request_key as rk
from services.llm import spend_cap as sc
from services.llm.clients import LLMClient

MODEL = "claude-sonnet-4-6"  # $3 in, $15 out per million tokens
ACCOUNT = "11111111-2222-3333-4444-555555555555"


class FakeStore:
    """Stands in for ``account_spend_store``: one account's row, in memory."""

    def __init__(self, counted=0.0, cap=sc.ACCOUNT_DEFAULT_CAP_USD):
        self.counted = counted
        self.cap = cap
        self.adds = []
        self.fail_read = False
        self.fail_add = False
        self.crossed = None  # the percent the next add reports at the 80% mark
        self.period_reads = 0

    async def current_period_key(self, account_id):
        self.period_reads += 1
        return "2026-12-07"

    async def read(self, account_id, period_key):
        if self.fail_read:
            raise RuntimeError("database is down")
        return sc.AccountCount(counted_usd=self.counted, cap_usd=self.cap)

    async def add(self, account_id, period_key, measured, estimated, **kw):
        if self.fail_add:
            raise RuntimeError("database is down")
        self.adds.append((account_id, period_key, round(measured, 6), round(estimated, 6)))
        self.counted += measured + estimated
        return self.crossed


@pytest.fixture
def store(monkeypatch):
    fake = FakeStore()
    monkeypatch.setattr(sc, "_account_store", lambda: fake)
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    yield fake
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()


def bound(account=ACCOUNT):
    return rk.request_api_key({"anthropic": "person-key"}, account_id=account)


# --- who is counted ---------------------------------------------------------------


@pytest.mark.asyncio
async def test_no_account_bound_means_no_account_cap(store):
    with rk.request_api_key("anonymous-header-key"):
        assert await sc.reserve_account_call(MODEL, 3000, 500) is None
    assert await sc.reserve_account_call(MODEL, 3000, 500) is None  # unbound
    assert store.adds == [] and store.period_reads == 0


@pytest.mark.asyncio
async def test_a_shadow_call_in_a_signed_in_turn_adds_nothing_and_the_turn_is_not_charged_for_it(
    store, monkeypatch
):
    monkeypatch.setenv(rk.SHADOW_LLM_KEY_ENV, "shadow-key")
    with bound():
        ctx, _ = rk.shadow_task_context()

        async def shadow():
            return await sc.reserve_account_call(MODEL, 3000, 500)

        import asyncio

        assert await asyncio.get_running_loop().create_task(shadow(), context=ctx) is None
        assert rk.request_turn_spend().paid_calls == 0
    assert store.adds == []


# --- counting ---------------------------------------------------------------------


@pytest.mark.asyncio
async def test_a_call_under_the_limit_is_counted_from_the_providers_token_counts(store):
    with bound():
        r = await sc.reserve_account_call(MODEL, 3000, 500)
        assert sc.account_committed_in_memory(ACCOUNT) == pytest.approx(r.upper)
        await sc.settle_account_call(r, {"input_tokens": 1000, "output_tokens": 200})
    # 1000 * $3 + 200 * $15 per million = $0.006
    assert store.adds == [(ACCOUNT, "2026-12-07", 0.006, 0.0)]
    assert sc.account_committed_in_memory(ACCOUNT) == 0.0


@pytest.mark.asyncio
async def test_a_call_with_no_token_counts_keeps_its_upper_estimate(store):
    with bound():
        r = await sc.reserve_account_call(MODEL, 3000, 500)
        await sc.settle_account_call(r, None)
    assert store.adds == [(ACCOUNT, "2026-12-07", 0.0, round(r.upper, 6))]


@pytest.mark.asyncio
async def test_a_model_the_provider_refused_to_this_key_counts_nothing(store):
    with bound():
        r = await sc.reserve_account_call(MODEL, 3000, 500)
        await sc.settle_account_call(r, None, not_billed=True)
    assert store.adds == []
    assert sc.account_committed_in_memory(ACCOUNT) == 0.0


@pytest.mark.asyncio
async def test_settling_twice_counts_once(store):
    with bound():
        r = await sc.reserve_account_call(MODEL, 3000, 500)
        await sc.settle_account_call(r, {"input_tokens": 1000, "output_tokens": 200})
        await sc.settle_account_call(r, {"input_tokens": 1000, "output_tokens": 200})
    assert len(store.adds) == 1


@pytest.mark.asyncio
async def test_the_period_is_read_once_a_turn(store):
    with bound():
        for _ in range(3):
            r = await sc.reserve_account_call(MODEL, 300, 50)
            await sc.settle_account_call(r, {"input_tokens": 100, "output_tokens": 10})
    assert store.period_reads == 1


# --- refusing ---------------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_limit_reached_on_a_turns_first_call_sends_nothing(store):
    store.counted = 9.999
    with bound():
        with pytest.raises(sc.AccountSpendCapReached) as refused:
            await sc.reserve_account_call(MODEL, 3000, 500)
        assert rk.request_turn_spend().paid_calls == 0
    assert refused.value.part_way is False
    assert isinstance(refused.value, sc.SpendCapReached)  # the legs already let it pass
    assert store.adds == [] and sc.account_committed_in_memory(ACCOUNT) == 0.0


@pytest.mark.asyncio
async def test_the_limit_reached_after_a_call_in_the_turn_says_part_way(store):
    store.cap = 0.02
    with bound():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, None)  # counted at its estimate
        store.counted = 0.02
        with pytest.raises(sc.AccountSpendCapReached) as refused:
            await sc.reserve_account_call(MODEL, 300, 50)
    assert refused.value.part_way is True


@pytest.mark.asyncio
async def test_a_refusal_is_per_call_a_raised_limit_lets_the_next_call_through(store):
    store.counted, store.cap = 10.0, 10.0
    with bound():
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 3000, 500)
    store.cap = 25.0  # the person saved a higher limit in Settings
    with bound():  # their next message
        assert await sc.reserve_account_call(MODEL, 3000, 500) is not None


@pytest.mark.asyncio
async def test_one_refusal_ends_the_turns_model_calls_even_a_smaller_one(store):
    store.cap = 0.02
    with bound():
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 30_000, 4000)  # too big for $0.02
        with pytest.raises(sc.AccountSpendCapReached) as again:
            await sc.reserve_account_call(MODEL, 30, 5)  # would fit, but the turn is over
        assert again.value.part_way is False
        assert rk.request_turn_spend().refused == "cap"
    with bound():
        assert await sc.reserve_account_call(MODEL, 30, 5) is not None


@pytest.mark.asyncio
async def test_a_refusal_inside_a_gathered_task_is_seen_by_the_code_that_started_the_turn(store):
    """Arch's pin: the mark is held by reference in the binding, not set on a copied
    context, so the route sees a refusal that happened in a child task."""
    import asyncio

    store.counted = 10.0

    async def child():
        try:
            await sc.reserve_account_call(MODEL, 3000, 500)
        except sc.SpendCapReached:
            return "swallowed, as the reply paths do"

    with bound():
        assert rk.request_turn_spend().refused is None
        await asyncio.gather(child(), child())
        await asyncio.get_running_loop().create_task(child())
        assert rk.request_turn_spend().refused == "cap"


@pytest.mark.asyncio
async def test_one_accounts_refusal_leaves_another_accounts_concurrent_turn_untouched(
    monkeypatch,
):
    """HOST's pin: the mark is per turn, never a module or process variable."""
    import asyncio

    other = "99999999-8888-7777-6666-555555555555"
    stores = {ACCOUNT: FakeStore(counted=10.0), other: FakeStore()}

    class Routed:
        async def current_period_key(self, account_id):
            return "2026-12-07"

        async def read(self, account_id, period_key):
            return await stores[account_id].read(account_id, period_key)

        async def add(self, account_id, *a, **kw):
            return await stores[account_id].add(account_id, *a, **kw)

    monkeypatch.setattr(sc, "_account_store", lambda: Routed())
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    a_refused = asyncio.Event()
    seen = {}

    async def turn_a():
        with bound(ACCOUNT):
            with pytest.raises(sc.AccountSpendCapReached):
                await sc.reserve_account_call(MODEL, 3000, 500)
            a_refused.set()
            seen["a"] = rk.request_turn_spend().refused

    async def turn_b():
        with bound(other):
            await a_refused.wait()  # B's turn is open while A is refused
            r = await sc.reserve_account_call(MODEL, 3000, 500)
            await sc.settle_account_call(r, {"input_tokens": 1000, "output_tokens": 200})
            seen["b"] = rk.request_turn_spend().refused

    await asyncio.gather(turn_a(), turn_b())
    assert seen == {"a": "cap", "b": None}
    assert len(stores[other].adds) == 1 and stores[ACCOUNT].adds == []


@pytest.mark.asyncio
async def test_a_new_period_lets_the_next_call_through(store):
    store.counted = 10.0
    with bound():
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 3000, 500)
    store.counted = 0.0  # the row's period differs now, so it reads as zero
    with bound():
        assert await sc.reserve_account_call(MODEL, 3000, 500) is not None


@pytest.mark.asyncio
async def test_calls_in_flight_count_against_the_limit(store):
    with bound():  # one turn, its call still in flight
        first = await sc.reserve_account_call(MODEL, 3000, 500)
        store.cap = first.upper * 1.5  # room for one such call, not two
        with bound():  # the same person's second turn, at the same time
            with pytest.raises(sc.AccountSpendCapReached):
                await sc.reserve_account_call(MODEL, 3000, 500)
        await sc.settle_account_call(first, {"input_tokens": 10, "output_tokens": 1})
    with bound():
        assert await sc.reserve_account_call(MODEL, 3000, 500) is not None


@pytest.mark.asyncio
async def test_a_count_that_cannot_be_read_refuses_and_is_not_the_limit_refusal(store, caplog):
    store.fail_read = True
    with bound():
        with pytest.raises(sc.AccountSpendUnreadable) as refused:
            await sc.reserve_account_call(MODEL, 3000, 500)
    assert refused.value.part_way is False
    assert not isinstance(refused.value, sc.SpendCapReached)
    assert isinstance(refused.value, sc.SpendCapUncounted)  # the legs let it pass too
    assert sc.account_committed_in_memory(ACCOUNT) == 0.0


@pytest.mark.asyncio
async def test_a_model_with_no_price_is_refused_under_an_account(store):
    with bound():
        with pytest.raises(sc.SpendCapReached):
            await sc.reserve_account_call("a-model-with-no-price", 3000, 500)
    assert store.adds == []


# --- a sent call that cannot be recorded (HOST's condition 2) -----------------------


@pytest.mark.asyncio
async def test_a_sent_call_that_cannot_be_recorded_is_kept_and_added_at_the_next_write(store):
    with bound():
        r1 = await sc.reserve_account_call(MODEL, 3000, 500)
        store.fail_add = True
        await sc.settle_account_call(r1, {"input_tokens": 1000, "output_tokens": 200})
        assert store.adds == []
        assert sc.account_committed_in_memory(ACCOUNT) == pytest.approx(0.006)
        store.fail_add = False
        r2 = await sc.reserve_account_call(MODEL, 3000, 500)
        await sc.settle_account_call(r2, {"input_tokens": 1000, "output_tokens": 200})
    assert store.adds == [(ACCOUNT, "2026-12-07", 0.012, 0.0)]
    assert sc.account_committed_in_memory(ACCOUNT) == 0.0


@pytest.mark.asyncio
async def test_an_unrecorded_amount_counts_against_the_limit_meanwhile(store):
    store.cap = 0.05
    with bound():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        store.fail_add = True
        await sc.settle_account_call(r, {"input_tokens": 10_000, "output_tokens": 1_000})  # $0.045
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 3000, 500)


@pytest.mark.asyncio
async def test_the_failed_write_is_logged_by_account_id_and_no_amount(store, monkeypatch):
    seen = []
    monkeypatch.setattr(
        sc, "_log_account", lambda event, account, error: seen.append((event, account))
    )
    with bound():
        r = await sc.reserve_account_call(MODEL, 3000, 500)
        store.fail_add = True
        await sc.settle_account_call(r, {"input_tokens": 1000, "output_tokens": 200})
    assert seen == [("account_spend_write_failed", ACCOUNT)]


# --- the 80% mark -----------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_settle_that_crosses_the_mark_tells_the_turn(store):
    with bound():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, {"input_tokens": 10, "output_tokens": 1})
        assert rk.request_turn_spend().warning_percent is None
        store.crossed = 83
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, {"input_tokens": 10, "output_tokens": 1})
        assert rk.request_turn_spend().warning_percent == 83


# --- the check before a turn starts -------------------------------------------------


@pytest.mark.asyncio
async def test_the_check_before_a_turn(store):
    with bound():
        assert await sc.precheck_account_turn() is None
    store.counted = 10.0
    with bound():
        assert await sc.precheck_account_turn() == "cap"  # at the limit, not only past it
    store.counted, store.fail_read = 0.0, True
    with bound():
        assert await sc.precheck_account_turn() == "unreadable"
    with rk.request_api_key("anonymous-header-key"):
        assert await sc.precheck_account_turn() is None
    assert await sc.precheck_account_turn() is None  # nothing bound


@pytest.mark.asyncio
async def test_the_check_counts_what_this_process_holds_in_memory(store):
    store.cap = 0.05
    with bound():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        store.fail_add = True
        await sc.settle_account_call(r, {"input_tokens": 10_000, "output_tokens": 1_500})  # $0.0525
    with bound():
        assert await sc.precheck_account_turn() == "cap"


@pytest.mark.asyncio
async def test_the_check_and_every_call_in_the_turn_use_one_period_key(store):
    with bound():
        await sc.precheck_account_turn()
        for _ in range(2):
            r = await sc.reserve_account_call(MODEL, 300, 50)
            await sc.settle_account_call(r, {"input_tokens": 10, "output_tokens": 1})
        assert rk.request_turn_spend().period_key == "2026-12-07"
    assert store.period_reads == 1
    assert {add[1] for add in store.adds} == {"2026-12-07"}


# --- the run cap beside it ----------------------------------------------------------


@pytest.mark.asyncio
async def test_the_legs_hook_asks_both_and_a_run_refusal_releases_the_accounts_hold(store):
    with sc.spend_cap(0.000001):
        with bound():
            with pytest.raises(sc.SpendCapReached) as refused:
                await sc.areserve_call(MODEL, 3000, 500)
            assert not isinstance(refused.value, sc.AccountSpendCapReached)
    assert sc.account_committed_in_memory(ACCOUNT) == 0.0 and store.adds == []


@pytest.mark.asyncio
async def test_with_neither_bound_the_hook_is_two_nones(store):
    with rk.request_api_key("anonymous-header-key"):
        r = await sc.areserve_call("a-model-with-no-price", 10, 10)
        await sc.asettle_call(r, None)
    assert (r.run, r.account) == (None, None)


# --- the Anthropic leg --------------------------------------------------------------

_USAGE = SimpleNamespace(
    input_tokens=1000, output_tokens=200, cache_creation_input_tokens=0, cache_read_input_tokens=0
)


def _leg(reply=None, error=None):
    calls = []
    client = MagicMock()

    def create(**kw):
        calls.append(kw)
        if error is not None:
            raise error
        return SimpleNamespace(parse=lambda: reply, retries_taken=0, status_code=200)

    client.messages.with_raw_response.create = create
    return LLMClient.__new__(LLMClient), client, calls


def _config(model=MODEL):
    return {
        "model": SimpleNamespace(value=model),
        "temperature": 0.3,
        "max_tokens": 300,
        "fallback_model": None,
    }


@pytest.mark.asyncio
async def test_the_leg_counts_a_served_call_against_the_account(store):
    reply = SimpleNamespace(content=[SimpleNamespace(type="text", text="ok")], usage=_USAGE)
    llm, client, calls = _leg(reply=reply)
    with bound():
        with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
            await llm._anthropic_complete("p", _config())
    assert len(calls) == 1
    assert store.adds == [(ACCOUNT, "2026-12-07", 0.006, 0.0)]


@pytest.mark.asyncio
async def test_the_leg_sends_nothing_when_the_account_is_at_its_limit(store):
    store.counted = 10.0
    llm, client, calls = _leg()
    with bound():
        with patch("services.llm.request_key.anthropic_client_for_request", return_value=client):
            with pytest.raises(sc.AccountSpendCapReached):
                await llm._anthropic_complete("p", _config())
    assert calls == [] and store.adds == []


@pytest.mark.asyncio
async def test_the_leg_keeps_the_estimate_for_a_timeout_and_counts_nothing_for_an_unavailable_model(
    store,
):
    import anthropic
    import httpx

    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    timeout = anthropic.APITimeoutError(request=request)
    not_found = anthropic.NotFoundError(
        "model not found", response=httpx.Response(404, request=request), body=None
    )
    for error, counted in ((timeout, True), (not_found, False)):
        store.adds.clear()
        llm, client, _ = _leg(error=error)
        with bound():
            with patch(
                "services.llm.request_key.anthropic_client_for_request", return_value=client
            ):
                with pytest.raises(type(error)):
                    await llm._anthropic_complete("p", _config())
        assert bool(store.adds) is counted, type(error).__name__
        if counted:
            assert store.adds[0][2] == 0.0 and store.adds[0][3] > 0.0  # estimate, not measured


# --- prices -------------------------------------------------------------------------


def test_every_model_the_app_can_choose_has_a_price_row():
    """Arch's item 6: under the account cap an unpriced model is refused, so a missing
    row would stop a person outright."""
    from services.llm.config import PROVIDER_MODELS, TIER_FALLBACK_MODELS, resolve_model_alias

    ids = {
        resolve_model_alias(model.value)
        for table in (PROVIDER_MODELS, TIER_FALLBACK_MODELS)
        for provider in ("anthropic", "openai")
        for model in table.get(provider, {}).values()
    }
    assert len(ids) >= 4, "the tables no longer have the shape this walk expects"
    for model in sorted(ids):
        sc.price_for(model, 1)
