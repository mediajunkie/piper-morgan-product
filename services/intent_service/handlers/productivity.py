"""Productivity handlers for chat (issue 2580, step 3): "what's my productivity this week?" and
"what did we create this session?".

Arch's sorting note (issue comment 7841696996), group B. Moved out of
``services/intent/intent_service.py`` without a change to any body: each function here was an
``IntentService`` method, and the method is now a one-line delegator that passes itself as
``svc``. A handler reads from ``svc`` only what the method read from ``self``.

For a test: the names imported below are bound here at import. To replace one for these
handlers, patch it on this module (``services.intent_service.handlers.productivity``), not on the
chat module (Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Optional

from services.database.session_factory import AsyncSessionFactory
from services.domain.models import Intent
from services.intent.intent_service import (
    PRODUCTIVITY_GITHUB_CHECK_FAILED,
    IntentProcessingResult,
)
from services.intent_service.chat_helpers import _principal_from_intent

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


async def handle_productivity_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: str
) -> IntentProcessingResult:
    """
    Handle "What's my productivity this week?" query.

    Issue #518: Canonical Query #51 - Productivity Cluster
    Aggregates metrics from todos and optionally GitHub issues.

    Args:
        intent: The classified intent
        workflow_id: Current workflow ID
        session_id: User session ID

    Returns:
        IntentProcessingResult with productivity metrics summary
    """
    svc.logger.info(f"Processing productivity query: {intent.action}")

    try:
        from datetime import datetime, timedelta, timezone

        from services.repositories.todo_repository import TodoRepository

        # Get todo completion stats for the past 7 days
        # #1395 live find (2026-07-12): this queried owner_id=SESSION_id —
        # principal confusion (the #734/ADR-071 class): zero rows for every
        # real user since birth, and an asyncpg DataError on non-UUID
        # session ids (Q51's canonical-run crash). The principal comes from
        # the sanctioned accessor, same as every other handler.
        _owner_id = _principal_from_intent(intent)
        if not _owner_id:
            return IntentProcessingResult(
                success=True,
                message=(
                    "I can pull your productivity stats once you're signed in — "
                    "I don't have a user to look them up for right now."
                ),
                intent_data={
                    "category": intent.category.value,
                    "action": intent.action,
                    "confidence": intent.confidence,
                },
                workflow_id=workflow_id,
                requires_clarification=False,
            )
        async with AsyncSessionFactory.session_scope() as session:
            todo_repo = TodoRepository(session)
            todo_stats = await todo_repo.get_completion_stats(owner_id=_owner_id, days=7)

        # Try to get GitHub stats if configured
        github_stats: Optional[Dict[str, Any]] = None
        try:
            from services.integrations.github.github_integration_router import (
                GitHubIntegrationRouter,
            )

            # Issue #891: pass user_id for token lookup
            github_router = GitHubIntegrationRouter()
            _user_id = _principal_from_intent(intent)
            await github_router.initialize(user_id=_user_id)

            from services.integrations.github.read_failed import GitHubReadFailed

            try:
                _github_available = await github_router.is_available()
            except GitHubReadFailed as _gate_failed:
                # #2151 (Arch 10-24 16:49, CXO 16:54): a failed check gets CXO's
                # couldn't-check line after the summary; not connected gets none.
                svc.logger.warning(
                    "productivity_github_gate_failed",
                    reason=_gate_failed.reason_code,
                    detail=_gate_failed.detail,
                )
                github_stats = {"check_failed": True, "issues_closed": None, "items": []}
                _github_available = False
            if _github_available:
                # Get closed issues from past 7 days
                from services.integrations.github.read_failed import GitHubReadFailed

                try:
                    closed_items = await github_router.get_closed_issues(
                        limit=100, user_id=_user_id
                    )
                except GitHubReadFailed as rf:
                    # #2128: never "Issues/PRs Closed: 0" for a read that did not happen
                    svc.logger.warning(
                        "productivity_github_read_failed",
                        reason=rf.reason_code,
                        detail=rf.detail,
                        repo=rf.repo,
                    )
                    closed_items = None

                if closed_items is None:
                    github_stats = {"read_failed": True, "issues_closed": None, "items": []}
                else:
                    now = datetime.now(timezone.utc)
                    week_ago = now - timedelta(days=7)

                    recent_closed = []
                    for item in closed_items:
                        closed_at_str = item.get("closed_at")
                        if closed_at_str:
                            closed_at = datetime.fromisoformat(closed_at_str.replace("Z", "+00:00"))
                            if closed_at >= week_ago:
                                recent_closed.append(item)

                    github_stats = {
                        "issues_closed": len(recent_closed),
                        "items": recent_closed,
                    }

        except Exception as gh_error:
            svc.logger.warning(f"GitHub productivity metrics unavailable: {gh_error}")
            # CXO 10-24 16:54: a summary that silently leaves GitHub out looks complete.
            github_stats = {"check_failed": True, "issues_closed": None, "items": []}

        # Format productivity summary
        lines = ["**Productivity Summary (Past 7 Days)**\n"]

        # Todo metrics
        lines.append("**Tasks:**")
        lines.append(f"- Completed: {todo_stats['completed']}")
        lines.append(f"- Created: {todo_stats['total_created']}")
        lines.append(f"- Active: {todo_stats['active']}")
        if todo_stats["total_created"] > 0:
            completion_rate = todo_stats["completion_rate"]
            lines.append(f"- Completion Rate: {completion_rate:.1f}%")

        # GitHub metrics (if available)
        if github_stats and github_stats.get("read_failed"):
            lines.append("\n**GitHub:**")
            lines.append(
                "- I couldn't read this account's GitHub connection, so nothing is counted here."
            )
        elif github_stats and not github_stats.get("check_failed"):
            lines.append("\n**GitHub:**")
            lines.append(f"- Issues/PRs Closed: {github_stats['issues_closed']}")

        # Overall assessment
        lines.append("\n**Assessment:**")
        total_completed = todo_stats["completed"] + (
            (github_stats or {}).get("issues_closed") or 0  # #2128: a failed read counts nothing
        )

        if total_completed == 0:
            lines.append("No completed items this week. Consider setting some achievable goals!")
        elif total_completed < 5:
            lines.append(
                f"Light week with {total_completed} item{'s' if total_completed != 1 else ''} completed. Keep building momentum!"
            )
        elif total_completed < 15:
            lines.append(
                f"Solid progress with {total_completed} item{'s' if total_completed != 1 else ''} completed. You're making steady headway!"
            )
        else:
            lines.append(
                f"Highly productive week with {total_completed} item{'s' if total_completed != 1 else ''} completed. Excellent work!"
            )

        if github_stats and github_stats.get("check_failed"):
            lines.append(f"\n{PRODUCTIVITY_GITHUB_CHECK_FAILED}")

        message = "\n".join(lines)

        return IntentProcessingResult(
            success=True,
            message=message,
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "todo_stats": todo_stats,
                "github_stats": github_stats,
                "total_completed": total_completed,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    except Exception as e:
        svc.logger.error(f"Productivity query error: {e}")
        return svc._make_error_result(
            intent=intent,
            workflow_id=workflow_id,
            error=e,
            context="analyzing productivity",
            error_type="ProductivityQueryError",
        )


async def handle_session_activity_query(
    svc: "IntentService", intent: Intent, workflow_id: str, session_id: str
) -> IntentProcessingResult:
    """B4 (#1394, ADR-078 D3) — "what did we create this session?"

    Reads the owner-scoped session_activity ledger (the authoritative record of
    what THIS session created), NOT the floor's ephemeral window or a live-repo
    query — the two surfaces that made B4 honestly find nothing. Owner-scoped by
    construction (D1a): the reader keys on the resolved principal + this session.
    """
    _owner_id = _principal_from_intent(intent)
    if not _owner_id:
        return IntentProcessingResult(
            success=True,
            message=(
                "I can tell you what we've created this session once you're signed "
                "in — I don't have a user to look it up for right now."
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
            },
            workflow_id=workflow_id,
            requires_clarification=False,
        )

    from services.database.repositories import SessionActivityRepository

    async with AsyncSessionFactory.session_scope() as session:
        activities = await SessionActivityRepository(session).list_for_session(
            owner_id=_owner_id, conversation_id=session_id
        )

    if not activities:
        message = "We haven't created anything in this session yet."
    else:
        # #2095: every LEDGER_ACTION_TYPES entry has a label (pinned).
        _label = {
            "issue_created": "issue",
            "doc_created": "doc",
            "todo_created": "todo",
            "reminder_created": "reminder",
            "project_created": "project",
        }
        rows = []
        for a in activities:  # newest first
            kind = _label.get(a.action_type, a.action_type.replace("_", " "))
            ref = a.target_ref or ""
            if ref.split(":", 1)[0] in ("todo", "reminder", "project"):
                # Piper's own record: the title is what the person knows it by;
                # the id is a database fact nobody typed.
                rows.append(f"a {kind}: {a.target_title or '(untitled)'}")
            else:
                title = f" — {a.target_title}" if a.target_title else ""
                rows.append(f"{ref} ({kind}){title}")
        from services.intent_service.reminder_copy import listed

        message = listed("Here's what we created this session:", rows)  # issue 2885

    return IntentProcessingResult(
        success=True,
        message=message,
        intent_data={
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
            "activity_count": len(activities),
        },
        workflow_id=workflow_id,
        requires_clarification=False,
    )
