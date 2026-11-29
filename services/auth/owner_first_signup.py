"""Owner-first sign-up on a self-hosted copy (issue 2474).

xian approved it in principle on 2026-11-27; Arch ruled the mechanism (mails
01M8GBYFT7 and 01M8GCJRT5), HOST set six conditions (01M8GBZRZY) and the words are
CXO's (01M8GCK22N, 01M8GD98G9).

On a copy a person runs on their own computer, the first account can be created
without an invite code, and it is the copy's admin. Four locks, all of which must
hold:

1. The owner asks for it: ``PIPER_OWNER_FIRST_SIGNUP=1``. It is never inferred from
   "not hosted".
2. ``main.py`` refuses to start with the setting on a hosted deployment, or when the
   server is set to listen anywhere but this computer. Only ``main.py``, after both
   checks pass, arms the route (``arm``). A server started another way is never armed,
   so the setting does nothing there.
3. Only the very first account: decided inside the account's own transaction, under a
   lock on ``users``, by a conditional insert of a one-row marker (``claim``). Two
   concurrent first sign-ups cannot both win.
4. No re-arm: the marker is written with the first account and no erase removes it
   (``scripts/erase_user.py`` detaches the account from it and keeps the row). With
   every account deleted and the setting still on, a sign-up without a code is refused.

The admin flag is written from ``claim``'s result and nothing else. No request field,
header or query string reaches it (ADR-080).
"""

import ipaddress
import os
import uuid
from typing import Optional

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from services.infrastructure.deployment import is_hosted_deployment

logger = structlog.get_logger(__name__)

SETTING = "PIPER_OWNER_FIRST_SIGNUP"

# The audit row's action. The row names the account and carries no secret.
AUDIT_ACTION = "owner_first_account_created"

# CXO's words (mail 01M8GD98G9; the sign-up line from 01M8GCK22N). One constant each.
STARTUP_OPEN_LINE = (
    "Owner setup is on: the first account created on this copy becomes its owner and "
    "admin, and needs no invite code. Anyone using this computer can create that account "
    "first, so create yours now, then remove PIPER_OWNER_FIRST_SIGNUP from your .env and "
    "restart."
)
STARTUP_ALREADY_SET_UP_LINE = (
    "PIPER_OWNER_FIRST_SIGNUP is set, but this copy has already been set up, so it does "
    "nothing. Remove it from your .env."
)
REFUSED_HOSTED_LINE = (
    "Piper is not starting: PIPER_OWNER_FIRST_SIGNUP is set, and this looks like a hosted "
    "deployment. Hosted copies need an invite code for every account. Remove the setting "
    "and start again."
)
REFUSED_NOT_LOOPBACK_LINE = (
    "Piper is not starting: PIPER_OWNER_FIRST_SIGNUP is set, but Piper is set to listen "
    "beyond this computer. Owner setup only runs when Piper listens on this computer "
    "alone. Remove the setting, or set Piper to listen on this computer only, and start "
    "again."
)
# Arch's condition A (mail 01M8KZAWHD): a value other than 1 is said, never silent.
# CXO's words (mail 01M8KZYE3X). The typed value is never echoed.
SET_BUT_NOT_ONE_LINE = (
    "PIPER_OWNER_FIRST_SIGNUP is set, but not to 1, so owner setup is off and sign-up "
    "will ask for an invite code. To turn owner setup on, set it to exactly 1 and "
    "restart. Otherwise remove it."
)
SIGNUP_PAGE_LINE = (
    "This is a new copy of Piper, so the first account needs no invite code. It becomes "
    "the owner and admin."
)

# CXO (mail 01M8KZJMQD): the sign-up form was sent with no code on a copy in owner
# setup whose first account already exists. The page that sent it had no invite field,
# so "that code isn't valid" would be false about a field the person never saw.
ALREADY_HAS_AN_ACCOUNT_LINE = (
    "This copy already has an account, so sign-up now needs an invite code. Reload this "
    "page to enter one."
)

# Set only by ``arm``, which only ``main.py`` calls, after its two refusals have passed.
_armed_by_main = False


def requested() -> bool:
    """The owner asked for it: the setting is exactly ``1``. Read per call."""
    return (os.getenv(SETTING) or "").strip() == "1"


def set_but_not_one() -> bool:
    """The setting has a value and it is not ``1``: off, and ``main.py`` says so.
    The value itself is never printed."""
    value = (os.getenv(SETTING) or "").strip()
    return bool(value) and value != "1"


def is_loopback_bind(host: Optional[str]) -> bool:
    """True when ``host`` is an address only this computer can reach.

    ``localhost``, ``::1`` and anything in 127.0.0.0/8. An empty host, ``0.0.0.0``,
    ``::`` and every other name or address are not: a name that is not ``localhost``
    is refused without being resolved, since what it resolves to can change.
    """
    name = (host or "").strip().lower()
    if name.startswith("[") and name.endswith("]"):
        name = name[1:-1]
    if name == "localhost":
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def startup_refusal(bind_host: Optional[str]) -> Optional[str]:
    """The line to print before exiting, or None when Piper may start.

    With the setting off this is always None: nothing about startup changes.
    """
    if not requested():
        return None
    if is_hosted_deployment():
        return REFUSED_HOSTED_LINE
    if not is_loopback_bind(bind_host):
        return REFUSED_NOT_LOOPBACK_LINE
    return None


def arm(bind_host: Optional[str]) -> bool:
    """Arm the owner route for this process. ``main.py`` calls it once, after
    ``startup_refusal`` returned None for the address it is about to bind."""
    global _armed_by_main
    _armed_by_main = requested() and startup_refusal(bind_host) is None
    return _armed_by_main


def armed() -> bool:
    """Whether this process may take the owner route at all. No database read.

    The setting and the hosted signals are read again on every call, so a process
    armed at start goes inert if either changes under it.
    """
    return _armed_by_main and requested() and not is_hosted_deployment()


async def _already_set_up(session: AsyncSession) -> bool:
    row = await session.execute(text("SELECT 1 FROM owner_setup_marker LIMIT 1"))
    return row.first() is not None


async def is_open(session: AsyncSession) -> bool:
    """The one per-request predicate, shared by the sign-up page and the route:
    armed, never used on this copy, and no account yet. A read, so it decides what
    the page shows; ``claim`` decides who is first."""
    if not armed():
        return False
    if await _already_set_up(session):
        return False
    row = await session.execute(text("SELECT 1 FROM users LIMIT 1"))
    return row.first() is None


async def claim(session: AsyncSession, user_id: uuid.UUID) -> bool:
    """Decide, inside the caller's transaction, whether ``user_id`` is this copy's
    first account. True means the marker row is written in this transaction and the
    caller creates the account as admin without a code; the two commit or roll back
    together. False means the caller takes the invite-code path as on any other day.

    Call it BEFORE the account is added to the session: a pending row would be
    flushed ahead of the check and the table would never read empty.

    Serialised (never a count followed by an insert): the lock on ``users`` conflicts
    with itself and with every insert, so a second caller waits for the first to
    commit and then finds an account and the marker; the insert is conditional on
    both in one statement.
    """
    if not armed():
        return False
    if await _already_set_up(session):
        return False
    await session.execute(text("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE"))
    won = await session.execute(
        text(
            "INSERT INTO owner_setup_marker (id, first_user_id, created_at) "
            "SELECT 1, :uid, now() WHERE NOT EXISTS (SELECT 1 FROM users) "
            "ON CONFLICT (id) DO NOTHING RETURNING id"
        ),
        {"uid": user_id},
    )
    return won.first() is not None


async def startup_line(session: AsyncSession) -> Optional[str]:
    """The line ``main.py`` prints once the database is up, or None with the setting
    off. The open line is never printed once the marker exists."""
    if not armed():
        return None
    if await is_open(session):
        return STARTUP_OPEN_LINE
    return STARTUP_ALREADY_SET_UP_LINE
