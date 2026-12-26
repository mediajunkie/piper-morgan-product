"""Issue 2735: an ordinal answer to a GROUPED delete confirm binds one copy in code.

The grouped confirm asks ``Delete one of your 4 "call mom" to-dos? (yes/no)``. Before
this module, an answer that was neither yes nor no ("the first one") released the
confirm (every turn clears the pending offer at the top of ``process_intent`` and no
branch kept this one), and the conversational floor's model wrote the next turn:
``Delete the first "call mom" (overdue, due 2026-12-19)?``, a question with nothing
behind it (served 2026-12-20; issue 2737 is the seam's side of that).

CXO's ruling (mail 01MAA9VSVH18EMYEQTQNN0FZSP): the ordinal names a copy of the group
by list order; code asks the ordinary one-row confirm for that copy. An ordinal past
the group's size asks the group's confirm again. The model never writes that turn.

Issue 2807: the ruling's date words for a group whose copies differ in due date are
removed. Since issue 2794 a line's copies share one due day; when the recorded copies
no longer do (the person's zone changed since the list), the reply is the list-changed
one (``line_day_check``) and no copy is armed.

Arch's conditions (mail 01MAAABJQNM13D4DKSHC3T3HN7):
(a) the ordinal resolves inside the group by list order and the row is re-read by id
    before the one-row confirm is armed (``_arm_bound_delete`` does the re-read);
(b) an ordinal past the size re-asks the group confirm and arms nothing new: the SAME
    record is stored back;
(c) the release stays for every answer this branch does not bind: it returns None and
    the turn goes on exactly as before;
(d) a record stored before the change carries no ``copy_ids`` and binds nothing here.

Plain word tests on the answer; the position itself is read by the shared
``reminder_clear._ordinal_index``. No new pattern.
"""

from typing import Any, Dict, List, Optional

import structlog

from services.intent_service.destructive_confirm import DESTRUCTIVE_CONFIRM_KIND
from services.intent_service.overdue_copy_complete import COMPLETE_COPY_KIND
from services.intent_service.overdue_line_offer import OVERDUE_LINE_OFFER_KIND
from services.intent_service.released_question import (
    note_read_claimed,
    note_released,
    read_claimed_this_turn,
)
from services.intent_service.todo_line_pick import GROUP_LINE_KIND

logger = structlog.get_logger(__name__)

# The pending kinds whose answer turn the chat module sends here, in one branch (the
# module is at its line ceiling, issue 2580): the one-or-all question of a grouped
# list line (todo_line_pick's own handler, unchanged) and the destructive confirm.
# Issue 2808: and the offer of the overdue same-titled line.
GROUP_ANSWER_KINDS = frozenset(
    {GROUP_LINE_KIND, DESTRUCTIVE_CONFIRM_KIND, COMPLETE_COPY_KIND, OVERDUE_LINE_OFFER_KIND}
)


async def handle_group_answer_turn(
    pending_offer: Dict[str, Any],
    message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """One entry for the two kinds above. Each handler returns None to fall through,
    so yes, no and every unbound answer go on exactly as before this branch."""
    kind = (pending_offer.get("pending_action") or {}).get("kind")
    if kind == GROUP_LINE_KIND:
        from services.intent_service import todo_line_pick

        return await todo_line_pick.handle_todo_group_line_turn(
            pending_offer,
            message,
            session_id=session_id,
            user_id=user_id,
            intent_service=intent_service,
        )
    if kind == COMPLETE_COPY_KIND:
        from services.intent_service import overdue_copy_complete

        return await overdue_copy_complete.handle_complete_copy_confirm_turn(
            pending_offer,
            message,
            session_id=session_id,
            user_id=user_id,
            intent_service=intent_service,
        )
    if kind == OVERDUE_LINE_OFFER_KIND:
        from services.intent_service import overdue_line_offer

        return await overdue_line_offer.handle_overdue_line_offer_turn(
            pending_offer,
            message,
            session_id=session_id,
            user_id=user_id,
            intent_service=intent_service,
        )
    return await handle_grouped_confirm_ordinal_turn(
        pending_offer,
        message,
        session_id=session_id,
        user_id=user_id,
        intent_service=intent_service,
    )


async def _mark_a_read_that_takes_the_turn(
    pending_offer: Dict[str, Any],
    message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> None:
    """Issue 2757 (Arch 01MACSTNBXS8ES0HTPJEDX462Z). A grouped delete confirm is
    dropped by any answer that is not yes, no, a question about state or an ordinal:
    the pending offer was cleared at the top of the turn and no branch stores it back.
    No router was asked, so a READ in that answer ("show my to-dos") was written by
    the conversation model, because the live consult stands down on a turn that
    popped a question.

    Here the same reads-only check the four question handlers make is made for that
    dropped answer. A registered READ marks the turn (issue 2755's mechanism) and the
    live consult then dispatches it, and the reply starts with the release line (CXO).
    Nothing else changes: the confirm is still dropped, nothing is stored, and a write
    the router names is not marked.

    The router is not asked for an answer the acceptance seam reads as yes, no or a
    question about state, nor for one the pre-classifier claims."""
    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )
    from services.shared_types import EffectClass

    axes = declared_axes_for_workflow(pending_offer.get("workflow_type"))
    verdict = evaluate_acceptance(
        message,
        effect=axes[0] if axes else EffectClass.DESTRUCTIVE,
        outwardness=axes[1] if axes else None,
        armed_question=pending_offer.get("question"),
    )
    if verdict in (
        AcceptanceVerdict.ACCEPT,
        AcceptanceVerdict.DECLINE,
        AcceptanceVerdict.STATE_QUESTION,
    ):
        return
    from services.intent_service.pre_classifier import PreClassifier

    if PreClassifier.pre_classify(message) is not None:
        return
    from services.intent_service.inversion_live import (
        read_op_claims_turn,
        registry_category_for,
    )

    read_op = await read_op_claims_turn(
        message,
        session_id=session_id,
        user_id=user_id,
        intent_service=intent_service,
        carrier_category=registry_category_for("delete_todo"),
    )
    if read_op is not None:
        logger.info("grouped_confirm_command_released", claimed_action=read_op)
        note_read_claimed(read_op)  # issue 2757
        if read_claimed_this_turn():
            # CXO (mail 01MAD1CT94ZX875GW0ADBHREAZ): a destructive yes/no closed by a
            # read says so, so a later bare "yes" is not read as answering it. Arch's
            # mechanism (mail 01MAD22N5C47SMQKZFYC4AWSYC): the release mark beside the
            # READ mark, on this question only, so ``apply_release_line`` says the
            # line it already says. A write leaves the READ mark unset: no release.
            note_released()


# Set on the re-stored record after one past-size ordinal (the no-loop release).
PAST_GROUP_REASKED_KEY = "ordinal_past_group_reasked"
# Words that may stand beside the one position word in an ordinal-only answer.
_FILLER_WORDS = frozenset({"the", "one", "copy", "please", "of", "them", "those", "just"})
# Larger than any group, so an out-of-range position still reads as a position.
_ANY_SIZE = 10**6


def ordinal_only_position(message: str) -> Optional[int]:
    """The 0-based position an ordinal-only answer names, ``-1`` for "last", or None
    when the answer is anything else ("the first one", "second", "#2", "the last one"
    are ordinal-only; "delete the first one", "the first two", "yes", "the overdue
    one" are not)."""
    from services.intent_service.reminder_clear import _ordinal_index

    words = [w.strip(".,!?;:\"'“”‘’()").lower() for w in (message or "").split()]
    words = [w for w in words if w and w not in _FILLER_WORDS]
    if len(words) != 1:
        return None
    word = words[0]
    if word == "last":
        return -1
    return _ordinal_index(word, _ANY_SIZE)


def _armed_from_clear(pending_offer: Dict[str, Any]) -> bool:
    """Issue 2740: the grouped confirm was armed from a clear pick, so the one-row
    confirm an ordinal answer arms carries the same marker."""
    from services.intent_service.reminder_clear import CLEAR_FAMILY_RESOLVED_KEY

    intent = (pending_offer.get("pending_action") or {}).get("intent")
    context = (
        intent.get("context") if isinstance(intent, dict) else getattr(intent, "context", None)
    )
    return bool((context or {}).get(CLEAR_FAMILY_RESOLVED_KEY))


def _resolved_record(pending_offer: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    from services.intent_service.destructive_confirm import (
        DESTRUCTIVE_CONFIRM_KIND,
        RESOLVED_TODO_CONTEXT_KEY,
    )

    payload = pending_offer.get("pending_action") or {}
    if payload.get("kind") != DESTRUCTIVE_CONFIRM_KIND or payload.get("action") != "delete_todo":
        return None
    intent = payload.get("intent")
    context = (
        intent.get("context") if isinstance(intent, dict) else getattr(intent, "context", None)
    )
    resolved = (context or {}).get(RESOLVED_TODO_CONTEXT_KEY)
    return resolved if isinstance(resolved, dict) else None


def _original_message(pending_offer: Dict[str, Any]) -> str:
    intent = (pending_offer.get("pending_action") or {}).get("intent")
    if isinstance(intent, dict):
        return str(intent.get("original_message") or "")
    return str(getattr(intent, "original_message", "") or "")


async def _copies_still_one_day(
    copy_ids: List[str], user_id: Any, noun: str, intent_service: Any
) -> bool:
    """Issue 2807: do the group's open copies still fall on one due day in the zone in
    force this turn (``line_day_check.copies_share_one_day``)? A failed read answers
    True: the bind is by id and the confirm is still the right row.

    Before 2807 a group whose copies differed in due date got the date in the one-row
    confirm. Since issue 2794 a line is one title and one due day, so that cannot be
    shown; copies that differ now mean the list changed since it was shown."""
    from uuid import UUID

    from services.intent_service.line_day_check import copies_share_one_day
    from services.intent_service.reminder_clear import answer_day

    try:
        todos = await intent_service.todo_handlers.todo_service.list_todos(
            user_id=UUID(str(user_id)), include_completed=False
        )
    except Exception as e:  # silent-ok: logged; the check is skipped, the bind is by id
        logger.warning("grouped_confirm_ordinal_due_read_failed", error_type=type(e).__name__)
        return True
    _today, zone = await answer_day(user_id, noun)
    by_id = {str(t.id): t for t in todos or []}
    return copies_share_one_day([by_id[i] for i in copy_ids if i in by_id], zone)


async def _stored_line_due_still_true(
    stored: str, copy_ids: List[str], user_id: Any, noun: str, intent_service: Any
) -> bool:
    """Issue 2807 (CXO, mail 01MASE8X0V35HA8X0P9F5P2TCT): the group's confirm stores its
    date words (``line_due``, said when another line shares the title) in its question.
    Before that question is said again, are those words still the line's day this turn,
    by the rule that wrote them (``todo_handlers.shared_title_due``)? Rows that cannot
    be read: False, so stored words are never repeated unchecked."""
    from services.intent_service.line_day_check import line_day_now
    from services.intent_service.reminder_copy import due_short

    now = await line_day_now(copy_ids, user_id, noun, intent_service)
    if now is None:
        return False
    day, shared, today = now
    fresh = (
        due_short(day, today.year if today is not None else None)
        if day is not None and shared
        else ""
    )
    return fresh == stored


async def handle_grouped_confirm_ordinal_turn(
    pending_offer: Dict[str, Any],
    message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """An ordinal-only answer to a grouped delete confirm: the one-row confirm for
    that copy, or the group's confirm again when the position is past the group.
    None for anything else (the caller's turn goes on as before)."""
    from services.intent_service.delete_todo_pick import _arm_bound_delete
    from services.intent_service.destructive_confirm import GROUP_COPY_IDS_KEY

    resolved = _resolved_record(pending_offer)
    if resolved is None:
        return None
    copy_ids = [str(i) for i in (resolved.get(GROUP_COPY_IDS_KEY) or [])]
    if len(copy_ids) < 2:
        return None  # Arch (d): a record without the ids binds nothing by ordinal
    position = ordinal_only_position(message)
    if position is None:
        # Issue 2757: a READ in the dropped answer is marked for the live consult.
        await _mark_a_read_that_takes_the_turn(
            pending_offer, message, session_id, user_id, intent_service
        )
        return None  # Arch (c): the release stays
    if position == -1:
        position = len(copy_ids) - 1
    intent_data = {
        "category": "execution",
        "action": "delete_todo",
        "grouped_confirm_ordinal": True,
    }
    if position >= len(copy_ids):
        # CXO / Arch (b): past the group's size. The same record, the same question.
        # Arch (01MAAF66KM8SAZ2TJTPA73W2M8): it is an unresolved answer under the
        # no-loop release. The record goes back marked; a second past-size answer in
        # a row returns None and the confirm releases, as on every other pick.
        action = dict(pending_offer.get("pending_action") or {})
        stored_due = str(resolved.get("line_due") or "")
        past_noun = "reminder" if resolved.get("noun") == "reminder" else "todo"
        if stored_due and not await _stored_line_due_still_true(
            stored_due, copy_ids, user_id or action.get("user_id"), past_noun, intent_service
        ):
            # The question about to be said again names a day the line is no longer
            # on (the person's zone changed). The list as it stands instead.
            from services.intent_service.line_day_check import list_changed_reply

            logger.info("grouped_confirm_ordinal_stored_day_stale", session_id=session_id)
            return await list_changed_reply(
                "delete",
                past_noun,
                _original_message(pending_offer),
                session_id=session_id,
                user_id=user_id,
                principal=action.get("user_id"),
                intent_service=intent_service,
                action="delete_todo",
            )
        if action.get(PAST_GROUP_REASKED_KEY):
            logger.info("grouped_confirm_ordinal_release_after_reask", session_id=session_id)
            note_released()  # issue 2746
            return None
        action[PAST_GROUP_REASKED_KEY] = True
        intent_service.workflow_offer_service.set_pending_offer(
            session_id, {**pending_offer, "pending_action": action}, user_id=user_id
        )
        logger.info(
            "grouped_confirm_ordinal_past_group", session_id=session_id, copies=len(copy_ids)
        )
        return {
            "message": str(pending_offer.get("question") or ""),
            "intent_data": {**intent_data, "past_group": True},
            "requires_clarification": True,
        }
    payload = pending_offer.get("pending_action") or {}
    principal = user_id or payload.get("user_id")
    noun = "reminder" if resolved.get("noun") == "reminder" else "todo"
    target_id = copy_ids[position]
    if not await _copies_still_one_day(copy_ids, principal, noun, intent_service):
        # Issue 2807 (Arch): the list-changed reply; nothing is armed on a copy.
        from services.intent_service.line_day_check import list_changed_reply

        logger.info("grouped_confirm_ordinal_line_day_changed", session_id=session_id)
        return await list_changed_reply(
            "delete",
            noun,
            _original_message(pending_offer),
            session_id=session_id,
            user_id=user_id,
            principal=payload.get("user_id"),
            intent_service=intent_service,
            action="delete_todo",
        )
    logger.info(
        "grouped_confirm_ordinal_bound",
        session_id=session_id,
        position=position + 1,
        copies=len(copy_ids),
    )
    return await _arm_bound_delete(
        target_id,
        str(resolved.get("text") or ""),
        noun,
        _original_message(pending_offer),
        session_id,
        user_id,
        {"user_id": payload.get("user_id")},
        intent_service,
        copies=1,
        clear_resolved=_armed_from_clear(pending_offer),
    )
