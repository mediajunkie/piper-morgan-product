"""Issue 2653: the two per-address counts on the sign-in limit module (HOST's numbers).

The same in-memory store as the 2646 file, patched over ``RedisFactory.redis_scope``.
"""

import asyncio
from contextlib import asynccontextmanager

import pytest

from services.auth import sign_in_limit
from tests.unit.services.auth.test_sign_in_limit_2646 import CountingRedis

ADDRESS = "198.51.100.7"
OTHER = "198.51.100.8"


class DownStore(CountingRedis):
    """Down for every key of the limit, not only the per-account ones."""

    def _check(self, key=""):
        if self.fail and str(key).startswith("sign_in_limit:"):
            raise ConnectionError("store is down")


@pytest.fixture
def store(monkeypatch):
    fake = DownStore()

    @asynccontextmanager
    async def _scope():
        yield fake

    monkeypatch.setattr(sign_in_limit.RedisFactory, "redis_scope", _scope)
    return fake


CASES = [
    pytest.param(
        sign_in_limit.reserve_address,
        sign_in_limit.release_address,
        sign_in_limit.FAILURES_PER_ADDRESS,
        sign_in_limit.WINDOW_SECONDS,
        sign_in_limit.ADDRESS_KEY_PREFIX,
        id="sign-in per address",
    ),
    pytest.param(
        sign_in_limit.reserve_code_try,
        sign_in_limit.release_code_try,
        sign_in_limit.CODE_FAILURES_PER_ADDRESS,
        sign_in_limit.CODE_WINDOW_SECONDS,
        sign_in_limit.CODE_KEY_PREFIX,
        id="codes per address",
    ),
]


def test_the_numbers_are_hosts():
    assert sign_in_limit.FAILURES_PER_ADDRESS == 30
    assert sign_in_limit.WINDOW_SECONDS == 900
    assert sign_in_limit.CODE_FAILURES_PER_ADDRESS == 20
    assert sign_in_limit.CODE_WINDOW_SECONDS == 3600


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_the_limit_goes_on_and_the_next_is_refused(
    store, reserve, release, limit, window, prefix
):
    assert [await reserve(ADDRESS) for _ in range(limit)] == [0] * limit
    wait = await reserve(ADDRESS)
    assert 0 < wait <= window


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_tries_sent_together_cannot_outrun_the_count(
    store, reserve, release, limit, window, prefix
):
    results = await asyncio.gather(*(reserve(ADDRESS) for _ in range(limit * 3)))
    assert sum(1 for wait in results if wait == 0) == limit


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_a_good_try_gives_back_its_own_try_and_no_more(
    store, reserve, release, limit, window, prefix
):
    for _ in range(limit - 1):
        assert await reserve(ADDRESS) == 0
    assert await reserve(ADDRESS) == 0  # the good one
    await release(ADDRESS)
    assert await reserve(ADDRESS) == 0  # its place is free again
    assert await reserve(ADDRESS) > 0  # and the others are still counted


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_one_address_does_not_refuse_another(store, reserve, release, limit, window, prefix):
    for _ in range(limit + 1):
        await reserve(ADDRESS)
    assert await reserve(OTHER) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_the_window_is_set_at_the_first_try_and_not_lengthened(
    store, reserve, release, limit, window, prefix
):
    await reserve(ADDRESS)
    (key,) = store.values
    assert key.startswith(prefix) and store.expiry[key] == window
    store.expiry[key] = 5  # most of the window has passed
    for _ in range(limit + 2):
        await reserve(ADDRESS)
    assert store.expiry[key] == 5


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_a_count_with_no_expiry_gets_one(store, reserve, release, limit, window, prefix):
    await reserve(ADDRESS)
    (key,) = store.values
    del store.expiry[key]
    await reserve(ADDRESS)
    assert store.expiry[key] == window


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_giving_back_the_only_try_leaves_no_key(
    store, reserve, release, limit, window, prefix
):
    await reserve(ADDRESS)
    await release(ADDRESS)
    assert store.values == {} and store.expiry == {}


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_giving_back_after_the_window_ended_leaves_no_key(
    store, reserve, release, limit, window, prefix
):
    """The window ended between the reserve and the release: no key, and none is made
    (a key at minus one with no expiry would be a count that never ends)."""
    await release(ADDRESS)
    assert store.values == {} and store.expiry == {}


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_the_store_holds_no_address(store, reserve, release, limit, window, prefix):
    await reserve(ADDRESS)
    assert all(ADDRESS not in key for key in store.values)


@pytest.mark.asyncio
@pytest.mark.parametrize("reserve,release,limit,window,prefix", CASES)
async def test_a_store_outage_raises_for_the_reserve_but_not_the_release(
    store, reserve, release, limit, window, prefix
):
    store.fail = True
    with pytest.raises(sign_in_limit.SignInLimitUnavailable):
        await reserve(ADDRESS)
    await release(ADDRESS)  # logged, not raised


@pytest.mark.asyncio
async def test_the_three_counts_are_separate(store):
    for _ in range(sign_in_limit.FAILURES_PER_ADDRESS + 1):
        await sign_in_limit.reserve_address(ADDRESS)
    assert await sign_in_limit.reserve_code_try(ADDRESS) == 0
    assert await sign_in_limit.reserve(ADDRESS) == 0  # a name that looks like the address
    assert len(store.values) == 3
