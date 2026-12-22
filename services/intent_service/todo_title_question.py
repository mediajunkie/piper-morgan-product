"""Issue 2773: a create with no title asks what the to-do should say.

``create a to-do for tomorrow`` names a date and no title. Before this module the create
path fell to the regex extractor, which stored a to-do titled ``for tomorrow``. Arch's
rule (mail 01MADV1RT4ZEZTFJMM3Q7YBE3K; step 1, mail 01MAFFJAEJ94KWT4D9YWB77WST): when
the turn carries the router's arguments and they hold no title, ask, write nothing,
keep the router's date, and never fall back to the regex. Code reads only whether the
router gave a title; it decides no meaning.

The question is its own ``pending_action`` kind, built on the reminder task question's
pattern (``todo_handlers.handle_reminder_task_turn``):

- the record holds the date words the router named, already checked against the
  message and already known to read as a date. They are applied only to the title the
  person then gives, never to a create from any other message;
- ``never mind`` and ``no`` decline through the record's ``decline_message``;
- whether the answer is a title or a new request is meaning, so the shared armed-turn
  consult decides (ADR-080): a named operation releases the question and the message
  routes on, where issue 2771's read at the drop reuses the consult's reading;
- the workflow is registered WRITE, so a list asked for at the drop opens with the
  release line.

CXO's words, verbatim (mails 01MADVJ65JNZDSWTKB94WMAT7F, 01MAFFFDF075EXY4ECFFGTAWW2
and, for the ask, the re-ask and the unread date, 01MAFT78N68KYRB8DPMFEJ0KGS). A
drifted word is a bug.

Scope: the router's road only. A create that reaches the handler with no router
arguments is unchanged here (step 2 of the issue).
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import structlog

logger = structlog.get_logger(__name__)

TODO_TITLE_QUESTION_KIND = "todo_title_question"
CLARIFY_TODO_TITLE_WORKFLOW = "clarify_todo_title"
#: The flag a result carries while the question is armed, so a soft offer cannot take
#: the one-slot store (the #1605 belt; listed in ``IntentService``'s clobber set).
PENDING_FLAG = "todo_title_question_pending"

#: The router names the date under different keys on a create with no title: measured
#: 2026-12-22 on ``create a to-do for tomorrow``, ``{"due": "tomorrow"}`` 6 of 6 on one
#: request and ``{"when": "tomorrow"}`` 6 of 6 on another. Key aliases, read in this
#: order under one guard; no key decides meaning.
DUE_WORD_KEYS = ("due", "when", "due_date")

TITLE_QUESTION = "What should the to-do say?"
TITLE_QUESTION_EXIT = "Say 'never mind' to leave it."
TITLE_DECLINE = "Okay — I haven't added a to-do. Nothing has been changed."
#: Said when the question cannot be kept open. A statement, not a question: nothing
#: is armed, so nothing may be asked (the unarmed-ask ratchet).
NOT_ARMED_LINE = (
    "I haven't added anything yet. Tell me what it should say in one message, "
    "for example: 'add to-do: call the dentist'."
)
_REASK_LEAD = "Nothing has been added yet."
_PRINCIPAL_MISMATCH_LINE = "Let's hold off on that — nothing has been saved."


def title_question(due_words: str = "", unread_words: str = "") -> str:
    """CXO's ask (mail 01MAFT78N68KYRB8DPMFEJ0KGS): the question, then the way out. A
    kept date sits between them in parentheses, in the router's words as given (no
    trimming). Date words that could not be read are quoted and said to be left off,
    never dropped in silence."""
    if due_words:
        middle = f" I'll keep the date ({due_words})."
    elif unread_words:
        middle = f" I couldn't read \"{unread_words}\" as a date, so I'll add it without one."
    else:
        middle = ""
    return f"{TITLE_QUESTION}{middle} {TITLE_QUESTION_EXIT}"


def build_todo_title_offer(
    due_words: str, user_id: Any, question: str, unread_words: str = ""
) -> Dict[str, Any]:
    """The pending-offer record. Strings only. ``due_words`` is "" when the router named
    no date, or named words that do not read as one; those words are then kept as
    ``unread_due_words`` so a re-ask says the same thing."""
    return {
        "workflow_type": CLARIFY_TODO_TITLE_WORKFLOW,
        "question": question,
        "pending_action": {
            "kind": TODO_TITLE_QUESTION_KIND,
            "action": "create_todo",
            "due_words": due_words,
            "unread_due_words": unread_words,
            "user_id": str(user_id) if user_id else None,
            "summary": "add a to-do",
        },
        "decline_message": TITLE_DECLINE,
    }


def router_gave_no_title(handlers: Any, intent: Any, original_message: str) -> bool:
    """True only on the router's road with no title among its arguments.

    False when the turn has no router arguments (the classifier's road, unchanged
    here), when a confirmed question already bound the title, and when the router gave
    any title at all, including one the honesty guard then refuses (that case keeps
    today's behaviour; it is not "no title")."""
    from services.intent_service.write_confirm_words import bound_write_values

    args = (getattr(intent, "context", None) or {}).get("inversion_args")
    if not isinstance(args, dict):
        return False
    if bound_write_values(intent, "create_todo").get("text"):
        return False
    for key in handlers.ROUTER_TODO_TEXT_KEYS:
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            return False
    for key in (handlers.ROUTER_TODO_ITEMS_KEY, "titles", handlers.ROUTER_TODO_TARGETS_KEY):
        if args.get(key):
            return False
    return True


def due_words_of(handlers: Any, intent: Any, original_message: str) -> Tuple[str, str]:
    """``(kept, unread)`` from the router's date words. Only words that are the person's
    own are considered (the word-set guard). ``kept``: the first that reads as a date.
    ``unread``: when none reads, the first that does not, so the ask can say so. The
    ask names a date only when one will be stored."""
    from services.intent_service.temporal_utils import read_kept_due_date

    args = (getattr(intent, "context", None) or {}).get("inversion_args")
    if not isinstance(args, dict):
        return "", ""
    unread = ""
    for key in DUE_WORD_KEYS:
        phrase = handlers._router_due_phrase(
            {handlers.ROUTER_TODO_DUE_KEY: args.get(key)}, original_message
        )
        if phrase and read_kept_due_date(phrase) is not None:
            return phrase, ""
        unread = unread or phrase
    return "", unread


def ask_for_title(
    intent_service: Any, intent: Any, session_id: Optional[str], user_id: Any
) -> Dict[str, Any]:
    """Ask and arm. Returns ``{"message", "intent_data"}``. Nothing is written. When the
    question cannot be kept open (no session or a store failure), the older line that
    asks for the whole request again is said, and no date is promised."""
    handlers = intent_service.todo_handlers
    original = intent.original_message or (intent.context or {}).get("original_message", "")
    due_words, unread_words = due_words_of(handlers, intent, original)
    question = title_question(due_words, unread_words)
    data: Dict[str, Any] = {
        "category": intent.category.value if intent.category else "execution",
        "action": "create_todo",
    }
    armed = False
    if session_id:
        try:
            intent_service.workflow_offer_service.set_pending_offer(
                session_id,
                build_todo_title_offer(due_words, user_id, question, unread_words),
                user_id=str(user_id) if user_id else None,
            )
            armed = True
        except Exception as e:  # silent-ok: logged; the reply says the older line, which is true
            logger.error("todo_title_question_arm_failed", error=type(e).__name__)
    logger.info(
        "todo_title_question_asked",
        armed=armed,
        has_date=bool(due_words),
        unread_date=bool(unread_words),
    )
    if not armed:
        return {"message": NOT_ARMED_LINE, "intent_data": data}
    data[PENDING_FLAG] = True
    return {"message": question, "intent_data": data, "requires_clarification": True}


def _reask(intent_service: Any, session_id: Any, user_id: Any, pending_offer: Dict) -> Dict:
    """The question again, re-armed as it was asked (the pop consumed it). When the
    store fails, the older line, which promises nothing."""
    data: Dict[str, Any] = {"category": "execution", "action": "create_todo"}
    try:
        intent_service.workflow_offer_service.set_pending_offer(
            session_id, pending_offer, user_id=user_id
        )
    except Exception as e:  # silent-ok: logged; the reply then promises nothing
        logger.error("todo_title_question_rearm_failed", error=type(e).__name__)
        return {"message": NOT_ARMED_LINE, "intent_data": data}
    data[PENDING_FLAG] = True
    question = pending_offer.get("question") or title_question()
    return {
        "message": f"{_REASK_LEAD} {question}",
        "intent_data": data,
        "requires_clarification": True,
    }


async def handle_todo_title_turn(
    pending_offer: Dict[str, Any],
    message: str,
    *,
    session_id: Optional[str],
    user_id: Any,
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """The answer turn. ``None`` lets the turn fall through: a decline is answered by
    the record's ``decline_message``, and a released message routes on."""
    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )
    from services.intent_service.armed_turn_consult import (
        ArmedReplyOutcome,
        classify_armed_reply,
    )
    from services.intent_service.destructive_confirm import detect_bare_exit

    payload = pending_offer.get("pending_action") or {}
    text = (message or "").strip()
    if not text:
        return None

    offer_user = payload.get("user_id")
    if offer_user and user_id and str(user_id) != str(offer_user):
        logger.warning("todo_title_question_principal_mismatch")
        return {
            "message": _PRINCIPAL_MISMATCH_LINE,
            "intent_data": {
                "category": "execution",
                "action": "create_todo",
                "principal_mismatch": True,
            },
        }

    if detect_bare_exit(text):
        return None
    axes = declared_axes_for_workflow(CLARIFY_TODO_TITLE_WORKFLOW)
    verdict = evaluate_acceptance(
        text,
        effect=axes[0] if axes else None,
        outwardness=axes[1] if axes else None,
        armed_question=pending_offer.get("question"),
    )
    if verdict is AcceptanceVerdict.DECLINE:
        return None
    if verdict is AcceptanceVerdict.STATE_QUESTION:
        logger.info("todo_title_question_state_question_falls_through", session_id=session_id)
        return None
    if verdict is AcceptanceVerdict.ACCEPT:
        # A bare "yes" names no title: ask again, never write.
        logger.info("todo_title_question_reasked", session_id=session_id, reason="accept")
        return _reask(intent_service, session_id, user_id, pending_offer)

    # Title or new request is meaning: the shared consult decides (ADR-080). No
    # answering operation is passed, so a restated create ("add a to-do to call mom")
    # releases and is read whole on its own road, with its own date.
    consult = await classify_armed_reply(
        text,
        user_id or offer_user,
        session_id=session_id,
        intent_service=intent_service,
    )
    if consult.outcome is ArmedReplyOutcome.RELEASE:
        logger.info(
            "todo_title_question_command_released",
            session_id=session_id,
            claimed_action=consult.operation,
            confidence=consult.confidence,
        )
        return None
    if consult.outcome is ArmedReplyOutcome.CONFIRM:
        logger.info("todo_title_question_reasked", session_id=session_id, reason="confirm")
        return _reask(intent_service, session_id, user_id, pending_offer)

    reply = await intent_service.todo_handlers.create_todo_titled(
        text,
        session_id,
        user_id,
        due_words=str(payload.get("due_words") or ""),
    )
    logger.info("todo_title_question_answered", session_id=session_id)
    return {"message": reply, "intent_data": {"category": "execution", "action": "create_todo"}}


async def run_clarify_todo_title_workflow(
    session_id: str,
    user_id: Any = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """Generic-accept landing (defense in depth; the handler above claims accepts
    itself): ask again and re-arm. Nothing is written here; the write happens only on
    an answered turn."""
    from services.intent.intent_service import IntentProcessingResult

    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != TODO_TITLE_QUESTION_KIND or intent_service is None:
        logger.error(
            "clarify_todo_title_missing_or_foreign_payload",
            kind=payload.get("kind"),
            has_intent_service=intent_service is not None,
        )
        return None
    due_words = str(payload.get("due_words") or "")
    unread_words = str(payload.get("unread_due_words") or "")
    offer = build_todo_title_offer(
        due_words, payload.get("user_id"), title_question(due_words, unread_words), unread_words
    )
    turn = _reask(intent_service, session_id, user_id, offer)
    return IntentProcessingResult(
        success=True,
        message=turn["message"],
        intent_data=turn["intent_data"],
        requires_clarification=turn.get("requires_clarification", False),
    )
