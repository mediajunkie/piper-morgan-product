"""Issue 2735, the complete pick: "the overdue one" on a GROUPED line completes one
overdue copy by id, and asks first only when several copies are overdue on one day.

The complete pick judged a grouped line by its first copy, as delete did. The
narrowing (``overdue_copy_narrowing``) now reads every copy for this verb too:

- one overdue copy: it is completed at once, by id (a single row completes at once on
  this pick today, and a completion can be undone). CXO's addition (mail
  01MAAF1NDWW0M91YK5Y048PEED): the completed line carries the date, because the title
  is on more than one row and the person could not otherwise tell which copy it was;
- several on one day: ``Mark one of your 2 overdue "call mom" to-dos as done?
  (yes/no)``. Yes completes the first overdue copy in list order, by the id stored at
  arm time; no gives the pick's decline line;
- several on different days: removed by issue 2807. Since issue 2794 a line's copies
  share one due day; a recorded line whose copies no longer do gets the list-changed
  reply (``line_day_check``).

The yes/no is a pending kind of its own (Arch, mail 01MAAF66KM8SAZ2TJTPA73W2M8). The
one-or-all record refuses a bare yes by design and the floor's ``Mark "x" as done?``
belongs to a rail this turn does not pass through, so neither is reused. Arch's
conditions: (1) the record stores one id, chosen at arm time, and the title; (2) yes
re-reads the row by id through the user-scoped ``list_todos`` and completes it; (3) no
gives the pick's existing decline line; (4) anything else returns None and the record
releases; (5) same pending-offer store, same lifetime; (6) routed through
``grouped_confirm_ordinal.handle_group_answer_turn``, so the chat module gains no line.

HOST's lines (mail 01MAAF3WVEWP8127D7XMWVSKZ3): one id; only that id is completed;
no, anything else and a release complete nothing; logs carry no title and no id.
"""

from typing import Any, Dict, Optional
from uuid import UUID

import structlog

from services.intent_service.reminder_copy import markdown_literal

logger = structlog.get_logger(__name__)

COMPLETE_COPY_KIND = "complete_overdue_copy_confirm"
COMPLETE_COPY_WORKFLOW = "confirm_complete_overdue_copy"
COMPLETE_COPY_PENDING_FLAG = "complete_overdue_copy_pending"


def grouped_overdue_complete_confirm_question(title: str, overdue: int, noun: str) -> str:
    """CXO's form, verbatim: ``Mark one of your 2 overdue "call mom" to-dos as done?
    (yes/no)``."""
    from services.intent_service.reminder_copy import noun_plural

    return f'Mark one of your {overdue} overdue "{markdown_literal(title)}" {noun_plural(noun)} as done? (yes/no)'


def dated_completed_line(todo: Any, due: str) -> str:
    """The ordinary completed line with the copy's date after its title (CXO): the
    line's own words, unchanged, plus `` (due Dec 19)``. No date words: the line as is."""
    from services.intent_service.todo_handlers import format_todo_completed_conscious

    line = format_todo_completed_conscious(todo)
    # Both sides are rendered text: the line is written with the title escaped, so the
    # fragment looked for is escaped the same way. Do not change one side alone.
    quoted = f"'{markdown_literal(todo.text)}'"
    if not due or line.count(quoted) != 1:
        return line
    return line.replace(quoted, f"{quoted} (due {due})")


def _data(**extra: Any) -> Dict[str, Any]:
    return {"category": "execution", "action": "complete_todo", **extra}


async def complete_copy_now(
    todo_id: str,
    title: str,
    due: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    payload: Dict[str, Any],
    intent_service: Any,
) -> Dict[str, Any]:
    """Complete ONE copy by id: re-read the person's open rows, find that id, complete
    it. A row gone since the ask is said and nothing else is touched."""
    from services.intent_service.floor_write_ask import one_item_gone_line

    principal = str(user_id) if user_id else payload.get("user_id")
    try:
        todo_user_id = UUID(str(principal))
    except (ValueError, TypeError):
        return {
            "message": "I need you to be logged in to complete to-dos. Nothing has been changed.",
            "intent_data": _data(error_type="AuthenticationRequired"),
        }
    todo_service = intent_service.todo_handlers.todo_service
    try:
        todos = await todo_service.list_todos(user_id=todo_user_id, include_completed=False)
    except Exception as e:  # silent-ok: error-logged; honest no-op copy, nothing changed
        logger.error("complete_overdue_copy_list_failed", error_type=type(e).__name__)
        return {
            "message": (
                "I couldn't look up your to-dos just now, so I haven't changed anything. "
                "Try again in a moment."
            ),
            "intent_data": _data(),
        }
    if str(todo_id) not in {str(t.id) for t in todos or []}:
        return {"message": one_item_gone_line(title), "intent_data": _data(pick_target_gone=True)}
    completed = await todo_service.complete_todo(todo_id=UUID(str(todo_id)), user_id=todo_user_id)
    if not completed:
        return {
            "message": "I couldn't complete that to-do. It might have been deleted.",
            "intent_data": _data(complete_failed=True),
        }
    logger.info("complete_overdue_copy_done", session_id=session_id, dated=bool(due))
    return {
        "message": dated_completed_line(completed, due),
        "intent_data": _data(complete_overdue_copy=True),
    }


def _offer(payload: Dict[str, Any], question: str) -> Dict[str, Any]:
    from services.intent_service.delete_todo_pick import VERB_COMPLETE, _decline_message

    return {
        "workflow_type": COMPLETE_COPY_WORKFLOW,
        "question": question,
        "pending_action": dict(payload),
        "decline_message": _decline_message(payload.get("noun") or "todo", VERB_COMPLETE),
    }


def arm_complete_copy_confirm(
    todo_id: str,
    title: str,
    overdue: int,
    due: str,
    noun: str,
    copy: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    principal: Optional[str],
    intent_service: Any,
) -> Dict[str, Any]:
    """Arm the yes/no for ONE copy (Arch 1: the id is chosen here, at arm time)."""
    question = grouped_overdue_complete_confirm_question(title, overdue, copy)
    payload = {
        "kind": COMPLETE_COPY_KIND,
        "action": COMPLETE_COPY_WORKFLOW,
        "user_id": principal,
        "todo_id": str(todo_id),
        "title": title,
        "noun": noun,
        "due": due,
        "question": question,
        "summary": f"mark one overdue {noun} as done",
    }
    intent_service.workflow_offer_service.set_pending_offer(
        session_id, _offer(payload, question), user_id=user_id
    )
    logger.info("complete_overdue_copy_armed", session_id=session_id, overdue=overdue)
    return {
        "message": question,
        "intent_data": _data(**{COMPLETE_COPY_PENDING_FLAG: True}),
        "requires_clarification": True,
    }


async def handle_complete_copy_confirm_turn(
    pending_offer: Dict[str, Any],
    message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """The ANSWER half. Yes completes the armed id; no declines; anything else returns
    None and the record, already popped, is released."""
    payload = pending_offer.get("pending_action") or {}
    if payload.get("kind") != COMPLETE_COPY_KIND or not payload.get("todo_id"):
        return None
    text = (message or "").strip()
    if not text:
        return None
    from services.intent_service.reminder_clear import _principal_mismatch

    if _principal_mismatch(payload, user_id):
        logger.warning("complete_overdue_copy_principal_mismatch", session_id=session_id)
        return {
            "message": "Let's hold off on that — nothing has been changed.",
            "intent_data": _data(principal_mismatch=True),
        }
    from services.intent_service.acceptance import AcceptanceVerdict, evaluate_acceptance
    from services.shared_types import EffectClass

    verdict = evaluate_acceptance(
        text,
        effect=EffectClass.WRITE,
        outwardness=None,
        armed_question=pending_offer.get("question"),
    )
    if verdict is AcceptanceVerdict.ACCEPT:
        return await complete_copy_now(
            str(payload["todo_id"]),
            str(payload.get("title") or ""),
            str(payload.get("due") or ""),
            session_id=session_id,
            user_id=user_id,
            payload=payload,
            intent_service=intent_service,
        )
    if verdict is AcceptanceVerdict.DECLINE:
        return {
            "message": str(pending_offer.get("decline_message") or ""),
            "intent_data": _data(complete_overdue_copy_declined=True),
        }
    return None


async def run_confirm_complete_overdue_copy_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """Generic-accept landing (registered ``confirm_complete_overdue_copy``,
    action_triggered=False). The answer turn above takes a yes before the generic seam
    sees it, so this is reached only by an accept that turn did not take; it writes
    nothing: it asks the same question again and re-arms the same record. effect: READ
    (the precedent of the other pick landings)."""
    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != COMPLETE_COPY_KIND or intent_service is None:
        logger.error("complete_overdue_copy_missing_or_foreign_payload", kind=payload.get("kind"))
        return None
    question = str(payload.get("question") or "")
    if not question:  # nothing to quote back: ask nothing, arm nothing
        return None
    intent_service.workflow_offer_service.set_pending_offer(
        session_id, _offer(payload, question), user_id=user_id
    )
    return {
        "message": "Just so I get it right: " + question,
        "intent_data": _data(**{COMPLETE_COPY_PENDING_FLAG: True}),
        "requires_clarification": True,
    }
