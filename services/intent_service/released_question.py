"""Issue 2746 part 1: a question released by a second unresolved answer says so.

A pending question (a pick, the ordinal confirm, clear's verb question, the one-or-all
question) is released, by the no-loop rule, when the person's second answer in a row
resolves nothing. The handler returns ``None`` and the message is routed fresh, as
before. Until this module that release was silent, and the fresh turn's reply could read
as if the question were still open (served sightings, beta, 2026-12-20).

Arch's mechanism (mail 01MAB3Y0PWM4JQH5KZDFK2J6R0, 01MAB5C8W2WWF34AA3EZZ4C7WS):

- the release is code's fact, so code says it: ONE line, the same for every released
  question (CXO's words, mail 01MAB4J49X742JB25CXJMGRFY1), put in front of the fresh
  turn's reply as its own paragraph;
- the message is still routed fresh: what it means is the router's (ADR-080);
- only this kind of release. A command that claims the turn, and a decline (which has
  its own line), say nothing here;
- the line fails toward silence. "Nothing has been changed" after a write is the one
  wrong outcome, so it is said only when the turn is POSITIVELY known not to have
  written: nothing is armed at the end of the turn, and either the action the turn
  reports is a registered rail op whose effect is READ, or the conversational floor
  wrote the reply (the floor cannot write). An unregistered action off the floor, an
  execution category, anything armed, the floor-category write mark, anything
  unknown: no line.

The mark (HOST's line): the fact only. No kind, no titles, no ids. It lives for one
turn in a context variable, so it is the turn's own and is cleared when read.
"""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any, Optional

import structlog

logger = structlog.get_logger(__name__)

# CXO, verbatim (mail 01MAB4J49X742JB25CXJMGRFY1). A drifted word is a bug.
RELEASE_LINE = "I've let that question go. Nothing has been changed."

_released_this_turn: ContextVar[bool] = ContextVar("released_question_this_turn", default=False)


def note_released() -> None:
    """Called by a handler at the moment it releases its question on a second
    unresolved answer, just before it returns ``None``."""
    _released_this_turn.set(True)


def released_this_turn() -> bool:
    """Read the turn's mark WITHOUT clearing it. ``apply_release_line`` takes it at the
    end of the turn; the floor only looks."""
    return _released_this_turn.get()


def armed_turn(pending_offer: Any, dropped_for_principal: bool) -> bool:
    """Issue 2746, Arch's option E: what the live router consult is told about this
    turn's pending question. The consult stands down on a turn that popped a pending
    question, so that it does not read an answer as a new ask. Once a handler has
    released that question there is none left to answer, and the message is routed like
    any other. An offer dropped because it belonged to someone else still stands down."""
    if dropped_for_principal:
        return True
    return pending_offer is not None and not released_this_turn()


def _router_asked_for_nothing() -> bool:
    """Did the live router answer this turn's message "none" at or above its dispatch
    threshold? Read from the turn's own routing record (a peek, never a take), as
    ``inversion_live.router_none_stands`` reads it. No record, a routed turn, any other
    answer, a sub-threshold answer, or an error: False."""
    try:
        from services.intent_service.inversion_live import (
            live_min_confidence,
            peek_live_route_provenance,
        )

        record = peek_live_route_provenance()
        if record is None or record.routed_live or record.reason != "router_none":
            return False
        return record.confidence is not None and record.confidence >= live_min_confidence()
    except Exception as e:  # silent-ok: logged; the floor answers as it would have
        logger.warning("released_question_router_read_failed", error=type(e).__name__)
        return False


def released_turn_tail(session_id: Optional[str] = None) -> Optional[str]:
    """Issue 2746 part 2 (Arch's ruling, mail 01MABEFYATVTJGAD5MRDKXB8G4; CXO's words,
    mail 01MABEHC2A8CG5CX4Q98GWS072). Called once by the floor before it does anything.

    A turn that released a question AND whose message the router answered "none" asks
    for nothing: the router decided that (ADR-080), and the question being closed is
    code's fact. So code ends the turn and the floor model is not called, which is the
    one sure way it cannot ask the closed question again or promise to carry it out
    (measured 2026-12-20: with a fact in its context it still did both). Returns the
    sentence that follows the release line, or None when the floor should answer: no
    release this turn, or the router gave any other answer (the message may be a real
    request, and is routed fresh as part 1 ruled).

    The sentence is the one already ruled for a rewritten confirm (issue 2729), so
    there is no new voice. ``apply_release_line`` puts the release line in front of it
    as it does for any floor reply. Reads no word of the message. Never raises."""
    if not released_this_turn() or not _router_asked_for_nothing():
        return None
    from services.intent_service.unarmed_offer import CONFIRM_REWRITE_PLAIN

    logger.info("released_turn_ended_in_code", session_id=session_id)
    return CONFIRM_REWRITE_PLAIN


# Issue 2746 part 2 (Arch, mail 01MAB3Y0PWM4JQH5KZDFK2J6R0, point 2): when the released
# message reaches the conversational floor, the floor's context carries one code-written
# fact: the question was released and is not open. Served 2026-12-20 on beta: after the
# line "I've let that question go", the floor wrote the closed question again ("Pick a
# number ... and I'll delete it."; "Mark it done, or delete it - which do you want?").
# Model input, measured under rule 7 before it landed.
RELEASED_FACT_KEY = "question_released_this_turn"
# CXO's third wording, whole (mail 01MABGPASVE1QY69PEFRVS2M7W). A change to it is CXO's.
RELEASED_FACT = (
    "- The question above was closed. Do not mention it, do not restate its choices, do "
    "not offer another way to answer it (by position, by number or by name), and do not "
    "offer to carry it out. Answer only what the person's latest message asks. If it "
    "does not ask for anything you can answer, say you are not sure what they mean, and "
    "stop there. Do not end with a question or an offer."
)


def with_released_fact(ctx: Any) -> Any:
    """Called once by the floor before it writes its prompt. Returns ``ctx`` with the
    fact added to a COPY of its domain context when this turn released a question.
    Reads the turn's mark only; reads no word of the message. Never raises."""
    import dataclasses

    try:
        if not released_this_turn():
            return ctx
        domain = getattr(ctx, "domain_context", None)
        merged = {**(domain if isinstance(domain, dict) else {}), RELEASED_FACT_KEY: True}
        logger.info("released_question_fact_attached", session_id=getattr(ctx, "session_id", None))
        return dataclasses.replace(ctx, domain_context=merged)
    except Exception as e:  # silent-ok: logged; the floor answers without the fact
        logger.warning("released_question_fact_failed", error=type(e).__name__)
        return ctx


def take_released() -> bool:
    """Read the turn's mark and clear it."""
    released = _released_this_turn.get()
    if released:
        _released_this_turn.set(False)
    return released


def _known_read(intent_data: Any) -> bool:
    """Is the turn positively known not to have written? See the module docstring.
    A registered rail op answers by its declared effect, whatever else is true. An
    action the rail does not know is a read only when the conversational floor wrote
    the reply (``floor_hit``, set by the floor's own return and by nothing else)."""
    from services.intent_service.floor_write_ask import FLOOR_WRITE_MARK_KEY
    from services.intent_service.workflow_dispatcher import get_action_workflows, normalize_action
    from services.shared_types import EffectClass

    data = intent_data if isinstance(intent_data, dict) else {}
    if str(data.get("category") or "").lower() == "execution":
        return False
    if data.get(FLOOR_WRITE_MARK_KEY):  # the rail's own flag on a marked turn's result
        return False
    entry = get_action_workflows().get(normalize_action(str(data.get("action") or "")))
    if entry is not None:
        return entry.effect is EffectClass.READ
    return data.get("floor_hit") is True


def _something_armed(
    intent_service: Any, session_id: Optional[str], user_id: Optional[str]
) -> bool:
    """Is a question or offer open at the end of the turn? Both one-slot arm stores are
    read (the pending-offer store and the ``last_offer`` rail), and a turn carrying the
    floor-category write mark counts as armed. Unknown reads as armed: silence.

    The write mark of THIS turn is read by the caller (``take_marked_this_turn``): the
    in-flight turn's record holds an intent only on the floor path, so the read of
    ``turns[-1].intent`` here is the second check, not the first."""
    from services.intent_service.conversation_context import get_or_create_context
    from services.intent_service.floor_write_ask import is_floor_category_write

    offers = getattr(intent_service, "workflow_offer_service", None)
    if offers is None or not session_id:
        return True
    if offers.peek_pending_offer(session_id, user_id=user_id) is not None:
        return True
    context = get_or_create_context(session_id, user_id=user_id)
    if context.last_offer is not None:
        return True
    return bool(context.turns) and is_floor_category_write(context.turns[-1].intent)


def apply_release_line(
    intent_service: Any, result: Any, session_id: Optional[str], user_id: Optional[str]
) -> None:
    """Called once a turn by ``IntentService.process_intent``, on a turn that has a reply
    and before that reply is stored, so history holds what the person saw. Puts the
    release line in front of the reply when this turn released a question and is known
    to be a read with nothing armed. Always clears both marks. Never raises."""
    from services.intent_service.floor_write_ask import take_marked_this_turn

    write_marked = take_marked_this_turn()  # cleared every turn, released or not
    if not take_released():
        return
    try:
        data = getattr(result, "intent_data", None)
        say = (
            not write_marked
            and _known_read(data)
            and not _something_armed(intent_service, session_id, user_id)
        )
    except Exception as e:  # silent-ok: logged; the reply goes out without the line
        logger.warning("released_question_line_failed", error=type(e).__name__)
        return
    if not say:
        logger.info("released_question_line_not_said", session_id=session_id)
        return
    logger.info("released_question_line_said", session_id=session_id)
    result.message = f"{RELEASE_LINE}\n\n{result.message}"
