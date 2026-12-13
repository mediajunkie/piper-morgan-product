"""Issue 2646: the per-account limit on failed sign-ins (HOST's numbers, Arch's shape).

A small in-memory Redis stands in for the store, patched over
``RedisFactory.redis_scope`` so it takes precedence over the suite's permissive fake.
"""

import asyncio
from contextlib import asynccontextmanager

import pytest

from services.api import errors
from services.auth import sign_in_limit


class CountingRedis:
    """Only the commands the limit uses, with real counting and expiry bookkeeping. Each
    command yields to the event loop first, as a real client does, so tries sent together
    interleave."""

    def __init__(self):
        self.values = {}
        self.expiry = {}
        self.fail = False

    def _check(self, key=""):
        """``fail`` takes the store down for the sign-in limit's keys only, so a route test
        can share this stand-in with the usage cap, which reads the same factory."""
        if self.fail and str(key).startswith(sign_in_limit.KEY_PREFIX):
            raise ConnectionError("store is down")

    async def get(self, key):
        await asyncio.sleep(0)
        self._check(key)
        return self.values.get(key)

    async def incr(self, key):
        await asyncio.sleep(0)
        self._check(key)
        self.values[key] = int(self.values.get(key, 0)) + 1
        return self.values[key]

    async def expire(self, key, seconds):
        await asyncio.sleep(0)
        self._check(key)
        self.expiry[key] = seconds
        return True

    async def ttl(self, key):
        await asyncio.sleep(0)
        self._check(key)
        return self.expiry.get(key, -1 if key in self.values else -2)

    async def decr(self, key):
        await asyncio.sleep(0)
        self._check(key)
        self.values[key] = int(self.values.get(key, 0)) - 1
        return self.values[key]

    async def delete(self, *keys):
        for key in keys:
            self._check(key)
            self.values.pop(key, None)
            self.expiry.pop(key, None)
        return len(keys)

    async def close(self):
        pass


@pytest.fixture
def store(monkeypatch):
    fake = CountingRedis()

    @asynccontextmanager
    async def _scope():
        yield fake

    monkeypatch.setattr(sign_in_limit.RedisFactory, "redis_scope", _scope)
    return fake


async def _tries(name, times):
    return [await sign_in_limit.reserve(name) for _ in range(times)]


LIMIT = sign_in_limit.FAILURES_PER_ACCOUNT


@pytest.mark.asyncio
async def test_ten_tries_go_on_and_the_eleventh_is_refused(store):
    assert await _tries("someone", LIMIT) == [0] * LIMIT
    assert await sign_in_limit.reserve("someone") == sign_in_limit.WINDOW_SECONDS


@pytest.mark.asyncio
async def test_tries_sent_together_cannot_outrun_the_count(store):
    """Arch, 2026-12-12: 30 tries in flight at once; at most ten may reach the password."""
    waits = await asyncio.gather(*(sign_in_limit.reserve("someone") for _ in range(30)))
    assert sum(1 for wait in waits if wait == 0) == LIMIT
    assert sum(1 for wait in waits if wait > 0) == 30 - LIMIT


@pytest.mark.asyncio
async def test_the_numbers_are_hosts(store):
    assert sign_in_limit.FAILURES_PER_ACCOUNT == 10
    assert sign_in_limit.WINDOW_SECONDS == 15 * 60
    assert "up to 15 minutes" in errors.SIGN_IN_LIMITED_MESSAGE


@pytest.mark.asyncio
async def test_a_success_clears_the_count(store):
    await _tries("someone", LIMIT + 1)
    await sign_in_limit.clear("someone")
    assert store.values == {}
    assert await sign_in_limit.reserve("someone") == 0


@pytest.mark.asyncio
async def test_the_name_is_normalised_so_case_and_spaces_share_one_count(store):
    await _tries("Someone@Example.com", 5)
    await _tries("  someone@example.COM ", 5)
    assert await sign_in_limit.reserve("someone@example.com") > 0
    assert len(store.values) == 1


@pytest.mark.asyncio
async def test_one_name_does_not_refuse_another(store):
    await _tries("someone", LIMIT + 1)
    assert await sign_in_limit.reserve("someone-else") == 0


@pytest.mark.asyncio
async def test_a_refused_try_does_not_lengthen_the_window(store):
    await _tries("someone", LIMIT)
    (key,) = store.values
    store.expiry[key] = 120  # 120 seconds of the window are left
    assert await sign_in_limit.reserve("someone") == 120
    assert await sign_in_limit.reserve("someone") == 120
    assert store.expiry[key] == 120


@pytest.mark.asyncio
async def test_the_window_is_set_at_the_first_try_and_repaired_if_lost(store):
    await _tries("someone", 1)
    (key,) = store.values
    assert store.expiry[key] == sign_in_limit.WINDOW_SECONDS
    del store.expiry[key]  # an EXPIRE that never landed
    await _tries("someone", 1)
    assert store.expiry[key] == sign_in_limit.WINDOW_SECONDS, "never a permanent lock"


@pytest.mark.asyncio
async def test_the_store_holds_no_name(store):
    await _tries("someone@example.com", 1)
    (key,) = store.values
    assert "someone" not in key and "example" not in key
    assert key.startswith(sign_in_limit.KEY_PREFIX)


@pytest.mark.asyncio
async def test_a_store_outage_raises_for_the_reserve_but_not_the_clear(store):
    store.fail = True
    with pytest.raises(sign_in_limit.SignInLimitUnavailable):
        await sign_in_limit.reserve("someone")
    await sign_in_limit.clear("someone")  # logged, not raised: the sign-in was verified


@pytest.mark.asyncio
async def test_empty_names_are_ignored(store):
    assert await sign_in_limit.reserve("", None, "   ") == 0
    assert store.values == {}
