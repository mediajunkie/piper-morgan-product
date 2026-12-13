"""A limit on failed sign-ins, kept per account (issue 2646).

Shape: Arch (mail, 2026-12-12). Numbers and keys: HOST. Words: CXO.

- **Keyed on the name being tried**, normalised (stripped, lower-cased), whether or not an
  account has that name, so a refusal says nothing about which names are real. When the
  name does resolve to an account, the account's own username is counted too, so trying
  the username and the email in turn is one count, not two.
- **Every try is counted before its password is looked at** (``reserve``), so tries sent
  all at once cannot outrun the count. A successful sign-in clears the counts for the
  names it used, so what remains counted is the failures.
- **A window that ends by itself.** After ``FAILURES_PER_ACCOUNT`` tries inside
  ``WINDOW_SECONDS``, further tries are refused until the window ends. Nothing is a permanent
  lock. Accepted cost (HOST): a stranger can make a known name wait out one window by
  guessing wrongly; the reset path has its own gate.
- **Counters live in Redis**, never in the process, because a host can run more than one
  process and a restart must not clear them.
- **Fails closed.** If Redis cannot be reached the caller refuses the sign-in
  (``SignInLimitUnavailable``): a short refusal is better than unlimited guesses.

The Redis key holds a SHA-256 of the name, not the name, so no account name is stored or
logged here.

Issue 2653 adds two counts per client address (HOST's numbers, 2026-12-12), on the address
issue 2644 made trustworthy (``services/api/client_address.py``):

- **Sign-in tries per address,** across all names: one address trying many accounts never
  reaches any one account's count. ``reserve_address`` before the password is looked at,
  ``release_address`` when the sign-in succeeds, so what stays counted is the tries that
  did not succeed. A success gives back its own try only; it does not clear the address,
  or one working account would reset a guesser's count.
- **Invite and reset codes per address,** over a longer window: ``reserve_code_try`` before
  the code is looked at, ``release_code_try`` when the code was good.

The address is stored as a SHA-256 too, and is never logged here.
"""

import hashlib
import os
from typing import Iterable, List, Optional

import structlog

from services.cache.redis_factory import RedisFactory

logger = structlog.get_logger(__name__)

# HOST's numbers (2026-12-12), "to change on evidence"; env-overridable like the usage cap's.
FAILURES_PER_ACCOUNT = int(os.getenv("SIGN_IN_LIMIT_FAILURES_PER_ACCOUNT", "10"))
WINDOW_SECONDS = int(os.getenv("SIGN_IN_LIMIT_WINDOW_SECONDS", "900"))
KEY_PREFIX = "sign_in_limit:account:"
# Issue 2653 (HOST, 2026-12-12).
FAILURES_PER_ADDRESS = int(os.getenv("SIGN_IN_LIMIT_FAILURES_PER_ADDRESS", "30"))
CODE_FAILURES_PER_ADDRESS = int(os.getenv("SIGN_IN_LIMIT_CODE_FAILURES_PER_ADDRESS", "20"))
CODE_WINDOW_SECONDS = int(os.getenv("SIGN_IN_LIMIT_CODE_WINDOW_SECONDS", "3600"))
ADDRESS_KEY_PREFIX = "sign_in_limit:address:"
CODE_KEY_PREFIX = "sign_in_limit:code:"


class SignInLimitUnavailable(Exception):
    """The counters could not be read or written. The caller refuses the sign-in."""


def _key(name: str) -> str:
    normalised = name.strip().lower()
    return KEY_PREFIX + hashlib.sha256(normalised.encode("utf-8")).hexdigest()


def _keys(names: Iterable[Optional[str]]) -> List[str]:
    """One key per distinct normalised name; empty and missing names are dropped."""
    seen: List[str] = []
    for name in names:
        if name and name.strip():
            key = _key(name)
            if key not in seen:
                seen.append(key)
    return seen


async def reserve(*names: Optional[str]) -> int:
    """Count one sign-in try against each of these names BEFORE the password is looked at.

    Returns 0 when the try may go on, else the seconds until the longest refusal ends.

    Reserve-first (Arch, 2026-12-12): ``INCR`` is atomic per key, so tries sent all at once
    each get their own number and at most ``FAILURES_PER_ACCOUNT`` of them reach the
    password check in a window. Reading the count first and adding to it after the check
    let a burst through, because every try in flight read the same low count.
    """
    longest = 0
    try:
        async with RedisFactory.redis_scope() as redis:
            for key in _keys(names):
                count = await redis.incr(key)
                # The window starts at the first try. A key found with no expiry (a lost
                # EXPIRE) gets one now, so a count can never become a permanent lock.
                ttl = await redis.ttl(key)
                if count == 1 or ttl is None or ttl < 0:
                    await redis.expire(key, WINDOW_SECONDS)
                    ttl = WINDOW_SECONDS
                if count > FAILURES_PER_ACCOUNT:
                    longest = max(longest, ttl if ttl > 0 else WINDOW_SECONDS)
                    if count == FAILURES_PER_ACCOUNT + 1:
                        logger.warning("sign_in_limit_reached", window_seconds=WINDOW_SECONDS)
    except Exception as exc:
        logger.error("sign_in_limit_unavailable", step="reserve", error_type=type(exc).__name__)
        raise SignInLimitUnavailable() from exc
    return longest


def _address_key(prefix: str, address: str) -> str:
    return prefix + hashlib.sha256(address.strip().encode("utf-8")).hexdigest()


async def _reserve_one(key: str, limit: int, window: int, event: str) -> int:
    """Count one try against ``key``. 0 when it may go on, else the seconds left."""
    try:
        async with RedisFactory.redis_scope() as redis:
            count = await redis.incr(key)
            ttl = await redis.ttl(key)
            if count == 1 or ttl is None or ttl < 0:
                await redis.expire(key, window)
                ttl = window
            if count <= limit:
                return 0
            if count == limit + 1:
                logger.warning(event, window_seconds=window)
            return ttl if ttl > 0 else window
    except Exception as exc:
        logger.error("sign_in_limit_unavailable", step=event, error_type=type(exc).__name__)
        raise SignInLimitUnavailable() from exc


async def _release_one(key: str, step: str) -> None:
    """Give back one reserved try: the thing tried was good. Best effort, as ``clear`` is:
    the check has already passed, so a failure here is logged and the count ends with its
    window. A count that reaches zero is removed, so no key is left without an expiry."""
    try:
        async with RedisFactory.redis_scope() as redis:
            if await redis.decr(key) <= 0:
                await redis.delete(key)
    except Exception as exc:
        logger.error("sign_in_limit_unavailable", step=step, error_type=type(exc).__name__)


async def reserve_address(address: str) -> int:
    """Count one sign-in try against this client address, before the password is looked
    at. Returns 0 when the try may go on, else the seconds until the refusal ends."""
    return await _reserve_one(
        _address_key(ADDRESS_KEY_PREFIX, address),
        FAILURES_PER_ADDRESS,
        WINDOW_SECONDS,
        "sign_in_limit_address_reached",
    )


async def release_address(address: str) -> None:
    """The sign-in succeeded: give this address its try back."""
    await _release_one(_address_key(ADDRESS_KEY_PREFIX, address), "release_address")


async def reserve_code_try(address: str) -> int:
    """Count one invite-code or reset-code try against this client address, before the
    code is looked at. Returns 0 when the try may go on, else the seconds left."""
    return await _reserve_one(
        _address_key(CODE_KEY_PREFIX, address),
        CODE_FAILURES_PER_ADDRESS,
        CODE_WINDOW_SECONDS,
        "sign_in_limit_code_reached",
    )


async def release_code_try(address: str) -> None:
    """The code was good: give this address its try back."""
    await _release_one(_address_key(CODE_KEY_PREFIX, address), "release_code_try")


async def clear(*names: Optional[str]) -> None:
    """A successful sign-in clears the counts for the names it used.

    Best effort: the sign-in has already been verified, so a failure here is logged and
    the person is let in; the count then ends with its window.
    """
    try:
        async with RedisFactory.redis_scope() as redis:
            for key in _keys(names):
                await redis.delete(key)
    except Exception as exc:
        logger.error("sign_in_limit_unavailable", step="clear", error_type=type(exc).__name__)
