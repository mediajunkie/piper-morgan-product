"""Bounds on registered applications (issue 2643; HOST and Arch, 2026-12-12).

An application registers itself through a public endpoint and each registration is a row
in ``mcp_oauth_clients``. Two bounds keep that table from growing without limit:

- **A cap** on applications that were registered and never connected. A registration that
  would go past it is refused with a 429 (``web/routers/mcp_oauth.py``). The check is
  soft: two registrations arriving together can both pass at the cap. A hard bound is not
  needed (HOST).
- **A prune** of never-connected applications older than ``MAX_AGE`` (the daily job in
  ``services/scheduler/mcp_client_prune_job.py``).

"Never connected" has ONE definition, here, used by both (Arch): no row at all for the
application in ``mcp_oauth_codes`` and none in ``mcp_oauth_refresh_tokens``, revoked or
not. A consent writes a code row, and the provider never deletes from either table, so an
application any person ever approved is never counted and never pruned. (Erasing a person
removes their rows; an application only they approved then counts as never connected.)

Neither table has a foreign key to ``mcp_oauth_clients``, so the database would not stop a
delete of a connected application. The predicate is what does.

Nothing in ``services/``, ``web/`` or ``scripts/`` deletes from the code or refresh-token
tables except the erase script. If anyone ever adds a cleanup of expired codes or tokens,
this rule must change with it, or a connected application would look never connected
(HOST, 2026-12-12).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Tuple

from sqlalchemy import and_, delete, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.database.models import MCPOAuthClient, MCPOAuthCode, MCPOAuthRefreshToken

# HOST's numbers (2026-12-12).
NEVER_CONNECTED_CAP = 200
MAX_AGE = timedelta(days=2)
# Per run, so a wrong condition cannot empty the table at once. 20 for the first real runs
# (HOST, 2026-12-24, mail 01MAN0TZ2XR3HABDBK9Q08YS6Y): a ceiling has to be smaller than the
# table to bind. It goes back to 200 only on HOST's word, after a run whose deleted number
# equals its counted one.
PRUNE_CEILING = 20
REGISTRATION_RETRY_AFTER_SECONDS = 24 * 60 * 60


def never_connected() -> Any:
    """The one definition: no code row and no refresh-token row names this application."""
    return and_(
        ~exists().where(MCPOAuthCode.client_id == MCPOAuthClient.client_id),
        ~exists().where(MCPOAuthRefreshToken.client_id == MCPOAuthClient.client_id),
    )


async def count_never_connected(session: AsyncSession) -> int:
    result = await session.execute(
        select(func.count()).select_from(MCPOAuthClient).where(never_connected())
    )
    return int(result.scalar_one())


async def registration_is_full(session: AsyncSession) -> bool:
    """True when one more never-connected application would go past the cap."""
    return await count_never_connected(session) >= NEVER_CONNECTED_CAP


def _prunable(cutoff: datetime) -> Any:
    return and_(never_connected(), MCPOAuthClient.created_at < cutoff)


async def count_prunable(session: AsyncSession, now: Optional[datetime] = None) -> int:
    cutoff = (now or datetime.now(timezone.utc)) - MAX_AGE
    result = await session.execute(
        select(func.count()).select_from(MCPOAuthClient).where(_prunable(cutoff))
    )
    return int(result.scalar_one())


async def prune(
    session: AsyncSession, now: Optional[datetime] = None, dry_run: bool = True
) -> Tuple[int, int]:
    """Remove never-connected applications older than ``MAX_AGE``, oldest first, at most
    ``PRUNE_CEILING`` in one call. Returns ``(eligible, deleted)``; with ``dry_run`` nothing
    is deleted and ``deleted`` is 0. The caller commits.

    One DELETE statement, with the whole condition inside its subselect, so the delete
    never acts on an earlier count. The statement reads one snapshot (Postgres, READ
    COMMITTED): a consent committed while that single statement is running is not seen.
    The application is then deleted with a code row left behind, its token exchange
    fails, and it registers again. That is accepted (Arch): the window is one statement's
    run time, and the application was never connected for over two days. Running the
    prune twice, or on two machines at once, is harmless: the second finds less to delete.
    """
    cutoff = (now or datetime.now(timezone.utc)) - MAX_AGE
    eligible = await count_prunable(session, now)
    if dry_run or eligible == 0:
        return eligible, 0
    oldest = (
        select(MCPOAuthClient.client_id)
        .where(_prunable(cutoff))
        .order_by(MCPOAuthClient.created_at)
        .limit(PRUNE_CEILING)
    )
    result = await session.execute(
        delete(MCPOAuthClient)
        .where(MCPOAuthClient.client_id.in_(oldest))
        .execution_options(synchronize_session=False)
    )
    return eligible, int(result.rowcount or 0)
