"""Issue 2135, ADR-086: trust is a set of visible grants.

A grant is one thing a person has said Piper may do. This module is the only reader
and the only writer of them. Every gate that used to ask "what trust stage is this
account at?" asks ``has_grant(user_id, capability)`` instead.

THE RULES THIS MODULE HOLDS (ADR-086, with HOST's custody conditions):

- **Capabilities are a closed registry** (``CAPABILITIES``). A name outside it is
  never granted and never read as granted. A new one needs an Arch ruling.
- **A failed read is "not granted".** ``has_grant`` never raises and never guesses
  yes: no account id, an unknown capability, a storage error and a missing row are
  all False.
- **Nothing is granted without the person's own yes.** ``grant`` takes how the yes
  was given (``offer``: they accepted a proposal they were shown; ``page``: they
  turned it on under "What Piper may do"). The caller is the page's route or the
  armed offer's own principal; this module is not reachable from a model's output,
  an MCP tool or another account, and nothing here reads message text.
- **A grant only narrows.** It never enables an operation the server doesn't already
  allow, and it never weakens a destructive confirm. This module returns a boolean
  and decides nothing else.
- **Evidence is counts and ids, never content** (``checked_evidence``): a whole
  number, or an id in a UUID or ULID shape. A word a person wrote, a name or a file
  name cannot be stored (HOST, mail 01M94NA0FC). The change that first writes
  evidence also closes the NAMES per capability; nothing writes evidence yet.
- **Every change leaves one ``audit_logs`` row, in the same transaction** (Arch's
  addition, HOST's yes with conditions, 2026-12-05): the account, the capability,
  the change (granted, revoked, declined) and how. Never the evidence. So there is
  no change without its record and no record without its change, and a person who
  asks "when did I turn this off?" can be answered. ``audit_logs`` is in the erase
  plan, and its account key cascades on delete.
- **A declined proposal cools for 14 days** (``DECLINE_COOLING_DAYS``, CXO's length),
  stored on the row and checked by ``may_propose``.

``act_without_asking`` IS NOT STORED HERE. It is the working mode a person declares
in chat ("just do things directly"), kept in ``users.preferences`` since issue 1510.
ADR-086 decision 8: no grant is made by migration, so nobody's existing value is
copied into this table. ``has_grant`` reads the working mode itself, so there is one
source of truth and the two can never disagree. In the first build it can be turned
off (``revoke`` sets the mode back to collaborate) and cannot be turned on from the
page (``grant`` refuses it).

LAYER: storage and one boolean. No route, no page, no proposal flow and no gate
reads this yet; each of those is its own change.
"""

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

logger = logging.getLogger(__name__)

ACT_WITHOUT_ASKING = "act_without_asking"
UNPROMPTED_UPDATES = "unprompted_updates"
HINTS = "hints"

# The closed registry (ADR-086 decision 2, as amended 2026-12-05). A capability exists
# only if a live gate in code reads it.
CAPABILITIES = (ACT_WITHOUT_ASKING, UNPROMPTED_UPDATES, HINTS)

# Kept as the declared working mode, not as a row (see the module docstring).
_FROM_WORKING_MODE = frozenset({ACT_WITHOUT_ASKING})
# First build (PPM, 2026-12-05): shown, can be turned off, cannot be turned on here.
NOT_GRANTABLE = frozenset({ACT_WITHOUT_ASKING})

GRANTED = "granted"
REVOKED = "revoked"
NONE = "none"

HOW_OFFER = "offer"
HOW_PAGE = "page"
_HOWS = frozenset({HOW_OFFER, HOW_PAGE})

DECLINE_COOLING_DAYS = 14

_EVIDENCE_MAX_KEYS = 12
_EVIDENCE_KEY = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
# An id only: a UUID, or a ULID (26 characters of Crockford base 32, as mail ids are).
_EVIDENCE_ID = re.compile(
    r"^(?:[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
    r"|[0-9A-HJKMNP-TV-Z]{26})$"
)

CHANGE_GRANTED = "granted"
CHANGE_REVOKED = "revoked"
CHANGE_DECLINED = "declined"
AUDIT_EVENT_TYPE = "grant"


class GrantRefused(ValueError):
    """The write was refused before anything was stored. The message says why."""


@dataclass(frozen=True)
class Grant:
    """One capability as the person would see it."""

    capability: str
    granted: bool
    granted_at: Optional[datetime] = None
    granted_how: Optional[str] = None
    revoked_at: Optional[datetime] = None
    declined_at: Optional[datetime] = None
    evidence: Optional[Dict[str, Any]] = None


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _user_uuid(user_id: Any) -> Optional[UUID]:
    if isinstance(user_id, UUID):
        return user_id
    try:
        return UUID(str(user_id))
    except (ValueError, TypeError, AttributeError):
        return None


def checked_evidence(evidence: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """The evidence as it may be stored, or ``GrantRefused``.

    Counts and ids only (HOST's custody condition): each value is a whole number,
    or an id in a UUID or ULID shape. A sentence, a name, a file name and a date
    cannot pass, so nothing a person wrote can be kept here.
    """
    if evidence is None:
        return None
    if not isinstance(evidence, dict) or len(evidence) > _EVIDENCE_MAX_KEYS:
        raise GrantRefused("evidence must be a small set of named counts")
    for key, value in evidence.items():
        if not isinstance(key, str) or not _EVIDENCE_KEY.match(key):
            raise GrantRefused(f"evidence name {key!r} is not a short code name")
        if isinstance(value, bool):
            raise GrantRefused(f"evidence {key!r} must be a count or an id")
        if isinstance(value, int):
            if value < 0:
                raise GrantRefused(f"evidence {key!r} is a negative count")
            continue
        if isinstance(value, str) and _EVIDENCE_ID.match(value):
            continue
        raise GrantRefused(f"evidence {key!r} must be a count or an id")
    return dict(evidence)


async def _working_mode_is_execute(user_id: str) -> bool:
    # get_working_mode fails toward collaborate (ask first) on any storage error.
    from services.intent_service.collaboration_gate import WorkingMode, get_working_mode

    return await get_working_mode(user_id) is WorkingMode.EXECUTE


async def _row(session: Any, user: UUID, capability: str) -> Any:
    from sqlalchemy import select

    from services.database.models import UserGrantDB

    result = await session.execute(
        select(UserGrantDB).where(UserGrantDB.user_id == user, UserGrantDB.capability == capability)
    )
    return result.scalar_one_or_none()


def _new_row(user: UUID, capability: str, state: str) -> Any:
    from services.database.models import UserGrantDB

    values: Dict[str, Any] = {"user_id": user, "capability": capability, "state": state}
    return UserGrantDB(**values)


def _audit_row(user: UUID, capability: str, change: str, how: str) -> Any:
    """The record of one change, added to the SAME session as the change so both
    commit or neither does. It holds the account, the capability, the change and
    how. It never holds evidence (HOST's condition a)."""
    from services.database.models import AuditLog

    values: Dict[str, Any] = {
        "user_id": user,
        "event_type": AUDIT_EVENT_TYPE,
        "action": f"grant_{change}",
        "resource_type": "capability",
        "resource_id": capability,
        "status": "success",
        "severity": "info",
        "message": f"{capability} {change}",
        "details": {"how": how},
    }
    return AuditLog(**values)


async def has_grant(user_id: Any, capability: str) -> bool:
    """Has this person said Piper may do this? False on anything but a clear yes.

    Never raises. No account, a capability outside the registry, a storage error and
    a missing row are all False (ADR-086 decision 3: a failed read means not granted).
    """
    if capability not in CAPABILITIES:
        logger.warning("grant_read_unknown_capability capability=%r", capability)
        return False
    user = _user_uuid(user_id)
    if user is None:
        return False
    try:
        if capability in _FROM_WORKING_MODE:
            return await _working_mode_is_execute(str(user))
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope() as session:
            row = await _row(session, user, capability)
            return row is not None and row.state == GRANTED
    except Exception as e:  # silent-ok: ADR-086 decision 3, a failed read is "not granted"; the gate then does the less proactive thing
        logger.warning("grant_read_failed capability=%s error=%s", capability, type(e).__name__)
        return False


async def list_grants(user_id: Any) -> List[Grant]:
    """Every capability in the registry with this person's state, in registry order.

    For the page. Unlike ``has_grant`` this RAISES on a storage error: a page that
    showed everything as off because a read failed would be telling the person
    something false about what Piper may do.
    """
    user = _user_uuid(user_id)
    if user is None:
        raise GrantRefused("no account")
    from sqlalchemy import select

    from services.database.models import UserGrantDB
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(select(UserGrantDB).where(UserGrantDB.user_id == user))
        rows: Dict[str, Any] = {str(r.capability): r for r in result.scalars().all()}
    grants: List[Grant] = []
    for capability in CAPABILITIES:
        if capability in _FROM_WORKING_MODE:
            from services.intent_service.collaboration_gate import read_declared_working_mode

            # read_declared_working_mode raises on a storage error, which is what the
            # page needs; has_grant's fail-closed read is for gates.
            declared = await read_declared_working_mode(str(user))
            grants.append(Grant(capability=capability, granted=declared == "execute"))
            continue
        row = rows.get(capability)
        if row is None:
            grants.append(Grant(capability=capability, granted=False))
            continue
        grants.append(
            Grant(
                capability=capability,
                granted=row.state == GRANTED,
                granted_at=row.granted_at,
                granted_how=row.granted_how,
                revoked_at=row.revoked_at,
                declined_at=row.declined_at,
                evidence=row.evidence,
            )
        )
    return grants


async def grant(
    user_id: Any,
    capability: str,
    how: str,
    evidence: Optional[Dict[str, Any]] = None,
    *,
    now: Optional[datetime] = None,
) -> Grant:
    """Record this person's own yes. Raises ``GrantRefused`` before storing anything
    when the capability is outside the registry or not grantable, ``how`` is not one
    of the two ways a person can say yes, there is no account, or the evidence holds
    anything but counts and references. A storage error propagates: the caller must
    never tell the person something was turned on that wasn't.

    The CALLER is responsible for who is asking: ``user_id`` must be the signed-in
    person on their own page, or the principal of an armed offer they were shown.
    """
    if capability not in CAPABILITIES:
        raise GrantRefused(f"{capability!r} is not something Piper can be granted")
    if capability in NOT_GRANTABLE:
        raise GrantRefused(f"{capability!r} can't be turned on from here")
    if how not in _HOWS:
        raise GrantRefused(f"{how!r} is not a way a person says yes")
    user = _user_uuid(user_id)
    if user is None:
        raise GrantRefused("no account")
    kept = checked_evidence(evidence)
    when = now or _now()
    from services.database.models import UserGrantDB
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        row = await _row(session, user, capability)
        if row is None:
            row = _new_row(user, capability, GRANTED)
            session.add(row)
        row.state = GRANTED
        row.granted_at = when
        row.granted_how = how
        row.revoked_at = None
        row.evidence = kept
        session.add(_audit_row(user, capability, CHANGE_GRANTED, how))
        await session.commit()
    return Grant(
        capability=capability, granted=True, granted_at=when, granted_how=how, evidence=kept
    )


async def revoke(
    user_id: Any, capability: str, *, how: str = HOW_PAGE, now: Optional[datetime] = None
) -> bool:
    """Take it back. True when, after this call, the capability is not granted.

    Revoking something that was never granted is True and writes nothing. A storage
    error propagates, so the caller never says "turned off" for a revoke that failed.
    The next ``has_grant`` reads the new state (it holds no cache), so a revoke is true
    for every surface from its next read.
    """
    if capability not in CAPABILITIES:
        raise GrantRefused(f"{capability!r} is not something Piper can be granted")
    user = _user_uuid(user_id)
    if user is None:
        raise GrantRefused("no account")
    if how not in _HOWS:
        raise GrantRefused(f"{how!r} is not a way a person changes this")
    if capability in _FROM_WORKING_MODE:
        return await _turn_off_working_mode(user, capability, how)
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        row = await _row(session, user, capability)
        if row is None or row.state != GRANTED:
            return True
        row.state = REVOKED
        row.revoked_at = now or _now()
        session.add(_audit_row(user, capability, CHANGE_REVOKED, how))
        await session.commit()
    return True


async def _turn_off_working_mode(user: UUID, capability: str, how: str) -> bool:
    """Set the declared working mode back to collaborate, with its audit row, in one
    transaction. True when the mode is not execute afterwards. The mode lives in
    ``users.preferences`` (issue 1510); this writes the same key
    ``collaboration_gate.set_working_mode`` writes, here so the record commits with it."""
    from sqlalchemy import select

    from services.database.models import User
    from services.database.session_factory import AsyncSessionFactory
    from services.intent_service.collaboration_gate import WORKING_MODE_PREF_KEY, WorkingMode

    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(select(User).where(User.id == user))
        account = result.scalar_one_or_none()
        if account is None:
            return True  # no such account, so nothing is on
        prefs = dict(account.preferences or {})
        if prefs.get(WORKING_MODE_PREF_KEY) != WorkingMode.EXECUTE.value:
            return True
        # A new dict on purpose: reassignment is what marks the JSONB column changed.
        prefs[WORKING_MODE_PREF_KEY] = WorkingMode.COLLABORATE.value
        setattr(account, "preferences", prefs)
        session.add(_audit_row(user, capability, CHANGE_REVOKED, how))
        await session.commit()
    return True


async def record_decline(user_id: Any, capability: str, *, now: Optional[datetime] = None) -> None:
    """The person said no to a proposal for this capability. Starts the cooling
    period. It never changes whether the capability is granted."""
    if capability not in CAPABILITIES:
        raise GrantRefused(f"{capability!r} is not something Piper can be granted")
    user = _user_uuid(user_id)
    if user is None:
        raise GrantRefused("no account")
    from services.database.models import UserGrantDB
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        row = await _row(session, user, capability)
        if row is None:
            row = _new_row(user, capability, NONE)
            session.add(row)
        row.declined_at = now or _now()
        session.add(_audit_row(user, capability, CHANGE_DECLINED, HOW_OFFER))
        await session.commit()


async def may_propose(user_id: Any, capability: str, *, now: Optional[datetime] = None) -> bool:
    """May Piper propose this capability to this person now? False on anything but a
    clear yes: an unknown or ungrantable capability, no account, already granted,
    declined within the last 14 days, or a storage error (never raises)."""
    if capability not in CAPABILITIES or capability in NOT_GRANTABLE:
        return False
    user = _user_uuid(user_id)
    if user is None:
        return False
    try:
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope() as session:
            row = await _row(session, user, capability)
    except Exception as e:  # silent-ok: an unknown record means no proposal; proposing after a decline we could not read would break the cooling promise
        logger.warning(
            "grant_propose_read_failed capability=%s error=%s", capability, type(e).__name__
        )
        return False
    if row is None:
        return True
    if row.state == GRANTED:
        return False
    if row.declined_at is not None:
        declined = row.declined_at
        if declined.tzinfo is None:
            declined = declined.replace(tzinfo=timezone.utc)
        if (now or _now()) < declined + timedelta(days=DECLINE_COOLING_DAYS):
            return False
    return True
