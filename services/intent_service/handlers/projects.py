"""Project handlers for chat (issue 2580, step 2): saving the projects a person names during
onboarding, and the "what are my projects" read.

Moved out of ``services/intent/intent_service.py`` without a change to any body: each function here
was an ``IntentService`` method, and the method is now a one-line delegator that passes itself as
``svc``. A handler reads from ``svc`` only what the method read from ``self``.

For a test: the names imported below are bound here at import. To replace one for a project
handler, patch it on this module (``services.intent_service.handlers.projects``), not on the
chat module (Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sqlalchemy import select

from services.consciousness.files_consciousness import (
    empty_projects_message,
    empty_projects_offer,
    format_projects_conscious,
)
from services.database.models import User
from services.database.session_factory import AsyncSessionFactory
from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingResult

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


async def persist_onboarding_projects(
    svc: "IntentService", user_id: str, captured_projects: list
) -> None:
    """
    Issue #490: Persist captured projects from onboarding to database.

    Called when onboarding completes successfully.
    """
    if not captured_projects:
        return

    try:
        from services.database.repositories import ProjectRepository
        from services.database.session_factory import AsyncSessionFactory

        async with AsyncSessionFactory.session_scope() as db_session:
            project_repo = ProjectRepository(db_session)
            for project_info in captured_projects:
                await project_repo.create(
                    name=project_info.get("name", "Unnamed Project"),
                    description=project_info.get("description", ""),
                    owner_id=user_id,
                    is_default=project_info.get("is_default", False),
                )
            await db_session.commit()

        svc.logger.info(
            "Onboarding projects persisted",
            user_id=user_id,
            project_count=len(captured_projects),
        )

        # Issue #838: Persist onboarding formality baseline to user preferences
        # Currently warmth_level defaults to 0.8 (warm) during onboarding.
        # When a formality selection step is added, this wiring will carry
        # the user's chosen tier through to PersonalityProfile.
        try:
            from services.personality.formality import ONBOARDING_TIER_TO_WARMTH

            async with AsyncSessionFactory.session_scope() as pref_session:
                user_result = await pref_session.execute(select(User).where(User.id == user_id))
                user = user_result.scalar_one_or_none()
                if user:
                    prefs = user.preferences or {}
                    # Default onboarding warmth = 0.8 → "warm" tier → "detailed" communication
                    prefs["communication_style"] = prefs.get("communication_style", "detailed")
                    user.preferences = prefs
                    await pref_session.commit()
                    svc.logger.info(
                        "onboarding_formality_persisted",
                        user_id=user_id,
                        communication_style=prefs["communication_style"],
                    )
        except Exception as pref_err:
            svc.logger.warning(f"Formality persistence failed: {pref_err}")

    except Exception as e:
        svc.logger.error(f"Failed to persist onboarding projects: {e}")
        # Don't raise - onboarding message was still delivered


async def handle_projects_query(
    svc: "IntentService",
    intent: Intent,
    workflow_id: str,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
) -> IntentProcessingResult:
    """
    Handle list_projects/show_projects query actions.

    Issue #1102 (Pattern-073 data-substitution fix): replaced hardcoded
    fake-project list with a real PortfolioService.list_active_projects
    query, mirroring the canonical PORTFOLIO handler at
    services/intent_service/canonical_handlers.py:3972. Falls back to an
    honest no-projects-yet message when the user has no active projects
    or when user_id is unavailable (rather than asserting fake data).

    Phase 3C history: Issue #635 CONSCIOUSNESS-TRANSFORM Files/Projects
    introduced the consciousness wrapper; the underlying data path was
    left as hardcoded scaffolding until this issue.
    """
    # No user_id → can't query their portfolio. Honest fallback.
    if not user_id:
        return IntentProcessingResult(
            success=True,
            message=(
                "I can show you your projects, but I need to know who you are first. "
                "Try signing in, or use the portfolio surface for the list."
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "context": {"reason": "no_user_id"},
            },
            workflow_id=workflow_id,
            requires_clarification=False,
            clarification_type=None,
        )

    from services.database.repositories import ProjectRepository
    from services.onboarding.portfolio_service import PortfolioService

    try:
        async with AsyncSessionFactory.session_scope() as session:
            project_repo = ProjectRepository(session)
            portfolio_service = PortfolioService(project_repo)
            projects = await portfolio_service.list_active_projects(user_id=user_id)
    except Exception as e:
        svc.logger.error(f"Failed to list projects for user {user_id}: {e}")
        return IntentProcessingResult(
            success=False,
            message=(
                "I had trouble loading your projects right now. " "You can try again in a moment."
            ),
            intent_data={
                "category": intent.category.value,
                "action": intent.action,
                "confidence": intent.confidence,
                "context": {"error": str(e)},
            },
            workflow_id=workflow_id,
            requires_clarification=False,
            clarification_type=None,
        )

    # Transform domain Project objects → dicts for format_projects_conscious.
    project_dicts = [{"name": p.name, "active": not p.is_archived} for p in projects]

    # #2010: the empty state asks "Would you like to add a project?" — rendered
    # HERE and armed in the same turn, the same offer the manage_portfolio
    # list branch arms. The non-empty list ends plainly
    # (format_projects_conscious).
    # #2035 (Arch's rule, CXO's shape B): its "yes" leads to a WRITE, so
    # it arms the #846 one-slot store with the offer_add_project landing
    # ("yes" asks the name; nothing is written until a name is given),
    # never the #852 contextual hint. First-arm-wins (#1770): the store
    # is popped at turn start, so an entry present now was armed or
    # survival-re-armed THIS turn and is kept.
    if project_dicts:
        message = format_projects_conscious(project_dicts)
    else:
        message = empty_projects_message()
        if session_id:
            _offers = svc.workflow_offer_service
            if _offers.peek_pending_offer(session_id, user_id=user_id) is None:
                _offers.set_pending_offer(
                    session_id, empty_projects_offer(user_id), user_id=user_id
                )
            else:
                svc.logger.info(
                    "write_offer_skipped_live_arm",
                    session_id=session_id,
                    skipped="empty_projects_offer",
                )

    return IntentProcessingResult(
        success=True,
        message=message,
        intent_data={
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
            "context": {"project_count": len(projects)},
        },
        workflow_id=workflow_id,
        requires_clarification=False,
        clarification_type=None,
    )
