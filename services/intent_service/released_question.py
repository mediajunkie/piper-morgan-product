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
_ends_in_code: ContextVar[bool] = ContextVar("released_question_ends_in_code", default=False)
_read_claimed: ContextVar[bool] = ContextVar("open_question_read_claimed", default=False)
# Issue 2771: a handler already put this turn's message to the shared router read
# (``inversion_live.read_op_claims_turn``), or brought an operation the router named
# to ``note_read_claimed``. The read at the drop could only repeat that answer.
_router_read_asked: ContextVar[bool] = ContextVar("open_question_router_read_asked", default=False)
# Issue 2771 (Arch, mail 01MAFB47NRY622203PC22RJ40Z): the routing decision the armed-turn
# consult took for this turn's message, so the read at the drop reuses it and the router
# is not asked twice about one message.
_consult_reading: ContextVar[Any] = ContextVar("open_question_consult_reading", default=None)
# Issue 2786 (Arch, mail 01MAG4Y2FD1AS7Z4KYVPCY0X4N; HOST, mail
# 01MAG4S4C7619JCMMW0MB0YV88; CXO, mail 01MAG4Y583CSP5176WWA56X5SP). Two values for the
# road where a question that leads to a write is dropped and the conversation model
# writes the reply. The first is a fact noted at the drop and grants nothing. The second
# is the mark: set at ONE site (``note_floor_takes_turn``, called where the floor is
# about to write a reply) and only when the fact is there. It is not the READ mark and
# never sets it.
_write_question_dropped: ContextVar[bool] = ContextVar(
    "write_leading_question_dropped", default=False
)
_floor_took_drop: ContextVar[bool] = ContextVar("dropped_write_question_floor_turn", default=False)

# Issue 2770. CXO, verbatim (mail 01MADPJFAHAY1JZBBT2K5MK3GQ): said when the reminder
# "when?" question is released because the message was another operation. The first
# sentence is true on every such turn. The second is said only when the turn is known
# not to have written, by the same rule as the release line.
REMINDER_NOT_SAVED_SENTENCE = "I haven't saved that reminder."
REMINDER_NOT_SAVED_LINE = f"{REMINDER_NOT_SAVED_SENTENCE} Nothing has been changed."
_reminder_not_saved: ContextVar[bool] = ContextVar("reminder_time_not_saved", default=False)


def note_released() -> None:
    """Called by a handler at the moment it releases its question on a second
    unresolved answer, just before it returns ``None``."""
    _released_this_turn.set(True)


def note_ends_in_code() -> None:
    """Called beside ``note_released`` by a question whose released turn code always
    ends when the turn reaches the floor, whatever the router answered. Arch's ruling
    for the one-or-all question (mail 01MABGMVJQ000ZRXC8DWB506PP), on three measured
    wordings: told the question was closed, the floor model still offered another way
    to answer it (0 of 6 on 2026-12-21). A fact only, as the release mark is: no
    argument. A message the router routes to an operation never reaches the floor, so
    this ends nothing there."""
    _ends_in_code.set(True)


def note_read_claimed(operation: Optional[str]) -> None:
    """Issue 2755. Called by a handler when its own router read
    (``inversion_live.read_op_claims_turn``) takes the turn away from its open question,
    just before it returns ``None``. Until this mark the READ the router named was
    dropped: the live consult stood down because the turn had popped a question, and
    the conversation model wrote the reply ("show my to-dos" on an open pick got a
    model-written list of 5 of 29 rows, served on beta 2026-12-21).

    Arch's mechanism (mail 01MACNWP411RP20VD83BP4G9VJ): the turn is marked the way a
    release is, so the consult runs and what the router names goes through every
    normal gate. It is not a miss, so no release line is said and the turn is never
    ended in code.

    HOST's lines (mail 01MACPB1M46VE7G5P9BGW3Y08X): the mark is a boolean, and it is
    set only when the operation is a registered rail op whose effect is READ. The
    handlers' read can also release on a write from another family (#1920); that
    release is not marked and routes as it did. The name is looked up and not kept.
    Any failure leaves the turn unmarked, which is the behaviour before this change.

    Issue 2771: a caller that brings a router-named operation here has asked the
    router about this message, whichever read it used, so the read at the drop does
    not ask again (a write named by the reminder time question's consult stays
    unmarked and is read once)."""
    if operation:
        _router_read_asked.set(True)
    try:
        from services.intent_service.workflow_dispatcher import get_action_workflows
        from services.shared_types import EffectClass

        entry = get_action_workflows().get(str(operation or ""))
        if entry is not None and entry.effect is EffectClass.READ:
            _read_claimed.set(True)
    except Exception as e:  # silent-ok: logged; the turn routes as it did before 2755
        logger.warning("open_question_read_claim_mark_failed", error=type(e).__name__)


def note_router_read_asked() -> None:
    """Issue 2771. Called by ``inversion_live.read_op_claims_turn`` when it is about to
    ask the router. A fact only: no argument."""
    _router_read_asked.set(True)


def note_consult_reading(decision: Any) -> None:
    """Issue 2771. Called by ``armed_turn_consult.classify_armed_reply`` with the routing
    decision it just received. Kept for this turn only (cleared in ``take_released``).
    It grants nothing: the read at the drop passes it through the same gates as a
    fresh read (``inversion_live.read_op_named_by``)."""
    _consult_reading.set(decision)


def consult_reading_this_turn() -> Any:
    """The decision noted by ``note_consult_reading`` this turn, or ``None``."""
    return _consult_reading.get()


def router_read_asked_this_turn() -> bool:
    """Read WITHOUT clearing; ``take_released`` clears it with the other marks."""
    return _router_read_asked.get()


def _has_own_closing_line(pending_offer: Any) -> bool:
    """Does the dropped question already end the reply with its own "nothing happened"
    line? Asked of the older module itself (``dropped_confirm.dropped_confirm_note``:
    the two batch kinds by their titles, every one-item to-do or reminder write confirm
    by its stored ask), so there is no list of kinds here."""
    from services.intent_service.dropped_confirm import dropped_confirm_note

    return dropped_confirm_note(pending_offer) is not None


def note_dropped_question_released(workflow_type: Optional[str], pending_offer: Any = None) -> None:
    """Issue 2771. Called at the drop in ``process_intent``, just after
    ``note_read_claimed``, with the dropped question's ``workflow_type`` and the
    dropped record.

    One "nothing happened" sentence a reply (CXO, mail 01MAFHND24M29WWASMF5MHTP1M; Arch,
    mail 01MAFHN7SHDPR7AT8HN14S49X5): when the dropped question has its own closing line
    (``_has_own_closing_line``), the release mark is NOT set and that line stands alone.
    It names what was not done; the release line is for the kinds with no line of their
    own. The two lines share their condition, so no turn loses both: the older line is
    said when the turn ends with nothing armed (``dropped_confirm.live_turn_suffix``),
    and the release line is said only then too (``apply_release_line``). Measured before
    this rule, both were said on the two batch kinds, 12 of 12.

    Arch's mechanism (mail 01MADQZNYTZ55CZ2JK5KZB1F7K; option 1, mail
    01MADRQXS01QAFZ0G52V6YVY3G) for CXO's rule (mail 01MADQBFSQ1126C43HRB9RHC49): when
    a READ took the turn AND the dropped question's DECLARED effect is WRITE or
    DESTRUCTIVE, the release mark is set beside the READ mark, so
    ``apply_release_line`` says the line it already says. A person one "yes" from a
    change hears that it is off. A question whose declared effect is READ, or whose
    workflow is not registered, gets no line. One lookup from the registry, no list
    of kinds. Nothing is set unless the READ mark is: a write the router named is
    never marked. Any failure leaves the turn without the line."""
    if not _read_claimed.get():
        return
    try:
        if _has_own_closing_line(pending_offer):
            logger.info("released_question_line_left_to_dropped_confirm")
            return
        if _leads_to_a_write(workflow_type):
            _released_this_turn.set(True)
    except Exception as e:  # silent-ok: logged; the turn routes with no line
        logger.warning("dropped_question_release_mark_failed", error=type(e).__name__)


def _leads_to_a_write(workflow_type: Optional[str]) -> bool:
    """Does answering this question lead to a write? Issue 2786: the entry's declared
    ``answer_leads_to`` when it has one, else its declared ``effect``. One lookup from
    the registry, no list of kinds. An unregistered workflow: no."""
    from services.intent_service.workflow_dispatcher import get_registered_workflows
    from services.intent_service.workflow_entries import register_default_workflows
    from services.shared_types import EffectClass

    if not workflow_type:
        return False
    register_default_workflows()  # idempotent
    entry = get_registered_workflows().get(workflow_type)
    if entry is None:
        return False
    if entry.answer_writes_on == "yes":  # issue 2856: a yes/no confirm registered READ
        return True
    leads_to = entry.answer_leads_to if entry.answer_leads_to is not None else entry.effect
    return leads_to in (EffectClass.WRITE, EffectClass.DESTRUCTIVE)


def _answer_writes_on(workflow_type: Optional[str]) -> Optional[str]:
    """Issue 2856: the entry's declared ``answer_writes_on`` (``"yes"``, ``"choice"``),
    or None. One lookup from the registry, no list of kinds."""
    from services.intent_service.workflow_dispatcher import get_registered_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    if not workflow_type:
        return None
    register_default_workflows()  # idempotent
    entry = get_registered_workflows().get(workflow_type)
    return None if entry is None else entry.answer_writes_on


def _answer_can_write(workflow_type: Optional[str]) -> bool:
    """Issue 2856: can the answer turn write at all? Wider than ``_leads_to_a_write``:
    it also takes a question whose answer is a choice (a pick, a name, a time). Read
    by the restate rule only, never by the release line."""
    return _leads_to_a_write(workflow_type) or _answer_writes_on(workflow_type) is not None


def _note_yes_question_released(pending_offer: Any) -> None:
    """Issue 2856 (CXO 01MAT9D2C9ZHMYC3KAX7YQ0498). Called from ``read_at_drop`` only,
    when the question's own handler gave the turn to a READ. The release mark is set
    only for a question a bare "yes" answers with a write (``answer_writes_on="yes"``):
    a later "yes" said to something else would otherwise be a reply the person cannot
    make sense of. A pick, the one-or-all question and clear's verb question keep issue
    2755's rule: the list is the reply and nothing else is said. A record with its own
    closing line keeps that line alone (2771's rule). Never raises."""
    try:
        if _has_own_closing_line(pending_offer):
            return
        if _answer_writes_on((pending_offer or {}).get("workflow_type")) == "yes":
            _released_this_turn.set(True)
    except Exception as e:  # silent-ok: logged; the turn routes with no line
        logger.warning("yes_question_release_mark_failed", error=type(e).__name__)


def keep_for_state_question(
    workflow_type: Optional[str], pending_offer: Any, say: bool = True
) -> "tuple[bool, Optional[str]]":
    """Issue 2856 (Arch, mail 01MAT3X8XV4XTD3HNV6AP9JF7N). Called from the two places in
    ``IntentService.process_intent`` where a pending question met a message that reads
    as a question about state. Returns ``(keep, restate)``: whether the caller stores
    the question again, and the line the reply then ends with, if any.

    ``(False, None)``: released. A registered READ took this turn
    (``read_claimed_this_turn``): the question's own handler let it go, and a later
    layer does not overturn that. ``read_at_drop`` then says the release line when a
    bare "yes" would have written (``_note_yes_question_released``), and nothing for a
    pick (issue 2755).
    Also released when answering leads to a write and the record holds no rendered
    ask: a question that cannot be shown again is not kept (the confirm carrier's rule
    since issue 1739).

    ``(True, "Still pending: <the ask>")``: no read took the turn and the answer turn
    can write (``_answer_can_write``). The next "yes" then answers a question the
    person saw this turn.

    ``(True, None)``: kept with nothing said, as before this change. Answering leads to
    no write, or the caller passed ``say=False`` (the two standup asks, kept quiet by
    CXO's per-tier rule of 2026-09-10 until she says otherwise).

    Served on beta 2026-12-26 before this rule: an overdue-line offer was stored again
    under a calendar answer with nothing said, and a later "yes" completed the row.
    Any failure releases the question (Arch and HOST, 2026-12-26): keeping it quietly is
    the behaviour that let the stale "yes" write, and a released question costs the
    person at most asking again."""
    try:
        if _read_claimed.get():
            logger.info("state_question_pending_released", workflow_type=workflow_type)
            return False, None
        restate = None
        if say and _answer_can_write(workflow_type):
            ask = (pending_offer or {}).get("question")
            if not ask:
                logger.warning("state_question_no_stored_ask", workflow_type=workflow_type)
                return False, None
            restate = f"Still pending: {ask}"
        logger.info(
            "armed_offer_survives_state_question",
            workflow_type=workflow_type,
            restated=restate is not None,
        )
        return True, restate
    except Exception as e:  # silent-ok: logged; released, so a later yes writes nothing
        logger.warning("state_question_outcome_failed", error=type(e).__name__)
        return False, None


def _note_write_question_dropped(pending_offer: Any) -> None:
    """Issue 2786. Called from ``read_at_drop`` only: a fact about the drop, noted
    whatever then takes the turn. Not noted when the dropped record has its own closing
    line (2771's rule: that line stands alone) or leads to no write. Never raises."""
    try:
        if _has_own_closing_line(pending_offer):
            return
        if _leads_to_a_write((pending_offer or {}).get("workflow_type")):
            _write_question_dropped.set(True)
    except Exception as e:  # silent-ok: logged; the turn routes with no line
        logger.warning("write_question_drop_note_failed", error=type(e).__name__)


def note_floor_takes_turn() -> None:
    """Issue 2786. Called from ONE place: ``ConversationalFloor.respond``, where the
    conversation model is about to write a reply. When this turn dropped a question
    that leads to a write, the floor mark is set, so ``apply_release_line`` can open
    the reply with the release line ("thanks" on the clear verb question got a
    model-written promise to clear and no word that the question was off; measured
    6 of 6, issue 2750's run of 2026-12-22).

    The mark grants nothing and is read in one place. Being here does not prove the
    turn wrote nothing (a turn of several asks can call the floor for one of them).
    The gate is the reader's, not this site's: ``apply_release_line`` says the line
    only when the turn's own result is the floor's, the turn was one ask
    (``_several_asks``), no write mark is on it and nothing is armed. No argument."""
    if _write_question_dropped.get():
        _floor_took_drop.set(True)


def floor_took_drop_this_turn() -> bool:
    """Read the floor mark WITHOUT clearing it; ``take_released`` clears it."""
    return _floor_took_drop.get()


async def read_at_drop(
    intent_service: Any,
    message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    pending_offer: Any,
) -> None:
    """Issue 2771 (design record ``2771-one-router-read-where-a-question-is-dropped``;
    Arch, mail 01MADPW41B0B3BTST853JJR9C9). Called from ONE place: the drop in
    ``IntentService.process_intent``. By then accept and decline have returned and
    every handler has declined the turn, so the pending question is gone and the
    message routes on. Until this read the live consult stood down on such a turn, and
    a list asked for there was written by the conversation model (issue 2769's census:
    26 of 34 question kinds dropped with no mark).

    One reads-only router read (``inversion_live.read_op_claims_turn`` with no carrier
    category) marks the turn when the message is a registered READ. The consult then
    runs and dispatches through its own gates. Nothing is dispatched from here, and a
    write is never marked. A dropped question whose declared effect is WRITE or
    DESTRUCTIVE also sets the release mark (``note_dropped_question_released``).

    The caller skips this when the question was re-armed for a question about state,
    or link-repo's forward carries the turn. Skipped here when: the turn is already
    marked or released (``armed_turn``; an offer dropped for its principal never
    reaches the caller's block), a handler's own reads-only read already put the
    message to the router, or the pre-classifier claims the message. When the
    armed-turn consult (``classify_armed_reply``) already read the message this turn,
    its reading is reused through the same gates and the router is not asked again:
    one message, one reading (Arch, mail 01MAFB47NRY622203PC22RJ40Z). It lives in this module, not in the chat
    module, because that module is at its line ceiling (issue 2580).

    Logs the read's wall time and the operation it named. No message text. A failure
    is logged and leaves the turn as it was before this change."""
    if not armed_turn(pending_offer, False):
        if _read_claimed.get():
            _note_yes_question_released(pending_offer)  # issue 2856
        return
    _note_write_question_dropped(pending_offer)  # issue 2786: a fact, before any read
    try:
        import time

        from services.intent_service.inversion_live import read_op_claims_turn, read_op_named_by
        from services.intent_service.pre_classifier import PreClassifier

        consulted = consult_reading_this_turn()
        if consulted is None and router_read_asked_this_turn():
            return
        if PreClassifier.pre_classify(message) is not None:
            return
        started = time.monotonic()
        if consulted is not None:
            # The armed-turn consult already read this message this turn: its reading
            # goes through the same gates, and the router is not asked again.
            read_op = read_op_named_by(consulted, session_id=session_id)
        else:
            read_op = await read_op_claims_turn(
                message,
                session_id=session_id,
                user_id=user_id,
                intent_service=intent_service,
            )
        logger.info(
            "dropped_question_router_read",
            claimed_action=read_op,
            reused_consult_reading=consulted is not None,
            elapsed_ms=int((time.monotonic() - started) * 1000),
            session_id=session_id,
        )
        if read_op is not None:
            note_read_claimed(read_op)
            note_dropped_question_released(
                (pending_offer or {}).get("workflow_type"), pending_offer
            )
    except Exception as e:  # silent-ok: logged; the turn routes as it did before 2771
        logger.warning("dropped_question_router_read_failed", error=type(e).__name__)


def read_claimed_this_turn() -> bool:
    """Read the READ mark WITHOUT clearing it. Issue 2757: the grouped delete confirm
    looks at it to decide whether its closing is said (it calls ``note_released``
    beside the mark, and only then)."""
    return _read_claimed.get()


def released_this_turn() -> bool:
    """Read the turn's mark WITHOUT clearing it. ``apply_release_line`` takes it at the
    end of the turn; the floor only looks."""
    return _released_this_turn.get()


def armed_turn(pending_offer: Any, dropped_for_principal: bool) -> bool:
    """Issue 2746, Arch's option E: what the live router consult is told about this
    turn's pending question. The consult stands down on a turn that popped a pending
    question, so that it does not read an answer as a new ask. Once a handler has
    released that question there is none left to answer, and the message is routed like
    any other. An offer dropped because it belonged to someone else still stands down.

    Issue 2755: the same holds when the handler's own router read took the turn away
    from the question for a READ (``note_read_claimed``)."""
    if dropped_for_principal:
        return True
    if released_this_turn() or _read_claimed.get():
        return False
    return pending_offer is not None


def _router_asked_for_nothing() -> bool:
    """Did the live router name no operation for this turn's message? Read from the
    turn's own routing record (a peek, never a take), as
    ``inversion_live.router_none_stands`` reads it. True for "none" at or above the
    dispatch threshold, and for "clarify" at any confidence: a clarify is the router
    saying it cannot tell which operation is meant, so there is no threshold for it to
    clear. No record, a routed turn, a refusal, an error, an operation that was not
    dispatched, a sub-threshold "none": False."""
    try:
        from services.intent_service.inversion_live import (
            live_min_confidence,
            peek_live_route_provenance,
        )

        record = peek_live_route_provenance()
        if record is None or record.routed_live:
            return False
        if record.reason == "router_clarify":
            return True
        if record.reason != "router_none":
            return False
        return record.confidence is not None and record.confidence >= live_min_confidence()
    except Exception as e:  # silent-ok: logged; the floor answers as it would have
        logger.warning("released_question_router_read_failed", error=type(e).__name__)
        return False


def released_turn_tail(session_id: Optional[str] = None) -> Optional[str]:
    """Issue 2746 part 2 (Arch's ruling, mail 01MABEFYATVTJGAD5MRDKXB8G4; CXO's words,
    mail 01MABEHC2A8CG5CX4Q98GWS072). Called once by the floor before it does anything.

    A turn that released the one-or-all question ends here whatever the router said
    (``note_ends_in_code``). For every question: a turn that released it AND whose
    message the router answered "none" or "clarify" ends here too. "clarify" joined on
    2026-12-21 (Arch, mail 01MACN0K3S0V87K1EDRD6Z25PD; CXO, mail
    01MACMXG0W9GBMNJP110EYDH1M): on three measured runs the floor model, told the
    question was closed, still asked it again or offered another way to answer it
    (pick 1 of 6 clean, clear's verb question 0 of 6, one or all 0 of 6). A released
    turn the router answers "none" asks for nothing: the router decided that (ADR-080), and the question being closed is
    code's fact. So code ends the turn and the floor model is not called, which is the
    one sure way it cannot ask the closed question again or promise to carry it out
    (measured 2026-12-20: with a fact in its context it still did both). Returns the
    sentence that follows the release line, or None when the floor should answer: no
    release this turn, or the router named an operation that was not dispatched,
    refused, failed or was not asked. An operation the router names is dispatched
    before the floor is reached, so it never comes here.

    The sentence is the one already ruled for a rewritten confirm (issue 2729), so
    there is no new voice. ``apply_release_line`` puts the release line in front of it
    as it does for any floor reply. Reads no word of the message. Never raises."""
    if not released_this_turn():
        return None
    if not (_ends_in_code.get() or _router_asked_for_nothing()):
        return None
    from services.intent_service.unarmed_offer import CONFIRM_REWRITE_PLAIN

    logger.info("released_turn_ended_in_code", session_id=session_id)
    return CONFIRM_REWRITE_PLAIN


def note_reminder_not_saved() -> None:
    """Issue 2770. Called by the reminder time question when it releases a message the
    router read as another operation. A fact only: no argument."""
    _reminder_not_saved.set(True)


def take_reminder_not_saved() -> bool:
    """Read the turn's reminder-not-saved mark and clear it."""
    marked = _reminder_not_saved.get()
    if marked:
        _reminder_not_saved.set(False)
    return marked


def take_released() -> bool:
    """Read the turn's release mark and clear it, with the two marks beside it."""
    released = _released_this_turn.get()
    if released:
        _released_this_turn.set(False)
    if _ends_in_code.get():
        _ends_in_code.set(False)
    if _read_claimed.get():
        _read_claimed.set(False)
    if _router_read_asked.get():
        _router_read_asked.set(False)
    if _consult_reading.get() is not None:
        _consult_reading.set(None)
    if _write_question_dropped.get():
        _write_question_dropped.set(False)
    if _floor_took_drop.get():
        _floor_took_drop.set(False)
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


def _floor_wrote(intent_data: Any) -> bool:
    """Did the conversation model write this turn's reply? ``floor_hit`` is set by the
    floor's own return and by nothing else."""
    return isinstance(intent_data, dict) and intent_data.get("floor_hit") is True


def _several_asks(result: Any, intent_data: Any) -> bool:
    """Was this turn served as several asks? Issue 2786 (Arch's condition, mail
    01MAG9JE496HS2XY7H6CN3B649). Traced: the router's several-asks path builds its
    result's ``intent_data`` from its first part (or the part that armed), so a floor
    part that ran first would leave ``floor_hit`` on a turn where a later part wrote.
    That path marks its result ``multi_intent_inversion``; the orchestrated one sets
    ``multi_intent_orchestrated``; both list the other asks in ``secondary_intents``.
    Any of the three: the floor-road line is not said. Today the router's path stands
    down on a turn that popped a question, so this is not reached; it is here so the
    line never depends on that."""
    if isinstance(intent_data, dict) and intent_data.get("multi_intent_inversion"):
        return True
    if getattr(result, "multi_intent_orchestrated", False):
        return True
    return bool(getattr(result, "secondary_intents", None))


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
    not_saved = take_reminder_not_saved()  # issue 2770; cleared every turn
    floor_drop = _floor_took_drop.get()  # issue 2786; read before the marks are cleared
    released = take_released()
    if not (released or floor_drop) and not not_saved:
        return
    try:
        data = getattr(result, "intent_data", None)
        say = (
            not write_marked
            and _known_read(data)
            # Issue 2786: on the floor road the turn's own result must be the floor's,
            # and the turn must be one ask (a turn of several asks never says it).
            and (released or not_saved or (_floor_wrote(data) and not _several_asks(result, data)))
            and not _something_armed(intent_service, session_id, user_id)
        )
    except Exception as e:  # silent-ok: logged; the reply goes out without the line
        logger.warning("released_question_line_failed", error=type(e).__name__)
        if not_saved:  # the first sentence is true whatever the turn then did
            result.message = f"{REMINDER_NOT_SAVED_SENTENCE}\n\n{result.message}"
        return
    if not_saved:
        line = REMINDER_NOT_SAVED_LINE if say else REMINDER_NOT_SAVED_SENTENCE
        logger.info("reminder_not_saved_line_said", session_id=session_id, whole=say)
        result.message = f"{line}\n\n{result.message}"
        return
    if not say:
        logger.info("released_question_line_not_said", session_id=session_id)
        return
    logger.info("released_question_line_said", session_id=session_id)
    result.message = f"{RELEASE_LINE}\n\n{result.message}"
