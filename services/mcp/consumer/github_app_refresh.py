"""#2342 (ADR-081 D3): what the one GitHub credential resolver does with a stored grant in
App mode: serve it, refresh it first, or say why it can't be served.

Rulings this implements (Arch, issue 2342, 2026-11-11 19:09, 19:11, 19:23 and
2026-11-12 06:51):

* a grant **without the App marker never serves** in App mode. It is a classic grant by
  definition, so the verdict is ``cutover``;
* a **damaged** record is a read failure, never classic;
* a token with under five minutes left is **refreshed before serving**, and two
  concurrent requests **spend the refresh token once**: an in-process lock per owner,
  and on Postgres ``pg_advisory_xact_lock`` on a key namespaced to this use, taken in the
  transaction that re-reads the grant, refreshes only if it is still due, and writes the
  new pair;
* a **rejected** refresh re-reads the store once. A newer pair written by a concurrent
  request serves; otherwise the verdict is ``refresh_rejected``. The dead pair is left
  in the store;
* a refresh that **could not complete** (timeout, connection failure, 5xx, an
  unclassifiable answer) leaves the store exactly as it was. The current token serves
  if it has not actually expired; otherwise the verdict is unreachable;
* a **scoped** process (the MCP app: decrypt-only, #1982) never attempts a refresh. It
  can neither write the new pair nor hold the App's client secret;
* so the **main app refreshes in the background** (Arch 2026-11-12 06:52):
  ``background_refresh_pass`` runs every 30 minutes in App mode and refreshes every
  App-marked grant on a BOUND binding with under two hours left, under the same lock. A
  person who uses Piper only through the Claude connector then nearly always finds a
  live token in the MCP app.

The write is the LAST step under the lock: ``store_user_key`` commits inside the call
and ``pg_advisory_xact_lock`` releases at commit, so nothing after the write may assume
the lock is still held.

No token appears in any log line here.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import time
from dataclasses import dataclass, field
from typing import Dict, Optional

import structlog
from sqlalchemy import select, text

from services.database.session_factory import AsyncSessionFactory
from services.infrastructure.logging.evidence import evidence  # noqa: E402 (#2350)
from services.security.field_encryption import ENV_SCOPED_SUBKEYS

from .connector_grant_store import ConnectorGrantStore
from .github_app_grant import (
    REASON_CUTOVER,
    REASON_REFRESH_REJECTED,
    REFRESH_SKEW_SECONDS,
    GitHubAppGrant,
    GrantRecordDamaged,
    app_mode,
    classify,
)

logger = structlog.get_logger(__name__)

_GITHUB = "github"
_LOCK_NAMESPACE = "github_grant_refresh:"

#: The background pass refreshes a grant with less than this left (Arch: 2 hours).
BACKGROUND_DUE_WITHIN_SECONDS = 2 * 3600
#: How often the background pass runs (Arch: every 30 minutes).
BACKGROUND_INTERVAL_SECONDS = 30 * 60

# One asyncio lock per owner, for requests inside this process. The Postgres advisory
# lock covers other processes and machines; this one also covers the SQLite unit layer.
_OWNER_LOCKS: Dict[str, asyncio.Lock] = {}


@dataclass(frozen=True)
class AppGrantVerdict:
    """Exactly one of: ``token`` (serve with it), ``stale_reason`` (the binding goes
    STALE with that reason; ``None``-reason staleness is ``absent``), ``read_failed``
    (the store could not be read: UNREACHABLE, never absence), or ``unreachable`` (the
    refresh could not complete and the token has expired; the store is untouched)."""

    token: Optional[str] = None
    stale_reason: Optional[str] = None
    absent: bool = False
    read_failed: bool = False
    unreachable: bool = False
    # What happened, for the background pass's one log line: "fresh", "refreshed",
    # "could_not_complete", "rejected", "raced" or "" (not a refresh result).
    event: str = ""

    def __repr__(self) -> str:  # never a token
        return (
            f"AppGrantVerdict(serves={self.token is not None}, "
            f"stale_reason={self.stale_reason!r}, absent={self.absent}, "
            f"read_failed={self.read_failed}, unreachable={self.unreachable})"
        )


def process_can_refresh() -> bool:
    """False in a scoped (decrypt-only) process, which can never write a new pair."""
    return not os.getenv(ENV_SCOPED_SUBKEYS)


def advisory_lock_key(owner_id) -> int:
    """The signed 64-bit key for ``pg_advisory_xact_lock``: a hash of the namespace and
    the owner, so no other advisory lock can collide with this use."""
    digest = hashlib.sha256(f"{_LOCK_NAMESPACE}{owner_id}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big", signed=True)


async def _take_advisory_lock(session, owner_id) -> None:
    bind = session.get_bind()
    if getattr(getattr(bind, "dialect", None), "name", "") != "postgresql":
        return
    await session.execute(
        text("SELECT pg_advisory_xact_lock(:key)"), {"key": advisory_lock_key(owner_id)}
    )


def _classify_or_failed(raw: Optional[str]):
    """(grant, verdict): a grant to work with, or the verdict that ends the read."""
    if raw is None:
        return None, AppGrantVerdict(absent=True)
    try:
        grant = classify(raw)
    except GrantRecordDamaged:
        logger.warning("github_app_grant_record_damaged")
        return None, AppGrantVerdict(read_failed=True)
    if grant is None:
        return None, AppGrantVerdict(stale_reason=REASON_CUTOVER)
    return grant, None


async def _read_grant(owner_id) -> Optional[str]:
    """The stored value, from the encrypted row only. The seam tests patch."""
    async with AsyncSessionFactory.session_scope() as session:
        return await ConnectorGrantStore().get_encrypted_strict(session, str(owner_id), _GITHUB)


def _new_handler():
    from .github_oauth_handler import GitHubOAuthHandler

    return GitHubOAuthHandler()


async def app_grant_verdict(owner_id, raw: Optional[str]) -> AppGrantVerdict:
    """The resolver's verdict for a BOUND binding's stored value in App mode."""
    grant, verdict = _classify_or_failed(raw)
    if verdict is not None:
        return verdict
    if not grant.refresh_due():
        return AppGrantVerdict(token=grant.access_token, event="fresh")
    if not process_can_refresh() or not app_mode():
        # A scoped process can't write a new pair; a process without App mode holds no
        # client secret. Neither may spend the refresh token.
        if grant.access_expired():
            logger.warning(
                "github_app_grant_expired_where_it_cannot_be_refreshed",
                scoped=not process_can_refresh(),
                app_mode=app_mode(),
            )
            return AppGrantVerdict(unreachable=True)
        return AppGrantVerdict(token=grant.access_token)
    return await _refresh_under_lock(owner_id)


def _due(grant: GitHubAppGrant, due_within: int) -> bool:
    return time.time() >= grant.access_expires_at - due_within


async def _refresh_under_lock(
    owner_id, *, due_within: int = REFRESH_SKEW_SECONDS
) -> AppGrantVerdict:
    lock = _OWNER_LOCKS.setdefault(str(owner_id), asyncio.Lock())
    async with lock:
        rejected_pair: Optional[GitHubAppGrant] = None
        try:
            async with AsyncSessionFactory.session_scope() as session:
                await _take_advisory_lock(session, owner_id)
                store = ConnectorGrantStore()
                raw = await store.get_encrypted_strict(session, str(owner_id), _GITHUB)
                current, verdict = _classify_or_failed(raw)
                if verdict is not None:
                    return verdict
                if not _due(current, due_within):
                    # Another request refreshed while this one waited for the lock.
                    return AppGrantVerdict(token=current.access_token, event="fresh")
                outcome = await _new_handler().refresh_grant(current.refresh_token)
                if outcome.refreshed:
                    # One write, both tokens: the old refresh token is already spent.
                    # LAST step under the lock: this call commits, which releases it.
                    try:
                        await store.store_app_grant(session, str(owner_id), _GITHUB, outcome.grant)
                    except Exception as e:
                        # Arch 2026-11-12 07:24: GitHub has already spent the old refresh
                        # token, so the next refresh will be rejected and the person told
                        # to reconnect. Its own event, so that later ``refresh_rejected``
                        # can be explained from the log.
                        logger.error(
                            "github_app_grant_refreshed_write_failed",
                            owner_id=str(owner_id),
                            error=type(e).__name__,
                        )
                        return AppGrantVerdict(read_failed=True, event="could_not_complete")
                    evidence("github_app_grant_refreshed", owner_id=str(owner_id))
                    return AppGrantVerdict(token=outcome.grant.access_token, event="refreshed")
                if outcome.could_not_complete:
                    # Nothing is written back and the binding is not marked.
                    if current.access_expired():
                        return AppGrantVerdict(unreachable=True, event="could_not_complete")
                    return AppGrantVerdict(token=current.access_token, event="could_not_complete")
                rejected_pair = current
        except Exception:
            logger.warning("github_app_grant_refresh_read_failed", exc_info=True)
            return AppGrantVerdict(read_failed=True)
        # Rejected. Re-read once, in a fresh session, before calling it stale (Arch
        # 2026-11-11 19:11): a pair written by a concurrent request that this lock did
        # not cover must serve, never send a person to reconnect a working connection.
        try:
            newer, verdict = _classify_or_failed(await _read_grant(owner_id))
        except Exception:
            logger.warning("github_app_grant_reread_failed", exc_info=True)
            return AppGrantVerdict(read_failed=True)
        if (
            newer is not None
            and newer.refresh_token != rejected_pair.refresh_token
            and not newer.access_expired()
        ):
            evidence("github_app_grant_refresh_raced_served_newer", owner_id=str(owner_id))
            return AppGrantVerdict(token=newer.access_token, event="raced")
        return AppGrantVerdict(stale_reason=REASON_REFRESH_REJECTED, event="rejected")


async def _bound_github_owners() -> list:
    """Owner ids of every BOUND GitHub binding. The seam tests patch."""
    from services.database.models import ConnectorBinding

    from .connector import ConnectorStatusState

    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(
            select(ConnectorBinding.owner_id).where(
                ConnectorBinding.connector == _GITHUB,
                ConnectorBinding.status == ConnectorStatusState.BOUND.value,
            )
        )
        return [row[0] for row in result.all()]


# --- What the last pass did, for /health (issue 2449) ---
# The background pass writes its counts to one log line, and no seat reads beta's logs.
# It is also a silent no-op outside App mode or in a scoped process. On 2026-11-26 nobody
# could tell from outside whether grants were being refreshed at all. This is the pass's
# own record of itself, set by the pass and read by /health; nothing is computed twice.
#
# HOST's conditions (issue 2449, 2026-11-26), since /health is readable signed out:
# aggregate only. Counts, two booleans and one time to the minute. No owner, no login, no
# token, no per-grant row, no reason text, no duration.
#
# Issue 2457 added two counts for the pass's fill of GitHub's numeric user id onto
# bindings that have none (``id_filled``, ``id_fill_failed``), and one number that is
# NOT a running count: ``id_shared_now`` (below), how many GitHub ids are held by two
# or more accounts at the moment of that pass. Numbers only, as above: no id, login or
# owner appears here or in any log line.
PASS_COUNT_KEYS = (
    "seen",
    "refreshed",
    "already_fresh",
    "rejected",
    "could_not_complete",
    "id_filled",
    "id_fill_failed",
)


def _zero_counts() -> Dict[str, int]:
    return {key: 0 for key in PASS_COUNT_KEYS}


@dataclass
class _PassRecord:
    """The pass's record of itself since this process started. Counts, two booleans and
    one time; there is no field here that could hold anything identifying."""

    app_mode: Optional[bool] = None
    can_refresh: Optional[bool] = None
    last_pass_at: Optional[str] = None
    last_pass: Dict[str, int] = field(default_factory=_zero_counts)
    totals: Dict[str, int] = field(default_factory=_zero_counts)
    passes: int = 0
    list_failed: int = 0
    # Issue 2457 (Arch 2026-12-03, mail 01M8ZJF0HA; HOST 01M8ZJFNRP): how many GitHub
    # ids two or more accounts hold, read from the table at the last pass. True AT
    # THAT PASS, not a running total, so it is not in ``totals`` and a restart does not
    # lose it. None = unknown: no pass yet, a pass that did not measure, or a query
    # that failed. Unknown is never reported as 0.
    id_shared_now: Optional[int] = None


_pass_record = _PassRecord()


def _record_pass(
    counts: Dict[str, int],
    *,
    in_app_mode: bool,
    can_refresh: bool,
    listed: bool,
    id_shared_now: Optional[int] = None,
) -> None:
    """Store one finished pass. ``listed`` False means the list of bound grants could not
    be read, so the zero counts are "not measured", not "nothing to do"."""
    record = _pass_record
    record.app_mode = bool(in_app_mode)
    record.can_refresh = bool(can_refresh)
    record.last_pass_at = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
    record.last_pass = {key: int(counts.get(key, 0)) for key in PASS_COUNT_KEYS}
    record.totals = {
        key: record.totals.get(key, 0) + record.last_pass[key] for key in PASS_COUNT_KEYS
    }
    record.passes += 1
    if not listed:
        record.list_failed += 1
    # This pass's reading, or unknown. Never carried over from an earlier pass.
    record.id_shared_now = id_shared_now


def refresh_health() -> Dict[str, object]:
    """What /health shows under ``services.github_app_refresh``. Before the first pass
    since boot, ``app_mode``, ``can_refresh`` and ``last_pass_at`` are None and every
    count is zero: "no pass yet" is said, never guessed. Returns copies."""
    record = _pass_record
    return {
        "app_mode": record.app_mode,
        "can_refresh": record.can_refresh,
        "last_pass_at": record.last_pass_at,
        "last_pass": dict(record.last_pass),
        "totals": dict(record.totals),
        "passes": record.passes,
        "list_failed": record.list_failed,
        "id_shared_now": record.id_shared_now,
    }


async def background_refresh_pass(
    *, due_within: int = BACKGROUND_DUE_WITHIN_SECONDS
) -> Dict[str, int]:
    """#2342 (Arch 2026-11-12 06:52): one pass of the main app's background refresh.

    Only in App mode and never in a scoped process. Takes only App-marked grants whose
    binding is BOUND and that have under ``due_within`` left; a STALE or UNBOUND binding
    is never refreshed, and a classic grant is left for the resolver and the cutover
    script. A rejected refresh marks the binding STALE with ``refresh_rejected``; one
    that can't complete writes nothing, and the next pass retries it. Writes one log
    line with the counts and returns them. Never raises. Every exit records the pass
    for /health (issue 2449), the two no-op exits included."""
    counts = _zero_counts()
    in_app_mode, can_refresh = app_mode(), process_can_refresh()
    if not in_app_mode or not can_refresh:
        _record_pass(counts, in_app_mode=in_app_mode, can_refresh=can_refresh, listed=True)
        return counts
    try:
        owners = await _bound_github_owners()
    except Exception:
        logger.warning("github_app_background_refresh_list_failed", exc_info=True)
        _record_pass(counts, in_app_mode=True, can_refresh=True, listed=False)
        return counts
    for owner_id in owners:
        try:
            grant = classify(await _read_grant(owner_id))
        except Exception:  # an unreadable or damaged row: not this pass's to judge
            logger.warning("github_app_background_refresh_read_failed", owner_id=str(owner_id))
            continue
        if grant is None:
            continue  # absent or classic: not an App-marked grant
        counts["seen"] += 1
        if not _due(grant, due_within):
            counts["already_fresh"] += 1
            await _fill_github_user_id(owner_id, grant.access_token, counts)
            continue
        verdict = await _refresh_under_lock(owner_id, due_within=due_within)
        if verdict.event == "refreshed":
            counts["refreshed"] += 1
            # The token AFTER this pass's refresh, never the one just replaced.
            await _fill_github_user_id(owner_id, verdict.token, counts)
        elif verdict.event in ("fresh", "raced"):
            counts["already_fresh"] += 1
            await _fill_github_user_id(owner_id, verdict.token, counts)
        elif verdict.event == "rejected":
            counts["rejected"] += 1
            await _mark_refresh_rejected(owner_id)
        else:
            counts["could_not_complete"] += 1
    id_shared_now = await _github_ids_shared_now()
    evidence("github_app_background_refresh_pass", id_shared_now=id_shared_now, **counts)
    _record_pass(
        counts, in_app_mode=True, can_refresh=True, listed=True, id_shared_now=id_shared_now
    )
    return counts


async def _github_ids_shared_now() -> Optional[int]:
    """Issue 2457 (Arch 2026-12-03, mail 01M8ZJF0HA): one query per pass, after the
    loop. How many GitHub ids are held by two or more accounts whose binding is BOUND or
    STALE, as the table stands now. The double binding 2457 prevents from now on can
    already exist; this is the number HOST brings to xian, read without a live database
    step. A number only. Its own ``try``: a failure is None (unknown), never 0, so a
    failed query never reads as "no double bindings". Never raises."""
    try:
        from services.connectors.binding_repository import ConnectorBindingRepository

        async with AsyncSessionFactory.session_scope() as session:
            return await ConnectorBindingRepository(session).shared_external_account_count(_GITHUB)
    except Exception as e:  # silent-ok: reported as unknown (None), logged by class; the pass's refresh counts stand
        logger.warning("github_app_background_shared_count_failed", error=type(e).__name__)
        return None


async def _fill_github_user_id(
    owner_id, access_token: Optional[str], counts: Dict[str, int]
) -> None:
    """Issue 2457 (PPM 2026-12-03; Arch's and HOST's conditions): the fill for a grant
    stored before the connect recorded GitHub's numeric user id. For a BOUND binding
    with no stored id, one ``GET /user`` with that grant's own, current token, and the
    id is stored on the binding. Without it, a second Piper account could still bind
    this GitHub login.

    IT ONLY FILLS. If another account already holds the same id (the double binding
    2457 prevents from now on), the fill does nothing about it: no refusal, no revoke,
    no disconnect. That such pairs exist is reported once per pass as a number
    (``_github_ids_shared_now``); what to do about one is a person's decision.

    A fill that cannot complete writes nothing and is counted (``id_fill_failed``); the
    next pass tries again. It runs in its own ``try``, so it never fails or marks this
    owner's refresh. Nothing here logs a token, a reply body or an id. Never raises."""
    try:
        from services.connectors.binding_repository import ConnectorBindingRepository

        from .connector import ConnectorStatusState

        async with AsyncSessionFactory.session_scope() as session:
            row = await ConnectorBindingRepository(session).get(owner_id, _GITHUB)
        if row is None or row.status != ConnectorStatusState.BOUND.value or row.external_account_id:
            return  # nothing to fill
        if not access_token:
            counts["id_fill_failed"] += 1
            return
        github_user_id = await _new_handler().read_github_user_id(access_token)
        if github_user_id is None:
            counts["id_fill_failed"] += 1
            return
        async with AsyncSessionFactory.session_scope() as session:
            wrote = await ConnectorBindingRepository(session).fill_external_account_id(
                owner_id, _GITHUB, github_user_id
            )
            await session.commit()
        if wrote:
            counts["id_filled"] += 1
    except Exception as e:  # silent-ok: the fill is best-effort; counted, logged by class, and the refresh it follows is untouched
        logger.warning("github_app_background_id_fill_failed", error=type(e).__name__)
        counts["id_fill_failed"] += 1


async def _mark_refresh_rejected(owner_id) -> None:
    """STALE with ``refresh_rejected``, through the adapter's one stale-writing function
    (only over BOUND, best-effort)."""
    from .github_adapter import GitHubCredential, GitHubMCPSpatialAdapter

    await GitHubMCPSpatialAdapter._mark_oauth_binding_stale(
        GitHubCredential(owner_id=owner_id, mcp_server_ref=_GITHUB, token=None, leg="oauth"),
        reason=REASON_REFRESH_REJECTED,
    )
