"""Issue 2735, the clear pick: "the overdue one" on a GROUPED line, narrowed to its
overdue copies first, then clear's three existing branches on the narrowed copy (Arch,
mail 01MAAF66KM8SAZ2TJTPA73W2M8; CXO's forms, mail 01MAAF1NDWW0M91YK5Y048PEED).

What "clear" means is the person's stored choice (``_clear_bound`` in
``delete_todo_pick``):

- done: the complete forms (``overdue_copy_complete``); a copy completed at once keeps
  clear's disclosure clause, as a single row does today;
- delete: delete's forms as built (the dated one-row confirm, or "one of your N
  overdue");
- no stored meaning: clear's existing verb question over ONE copy's id. With several
  overdue copies on one day it names the count (CXO), over the first overdue copy.

Issue 2807 removed the pick over one line's copies on different days: since issue
2794 a line's copies share one due day, and a recorded line whose copies no longer do
gets the list-changed reply (``line_day_check``).
"""

from typing import Any, Dict, List, Optional

import structlog

from services.intent_service.reminder_copy import markdown_literal

logger = structlog.get_logger(__name__)

CLEAR_AS_COMPLETE = "complete"
CLEAR_AS_DELETE = "delete"
CLEAR_AS_ASK = "ask"


async def stored_clear_meaning(user_id: Optional[str]) -> str:
    """The person's stored meaning of 'clear', as one of the three branch names."""
    from services.intent_service.clear_todos import _CLEAR_VERB_LITERAL
    from services.intent_service.reminder_clear import (
        VALUE_COMPLETE,
        VALUE_DELETE,
        inference_key,
    )
    from services.intent_service.verified_inference import get_verified_inference

    stored = await get_verified_inference(user_id, inference_key(_CLEAR_VERB_LITERAL))
    value = (stored or {}).get("value")
    if value == VALUE_COMPLETE:
        return CLEAR_AS_COMPLETE
    if value == VALUE_DELETE:
        return CLEAR_AS_DELETE
    return CLEAR_AS_ASK


def with_clear_disclosure(out: Dict[str, Any]) -> Dict[str, Any]:
    """Clear's disclosure clause after a copy completed at once; a question or an
    honest failure is returned as it is (the rule ``_clear_bound`` follows)."""
    from services.intent_service.clear_todos import _clear_disclosure_clause

    if not (out.get("intent_data") or {}).get("complete_overdue_copy"):
        return out
    return {
        **out,
        "message": f"{out['message']}\n\n{_clear_disclosure_clause()}",
        "intent_data": {**(out.get("intent_data") or {}), "reminder_clear_disclosure": True},
    }


def _due_words(due: str) -> str:
    return f" (due {due})" if due else ""


def counted_clear_verb_question(title: str, overdue: int, noun: str, due: str = "") -> str:
    """The verb question for several overdue copies on one day: the lead names the
    count and the day (CXO, mails 01MAAF1NDWW0M91YK5Y048PEED and
    01MAAM8P8SWW9XHK3QRVNF8CJG), then the ratified sentence, unchanged."""
    from services.intent_service.clear_todos import _CLEAR_VERB_LITERAL
    from services.intent_service.reminder_clear import variant_one_question
    from services.intent_service.reminder_copy import noun_plural

    lead = (
        f'You want to clear one of your {overdue} overdue "{markdown_literal(title)}" '
        f"{noun_plural(noun)}{_due_words(due)}."
    )
    # Issue 2830 (CXO 01MANTYZHW0HA85AWDFG1VM36T): the sentence says the lead's noun.
    return f"{lead} {variant_one_question(_CLEAR_VERB_LITERAL, noun)}"


def dated_clear_verb_question(title: str, noun: str, due: str) -> str:
    """The verb question over ONE overdue copy of a grouped line: clear's one-item
    lead with the copy's date after the title (CXO, mail 01MAAM8P8SWW9XHK3QRVNF8CJG:
    the person cannot otherwise tell which copy), then the ratified sentence."""
    from services.intent_service.clear_todos import _CLEAR_VERB_LITERAL
    from services.intent_service.reminder_clear import variant_one_question
    from services.intent_service.reminder_copy import noun_word

    lead = f'You want to clear the {noun_word(noun)} "{markdown_literal(title)}"{_due_words(due)}.'
    # Issue 2830 (CXO 01MANTYZHW0HA85AWDFG1VM36T): the sentence says the lead's noun.
    return f"{lead} {variant_one_question(_CLEAR_VERB_LITERAL, noun)}"


def arm_clear_verb_question(
    todo_id: str,
    title: str,
    original_message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
    question: Optional[str] = None,
) -> Dict[str, Any]:
    """Clear's verb question over exactly ONE copy's id, armed as ``_clear_bound``
    arms it (same record, same resolver marker)."""
    from services.intent_service.clear_todos import (
        _CLEAR_VERB_LITERAL,
        CLEAR_TODOS_RESOLVER_MARKER,
        _clear_variant_one_with_set,
    )
    from services.intent_service.delete_todo_pick import CLARIFY_DELETE_PICK_WORKFLOW
    from services.intent_service.reminder_clear import _verb_question_offer
    from services.intent_service.reminder_copy import copy_noun

    asked = question or _clear_variant_one_with_set([title], [], copy_noun(original_message))
    offer = _verb_question_offer(
        user_id,
        _CLEAR_VERB_LITERAL,
        "reminder",
        [str(todo_id)],
        [title],
        original_message,
        question=asked,
    )
    offer["pending_action"][CLEAR_TODOS_RESOLVER_MARKER] = True
    intent_service.workflow_offer_service.set_pending_offer(session_id, offer, user_id=user_id)
    logger.info("clear_overdue_copy_verb_question", session_id=session_id)
    return {
        "message": asked,
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_DELETE_PICK_WORKFLOW,
            "verb_disambiguation_pending": True,
        },
        "requires_clarification": True,
    }


async def clear_copy_bound(
    todo_id: str,
    title: str,
    due: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    payload: Dict[str, Any],
    intent_service: Any,
    meaning: Optional[str] = None,
) -> Dict[str, Any]:
    """ONE copy, bound by id (the line's only overdue copy): clear's three branches
    on it."""
    from services.intent_service.delete_todo_pick import _arm_bound_delete
    from services.intent_service.overdue_copy_complete import complete_copy_now

    original_message = payload.get("original_message") or ""
    noun = payload.get("noun") or "todo"
    meaning = meaning or await stored_clear_meaning(user_id)
    if meaning == CLEAR_AS_COMPLETE:
        return with_clear_disclosure(
            await complete_copy_now(
                todo_id,
                title,
                due,
                session_id=session_id,
                user_id=user_id,
                payload=payload,
                intent_service=intent_service,
            )
        )
    if meaning == CLEAR_AS_DELETE:
        return await _arm_bound_delete(
            str(todo_id),
            title,
            noun,
            original_message,
            session_id,
            user_id,
            payload,
            intent_service,
            copies=1,
            due=due,
            clear_resolved=True,
        )
    from services.intent_service.reminder_copy import copy_noun

    return arm_clear_verb_question(
        todo_id,
        title,
        original_message,
        session_id=session_id,
        user_id=user_id,
        intent_service=intent_service,
        question=dated_clear_verb_question(title, copy_noun(original_message), due),
    )


def counted_clear_verb_question_reply(
    rows: List[Any],
    title: str,
    copy: str,
    original_message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
    due: str = "",
) -> Dict[str, Any]:
    """No stored meaning, several overdue copies on one day: the counted verb question
    over the FIRST overdue copy in list order, by id."""
    return arm_clear_verb_question(
        str(rows[0].id),
        title,
        original_message,
        session_id=session_id,
        user_id=user_id,
        intent_service=intent_service,
        question=counted_clear_verb_question(title, len(rows), copy, due),
    )
