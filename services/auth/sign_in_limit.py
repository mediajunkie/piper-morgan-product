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
logged here. A per-address key is a separate, later change (HOST: only after issue 2644
is served on beta).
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
