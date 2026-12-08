"""Issue 2573: the people list (table ``people``), the only reader and writer.

Concept: one row per person xian invited or may invite. These are outside people's
details (addresses, names, notes), so only the admin-gated routes in
``web/api/routes/admin_people.py`` (the four write routes) and the People page route reach this module; no chat
handler, model output, MCP tool, connector or agent does. No route serves ``counts()``: it is a section of the admin page, rendered on the server.

NOTHING here puts an address, a name or a note into a log line, an exception message or
an audit row. Every ``ValueError`` below carries a FIXED message with none of the input.
Log lines (there are none here) would carry counts, a row's ``id`` and an exception's
class name only. Every function raises on a storage failure; the caller decides what a
failure means.

What a row shows is derived at read. xian sets ``status`` (waitlisted or invited) by hand.
``account_made`` (``user_id`` is set) and ``has_used_piper`` (the linked account sent a
message on at least one UTC day) are never stored: ``shown_status`` is the one rule.
``link_accounts`` sets ``user_id`` where a match exists. The whole invite code is never
stored: its first and last four characters, and its sha256 to match ``invite_tokens``.
"""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError

from services.admin.usage_overview import days_used_by_account
from services.database.models import PersonDB
from services.database.session_factory import AsyncSessionFactory

SOURCES = ("waitlist", "inner_circle", "alpha", "other")
STATUSES = ("waitlisted", "invited")
# The four statuses a row can show, in the order the page lists them.
SHOWN_STATUSES = ("waitlisted", "invited", "account_made", "has_used_piper")

MAX_ADDRESS = 320
MAX_NAME = 200
MAX_NOTE = 500
MIN_CODE = 9
MAX_CODE = 64
UPDATABLE = frozenset({"address", "name", "source", "status", "invited_on", "invite_code", "note"})

# Fixed messages: none of them contains any of the input.
BAD_ADDRESS = "the address isn't one I can use"
BAD_NAME = "the name isn't one I can use"
BAD_NOTE = "the note isn't one I can use"
BAD_SOURCE = "the source isn't one I can use"
BAD_STATUS = "the status isn't one I can use"
BAD_DATE = "the date isn't one I can use"
BAD_CODE = "the invite code isn't one I can use"
BAD_FIELD = "that isn't something I can change"
BAD_ID = "that isn't a person I can find"
ALREADY_PRESENT = "that address is already on the list"
NOT_FOUND = "that person isn't on the list"


class AlreadyPresent(ValueError):
    """The address is already on the list. The message is fixed."""


class PersonNotFound(LookupError):
    """No such row. The message is fixed."""


# ── validators: each raises ValueError with a fixed message ──


def checked_address(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError(BAD_ADDRESS)
    addr = value.strip().lower()
    local, sep, domain = addr.partition("@")
    if (
        not addr
        or len(addr) > MAX_ADDRESS
        or not sep
        or "@" in domain
        or not local
        or "." not in domain
        or re.search(r"\s", addr)
        or domain.startswith(".")
        or domain.endswith(".")
    ):
        raise ValueError(BAD_ADDRESS)
    return addr


def checked_name(value: Any) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(BAD_NAME)
    name = value.strip()
    if len(name) > MAX_NAME:
        raise ValueError(BAD_NAME)
    return name or None


def checked_note(value: Any) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(BAD_NOTE)
    note = value.strip()
    if len(note) > MAX_NOTE:
        raise ValueError(BAD_NOTE)
    return note or None


def checked_source(value: Any) -> str:
    if not isinstance(value, str) or value not in SOURCES:
        raise ValueError(BAD_SOURCE)
    return value


def checked_status(value: Any) -> str:
    if not isinstance(value, str) or value not in STATUSES:
        raise ValueError(BAD_STATUS)
    return value


def checked_invited_on(value: Any) -> Optional[date]:
    """A date, an ISO ``YYYY-MM-DD`` string, or empty."""
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise ValueError(BAD_DATE)
    if not value.strip():
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise ValueError(BAD_DATE) from None


def code_hash(code: str) -> str:
    """sha256 hex of a code as ``invite_tokens`` stores it (stripped, upper-case)."""
    return hashlib.sha256(code.strip().upper().encode("utf-8")).hexdigest()


def checked_invite_code(value: Any) -> Optional[Tuple[str, str]]:
    """``(masked, sha256)`` for a code, or None when empty. The code itself is not
    returned or kept: the first four characters, an ellipsis, the last four."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(BAD_CODE)
    code = value.strip().upper()
    if not code:
        return None
    if len(code) < MIN_CODE or len(code) > MAX_CODE or re.search(r"\s", code):
        raise ValueError(BAD_CODE)
    return f"{code[:4]}…{code[-4:]}", code_hash(code)


def checked_person_id(value: Any) -> uuid.UUID:
    try:
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        raise PersonNotFound(BAD_ID) from None


# ── what a row shows ──


def shown_status(status: str, account_made: bool, days_used: int) -> str:
    """The ONE rule: ``has_used_piper`` if the linked account sent a message on a day,
    else ``account_made`` if an account is linked, else the status xian set."""
    if days_used >= 1:
        return "has_used_piper"
    if account_made:
        return "account_made"
    return status


@dataclass
class PersonRow:
    id: str
    address: str
    name: Optional[str]
    source: str
    status: str
    invited_on: Optional[date]
    invite_code_masked: Optional[str]
    note: Optional[str]
    account_made: bool
    days_used: Optional[int]  # None when no account is linked
    shown_status: str


@dataclass
class PasteCounts:
    added: int
    already_present: int
    not_understood: int


# ── writes ──


async def add_person(
    address: Any,
    name: Any,
    source: Any,
    status: Any,
    invited_on: Any,
    invite_code: Any,
    note: Any,
) -> str:
    """Add one person; returns the new row's id. Validates every field first."""
    addr = checked_address(address)
    # ``Dict[str, Any]``: the model declares columns, and the type checker reads a
    # constructor argument against the column type, not the value's.
    values: Dict[str, Any] = dict(
        id=uuid.uuid4(),
        address=addr,
        name=checked_name(name),
        source=checked_source(source),
        status=checked_status(status),
        invited_on=checked_invited_on(invited_on),
        note=checked_note(note),
    )
    code = checked_invite_code(invite_code)
    values["invite_code_masked"] = code[0] if code else None
    values["invite_code_sha256"] = code[1] if code else None
    row = PersonDB(**values)
    try:
        async with AsyncSessionFactory.session_scope() as session:
            # global-ok: the list belongs to no account; only admin-gated routes reach it
            exists = await session.execute(select(PersonDB.id).where(PersonDB.address == addr))
            if exists.first() is not None:
                raise AlreadyPresent(ALREADY_PRESENT)
            session.add(row)
    except IntegrityError:
        # ``from None``: the database's message carries the address.
        raise AlreadyPresent(ALREADY_PRESENT) from None
    return str(row.id)


async def update_person(person_id: Any, **fields: Any) -> str:
    """Change fields of one person; returns the id. Only ``UPDATABLE`` fields; an
    invite code, when given, is stored masked and hashed; an empty one clears both."""
    pid = checked_person_id(person_id)
    if not fields or not set(fields) <= UPDATABLE:
        raise ValueError(BAD_FIELD)
    changes: Dict[str, Any] = {}
    if "address" in fields:
        changes["address"] = checked_address(fields["address"])
    if "name" in fields:
        changes["name"] = checked_name(fields["name"])
    if "source" in fields:
        changes["source"] = checked_source(fields["source"])
    if "status" in fields:
        changes["status"] = checked_status(fields["status"])
    if "invited_on" in fields:
        changes["invited_on"] = checked_invited_on(fields["invited_on"])
    if "note" in fields:
        changes["note"] = checked_note(fields["note"])
    if "invite_code" in fields:
        code = checked_invite_code(fields["invite_code"])
        changes["invite_code_masked"] = code[0] if code else None
        changes["invite_code_sha256"] = code[1] if code else None
    try:
        async with AsyncSessionFactory.session_scope() as session:
            row = await session.get(PersonDB, pid)
            if row is None:
                raise PersonNotFound(NOT_FOUND)
            for key, value in changes.items():
                setattr(row, key, value)
            await session.flush()
    except IntegrityError:
        raise AlreadyPresent(ALREADY_PRESENT) from None
    return str(pid)


async def delete_person(person_id: Any) -> None:
    """A real delete: no soft delete, no copy kept."""
    pid = checked_person_id(person_id)
    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(delete(PersonDB).where(PersonDB.id == pid))
        if result.rowcount == 0:
            raise PersonNotFound(NOT_FOUND)


_NAMED = re.compile(r"^(.*)<([^<>]*)>\s*$")


def _parse_line(line: str) -> Optional[Tuple[str, Optional[str]]]:
    """``(address, name)`` for a bare address or ``Name <address>``; None if neither."""
    found = _NAMED.match(line)
    try:
        if found:
            name = found.group(1).strip().strip("\"'").strip()
            return checked_address(found.group(2)), checked_name(name)
        return checked_address(line), None
    except ValueError:
        return None


async def add_many(lines: Any, source: Any, status: Any) -> PasteCounts:
    """Add a pasted list, one person per non-empty line. Returns counts only: the lines
    are never returned or logged. A repeated address counts as already present."""
    if not isinstance(lines, str):
        raise ValueError(BAD_ADDRESS)
    src, stat = checked_source(source), checked_status(status)
    parsed: List[Tuple[str, Optional[str]]] = []
    not_understood = 0
    for raw in lines.splitlines():
        line = raw.strip()
        if not line:
            continue
        got = _parse_line(line)
        if got is None:
            not_understood += 1
        else:
            parsed.append(got)
    added = already = 0
    async with AsyncSessionFactory.session_scope() as session:
        present = set()
        if parsed:
            found = await session.execute(
                # global-ok: the list belongs to no account; only admin-gated routes reach it
                select(PersonDB.address).where(PersonDB.address.in_([a for a, _ in parsed]))
            )
            present = {r[0] for r in found.all()}
        for addr, name in parsed:
            if addr in present:
                already += 1
                continue
            present.add(addr)
            new: Dict[str, Any] = dict(
                id=uuid.uuid4(), address=addr, name=name, source=src, status=stat
            )
            session.add(PersonDB(**new))
            added += 1
    return PasteCounts(added=added, already_present=already, not_understood=not_understood)


# ── linking and reading ──


async def link_accounts() -> int:
    """Set ``user_id`` where it is NULL and an account matches: (a) the row's invite code
    hash equals the sha256 of a used ``invite_tokens.token``; (b) a VERIFIED account's
    email (lower-cased) equals the row's address. Idempotent: only rows with no link are
    touched, so a second run changes nothing. Hashes are computed here, in Python. Returns
    the number linked."""
    linked = 0
    async with AsyncSessionFactory.session_scope() as session:
        tokens = await session.execute(
            text(
                "SELECT token, used_by_user_id FROM invite_tokens WHERE used_by_user_id IS NOT NULL"
            )
        )
        by_hash = {code_hash(t): u for t, u in tokens.all()}
        if by_hash:
            rows = await session.execute(
                select(PersonDB.id, PersonDB.invite_code_sha256).where(
                    PersonDB.user_id.is_(None), PersonDB.invite_code_sha256.is_not(None)
                )
            )
            for pid, digest in rows.all():
                user_id = by_hash.get(digest)
                if user_id is not None:
                    await session.execute(
                        text("UPDATE people SET user_id = :u WHERE id = :p AND user_id IS NULL"),
                        {"u": user_id, "p": pid},
                    )
                    linked += 1
        result = await session.execute(
            text(
                "UPDATE people SET user_id = u.id FROM users u "
                "WHERE people.user_id IS NULL AND u.is_verified IS TRUE "
                "AND lower(u.email) = people.address"
            )
        )
        linked += getattr(result, "rowcount", 0) or 0
    return linked


async def list_people() -> List[PersonRow]:
    """Every row, oldest first, with the derived fields."""
    async with AsyncSessionFactory.session_scope() as session:
        # global-ok: the list belongs to no account; only admin-gated routes reach it
        found = await session.execute(select(PersonDB).order_by(PersonDB.created_at, PersonDB.id))
        # Typed loosely on purpose: these are loaded rows, and the model's attributes are
        # declared as columns, which the type checker reads as columns, not values.
        people: List[Any] = list(found.scalars().all())
        # The one definition of "days used" lives in usage_overview (the Usage page's).
        days = await days_used_by_account([p.user_id for p in people if p.user_id is not None])
        rows = []
        for p in people:
            made = p.user_id is not None
            used = days.get(str(p.user_id), 0) if made else 0
            rows.append(
                PersonRow(
                    id=str(p.id),
                    address=p.address,
                    name=p.name,
                    source=p.source,
                    status=p.status,
                    invited_on=p.invited_on,
                    invite_code_masked=p.invite_code_masked,
                    note=p.note,
                    account_made=made,
                    days_used=used if made else None,
                    shown_status=shown_status(p.status, made, used),
                )
            )
    return rows


def counts_of(rows: List[PersonRow]) -> Dict[str, Any]:
    """Counts only: the total, by shown status and by source. No address, name or note."""
    by_status = {k: 0 for k in SHOWN_STATUSES}
    by_source = {k: 0 for k in SOURCES}
    for r in rows:
        by_status[r.shown_status] += 1
        by_source[r.source] += 1
    return {"total": len(rows), "by_status": by_status, "by_source": by_source}


async def counts() -> Dict[str, Any]:
    """``counts_of`` a fresh read. For the admin page only; no route serves it."""
    return counts_of(await list_people())
