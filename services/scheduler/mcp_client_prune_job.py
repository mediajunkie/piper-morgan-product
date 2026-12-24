"""Daily prune of registered applications that were never connected (issue 2643).

The rule and its numbers are in ``services/mcp/server/client_bounds.py``. This file is
the loop, on the ``EthicsAuditCleanupJob`` pattern.

``DRY_RUN`` (HOST, 2026-12-12): while True the job logs how many rows it would delete and
deletes nothing. It shipped True so the count could be compared with the table's real
total before the first delete. HOST read that count on 2026-12-24 and ruled it off (mails
01MAN03XRPBRVQ7NWMDCNJGZVH and 01MAN0TZ2XR3HABDBK9Q08YS6Y), with the per-run ceiling
lowered for the first runs (``client_bounds.PRUNE_CEILING``).

The log lines carry counts only: never an application's name, address or id.

Two machines running this at once is harmless: the delete is one statement that finds
less to do the second time, so no lock is taken (Arch).
"""

import asyncio
from typing import Any, Dict, Optional

import structlog

logger = structlog.get_logger()

DRY_RUN = False


class McpClientPruneJob:
    def __init__(self, interval_hours: int = 24, dry_run: Optional[bool] = None):
        self.interval_hours = interval_hours
        self.dry_run = DRY_RUN if dry_run is None else dry_run
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def execute_prune(self) -> Dict[str, Any]:
        """One run. Logs the count before the delete and the number deleted after."""
        try:
            from services.database.session_factory import AsyncSessionFactory
            from services.mcp.server import client_bounds

            async with AsyncSessionFactory.session_scope() as session:
                eligible = await client_bounds.count_prunable(session)
                logger.info(
                    "mcp_client_prune_counted",
                    eligible=eligible,
                    ceiling=client_bounds.PRUNE_CEILING,
                    dry_run=self.dry_run,
                )
                _, deleted = await client_bounds.prune(session, dry_run=self.dry_run)
                await session.commit()
            left_over = 0 if self.dry_run else max(0, eligible - deleted)
            logger.info(
                "mcp_client_prune_done",
                eligible=eligible,
                deleted=deleted,
                left_for_next_run=left_over,
                dry_run=self.dry_run,
            )
            return {"success": True, "eligible": eligible, "deleted": deleted}
        except Exception as e:
            logger.error("mcp_client_prune_failed", error_type=type(e).__name__)
            return {"success": False, "eligible": 0, "deleted": 0}

    async def start(self) -> None:
        if self._running:
            logger.warning("McpClientPruneJob already running, ignoring start request")
            return
        self._running = True
        self._task = asyncio.current_task()
        try:
            while self._running:
                await self.execute_prune()
                if self._running:
                    for _ in range(self.interval_hours * 12):  # 5-minute chunks
                        if not self._running:
                            break
                        await asyncio.sleep(300)
        except asyncio.CancelledError:
            self._running = False
            raise
        finally:
            self._task = None

    async def stop(self) -> None:
        if not self._running:
            return
        self._running = False
        if self._task is not None and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
