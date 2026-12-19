"""Reminder handlers for chat (issue 2580, step 3): the "what reminders do I have?" read.

Moved out of ``services/intent/intent_service.py`` without a change to the body: the function
here was an ``IntentService`` method, and the method is now a one-line delegator that passes
itself as ``svc``. The handler reads from ``svc`` only what the method read from ``self``.

For a test: the names imported below are bound here at import. To replace one for this
handler, patch it on this module (``services.intent_service.handlers.reminders``), not on the
chat module (Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingResult
from services.intent_service.chat_helpers import _coerce_todo_principal

if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


async def handle_list_reminders_query(
    svc: "IntentService",
    intent: Intent,
    workflow_id,
    session_id: str,
    user_id: Optional[str] = None,
) -> IntentProcessingResult:
    """
    Issue #1521: "what reminders do I have?" — reminder LIST query.

    The pre-classifier claims the query shape deterministically
    (QUERY/list_reminders_query) so the LLM classifier never misroutes it
    to the temporal lane; the action-dispatch rail lands here (registered
    in workflow_entries — NO new elif dispatch site, per the #1124
    discipline). Reads the stored reminders via
    TodoIntentHandlers.handle_list_reminders (owner-scoped, aware-UTC).
    """
    svc.logger.info(f"Processing list-reminders query: {intent.action}")

    todo_user_id = _coerce_todo_principal(user_id)  # #1466: never raises on Slack ids
    if not todo_user_id:
        return IntentProcessingResult(
            success=False,
            message=(
                "I need you to be logged in to show your reminders. " "Please log in and try again."
            ),
            intent_data={"category": intent.category.value, "action": intent.action},
            workflow_id=workflow_id,
            error="User not authenticated",
            error_type="AuthenticationRequired",
        )

    message = await svc.todo_handlers.handle_list_reminders(
        intent, session_id, user_id=todo_user_id
    )
    # Issue #748 shape: synchronous read — no workflow_id in the result.
    return IntentProcessingResult(
        success=True,
        message=message,
        intent_data={
            "category": intent.category.value,
            "action": intent.action,
            "confidence": intent.confidence,
        },
    )
