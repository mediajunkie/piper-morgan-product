"""Issue 2808: "the overdue one" on a line with none overdue offers the overdue line.

Concept: a yes/no offer, bound to ids, of the other same-titled list line.

Since issue 2794 a to-do list shows same-titled to-dos on separate dated lines::

    3. review prs (×2)
    4. review prs (overdue, was due Mon, Dec 21)

``complete 3`` asks "Complete one, or both?" about line 3. Answered ``the overdue
one``, 2794's reply truthfully says neither of line 3's copies is overdue and asks
again, though the overdue "review prs" the person meant is line 4. This module adds
the offer after that sentence when EXACTLY ONE other open line of the title is overdue:
``Line 4 is the overdue one. Complete it? (yes/no)``.

Arch's shape (issue 2808; mail 01MASFVHSX6KZ5M3B8CDYP15WS), complete only:

- Piper asks first and never binds silently. The offer records the overdue line's open
  ids when it is asked; an answer acts only on those ids.
- Yes, when the offer was for ONE copy: that copy is completed by id (the offer was its
  confirm). Yes, when it was for several: the one-or-all question is armed over those
  ids. A yes never completes them all.
- The answer is checked as issue 2807's helper checks a line: copies that no longer
  share one due day get the list-changed reply and nothing is written.
- No: nothing is written, and the first line's one-or-all question is asked again over
  its recorded ids. Neither: the offer once more, then the release line.

CXO's words (mail 01MASG22QS9JRPX046JTAMFVQM), verbatim in the functions below. No date
word is stored: the line's number and day are worked out on the turn that says them
(CXO's condition on issue 2807). The line is named by its number only while the last
numbered list shown still has that line; otherwise by its date.

Logs carry no title and no id.
"""

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

import structlog

from services.intent_service.reminder_copy import markdown_literal

logger = structlog.get_logger(__name__)

OVERDUE_LINE_OFFER_KIND = "todo_overdue_line_offer"
OVERDUE_LINE_OFFER_WORKFLOW = "confirm_todo_overdue_line_offer"
OVERDUE_LINE_OFFER_PENDING_FLAG = "todo_overdue_line_offer_pending"

_ACTION = "complete_todo"


def _data(**extra: Any) -> Dict[str, Any]:
    return {"category": "execution", "action": _ACTION, **extra}


# --- CXO's words --------------------------------------------------------------------


def none_overdue_sentence(text: str, count: int, tag: str) -> str:
    """2794's sentence, kept first: it tells the person why their answer did not do
    what they said. ``Neither of the 2 "review prs" (no due date) is overdue.``"""
    lead = "Neither" if count == 2 else "None"
    return f'{lead} of the {count} "{markdown_literal(text)}" ({tag}) is overdue.'


def offer_question(line_number: Optional[int], copies: int, was_due: str) -> str:
    """The offer, without 2794's sentence. Four forms: on the shown list or off it, one
    copy or several."""
    if line_number is not None:
        if copies == 1:
            return f"Line {line_number} is the overdue one. Complete it? (yes/no)"
        return (
            f"Line {line_number} is the overdue one, and it holds {copies} of them. "
            f"Look at line {line_number} instead? (yes/no)"
        )
    if copies == 1:
        return f"The overdue one was due {was_due}. Complete it? (yes/no)"
    return (
        f"The overdue ones were due {was_due}, and there are {copies} of them. "
        "Look at them instead? (yes/no)"
    )


def offer_question_again(line_number: Optional[int], copies: int, was_due: str) -> str:
    """The second ask, after an answer that was neither yes nor no."""
    if line_number is not None:
        if copies == 1:
            return (
                f"I didn't catch that. Line {line_number} is the overdue one. "
                "Complete it? Say yes or no."
            )
        return f"I didn't catch that. Look at line {line_number} instead? Say yes or no."
    if copies == 1:
        return (
            f"I didn't catch that. The overdue one was due {was_due}. Complete it? Say yes or no."
        )
    return "I didn't catch that. Look at them instead? Say yes or no."


def declined_line(text: str, count: int, line_number: Optional[int], tag: str) -> str:
    """The "no": nothing changed, and the first line's question again, naming the line
    (the question no longer follows the "Neither…" sentence). CXO's words name it by
    number; when the shown list no longer has that line, by its tag."""
    every = "both" if count == 2 else f"all {count}"
    where = f"on line {line_number}" if line_number is not None else f"({tag})"
    return (
        f'Okay — nothing has been changed. Of the {count} "{markdown_literal(text)}" {where}, '
        f"complete one, or {every}?"
    )


# --- finding the line ---------------------------------------------------------------


def _zone_and_today(user_today: Optional[date], user_zone: Any) -> Tuple[Any, date]:
    from services.consciousness.todo_consciousness import turn_day
    from services.intent_service.line_day_check import zone_in_force

    zone = zone_in_force(user_zone)
    today = user_today or turn_day()[0] or datetime.now(timezone.utc).astimezone(zone).date()
    return zone, today


def other_overdue_line(
    todos: List[Any],
    line_ids: List[str],
    title: str,
    user_today: Optional[date],
    user_zone: Any,
) -> Optional[List[Any]]:
    """The open copies of THE other line of ``title`` that is overdue, when exactly one
    such line exists; else ``None`` (acceptance row 3: otherwise 2794's reply stands).
    Lines are the list's own (``group_todo_lines``), in the zone its grouping reads."""
    from services.consciousness.todo_consciousness import due_day, group_todo_lines

    zone, today = _zone_and_today(user_today, user_zone)
    own = {str(i) for i in line_ids}
    overdue = []
    for line in group_todo_lines(list(todos or []), zone):
        first = line[0]
        if getattr(first, "text", None) != title or own & {str(t.id) for t in line}:
            continue
        day = due_day(first, zone, site="overdue_line_offer")
        if day is not None and day < today:
            overdue.append(line)
    return overdue[0] if len(overdue) == 1 else None


def shown_line_number(session_id: Optional[str], principal: Any, ids: List[str]) -> Optional[int]:
    """The number of the line holding exactly these open ids on the last numbered list
    shown, or ``None`` (no such list, the line is past what was shown, or a newer list
    shows it differently). CXO: name a line by number only while the number is the one
    the person still sees."""
    from services.intent_service.delete_todo_pick import last_numbered_list

    shown = last_numbered_list(session_id, principal)
    wanted = {str(i) for i in ids}
    if not wanted:
        return None
    for index, group in enumerate(getattr(shown, "groups", None) or []):
        if wanted <= {str(i) for i in group}:
            return index + 1
    return None


def _was_due(rows: List[Any], zone: Any, today: date) -> str:
    from services.consciousness.todo_consciousness import due_day, short_date

    day = due_day(rows[0], zone, site="overdue_line_offer") if rows else None
    return short_date(day, today.year) if day is not None else ""


# --- arming -------------------------------------------------------------------------


def _offer(payload: Dict[str, Any], question: str) -> Dict[str, Any]:
    from services.intent_service.delete_todo_pick import VERB_COMPLETE, _decline_message

    return {
        "workflow_type": OVERDUE_LINE_OFFER_WORKFLOW,
        "question": question,
        "pending_action": dict(payload),
        "decline_message": _decline_message(payload.get("noun") or "todo", VERB_COMPLETE),
    }


def arm_overdue_line_offer(
    origin: Dict[str, Any],
    rows: List[Any],
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    user_today: Optional[date],
    user_zone: Any,
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """Ask the offer after 2794's sentence and record the overdue line's open ids.
    ``origin`` is the one-or-all record the person was answering (its line's ids, title,
    tag and noun), kept so a "no" can ask that question again. ``None`` when nothing
    could pop an answer or the origin has no tag (no other line shared the title)."""
    offer_service = getattr(intent_service, "workflow_offer_service", None)
    tag = origin.get("line_tag") or ""
    if not session_id or offer_service is None or not rows or not tag:
        return None
    zone, today = _zone_and_today(user_today, user_zone)
    ids = [str(t.id) for t in rows]
    principal = origin.get("user_id")
    question = offer_question(
        shown_line_number(session_id, principal or user_id, ids),
        len(ids),
        _was_due(rows, zone, today),
    )
    payload = {
        "kind": OVERDUE_LINE_OFFER_KIND,
        "action": OVERDUE_LINE_OFFER_WORKFLOW,
        "user_id": principal,
        "offered_ids": ids,
        "noun": origin.get("noun") or "todo",
        "origin": dict(origin),
        "offer_reasked": False,
        "summary": "complete the overdue line of a repeated to-do",
    }
    offer_service.set_pending_offer(session_id, _offer(payload, question), user_id=user_id)
    logger.info("todo_overdue_line_offer_armed", session_id=session_id, copies=len(ids))
    sentence = none_overdue_sentence(
        origin.get("line_text") or "", len(origin.get("line_ids") or []), tag
    )
    return {
        "message": f"{sentence} {question}",
        "intent_data": _data(**{OVERDUE_LINE_OFFER_PENDING_FLAG: True, "none_overdue": True}),
        "requires_clarification": True,
    }


# --- answering ----------------------------------------------------------------------


async def _open_rows(
    payload: Dict[str, Any], user_id: Optional[str], intent_service: Any
) -> Optional[Tuple[Any, List[Any]]]:
    """The person's open rows, re-read through the user-scoped ``list_todos``; ``None``
    when they cannot be read."""
    principal = str(user_id) if user_id else payload.get("user_id")
    try:
        todo_user_id = UUID(str(principal))
        todos = await intent_service.todo_handlers.todo_service.list_todos(
            user_id=todo_user_id, include_completed=False
        )
    except Exception as e:  # silent-ok: logged; the caller says nothing changed, arms nothing
        logger.error("todo_overdue_line_offer_list_failed", error_type=type(e).__name__)
        return None
    return todo_user_id, list(todos or [])


_LOOKUP_FAILED = (
    "I couldn't look up your to-dos just now, so I haven't changed anything. "
    "Try again in a moment."
)


async def _accept(
    payload: Dict[str, Any],
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Dict[str, Any]:
    from services.intent_service import todo_line_pick as tlp
    from services.intent_service.line_day_check import copies_share_one_day, list_changed_reply
    from services.intent_service.reminder_clear import answer_day

    origin = payload.get("origin") or {}
    title = origin.get("line_text") or ""
    noun = payload.get("noun") or "todo"
    offered = [str(i) for i in payload.get("offered_ids") or []]
    read = await _open_rows(payload, user_id, intent_service)
    if read is None:
        return {"message": _LOOKUP_FAILED, "intent_data": _data()}
    todo_user_id, todos = read
    by_id = {str(t.id): t for t in todos}
    rows = [by_id[i] for i in offered if i in by_id]
    if not rows:
        return {
            "message": (
                f'I can\'t find "{markdown_literal(title)}" on your list anymore. '
                "Say 'show my to-dos' to see the list — nothing has been changed."
            ),
            "intent_data": _data(line_target_gone=True),
        }
    principal = str(user_id) if user_id else payload.get("user_id")
    user_today, user_zone = await answer_day(principal, noun)
    if len(rows) != len(offered) or not copies_share_one_day(rows, user_zone):
        # The offer was asked about these copies as one line. A copy closed since, or
        # copies no longer on one day (issue 2807): the list as it stands, nothing done.
        logger.info("todo_overdue_line_offer_list_changed", session_id=session_id)
        return await list_changed_reply(
            tlp.VERB_COMPLETE,
            noun,
            origin.get("original_message") or "",
            session_id=session_id,
            user_id=user_id,
            principal=payload.get("user_id"),
            intent_service=intent_service,
            action=_ACTION,
        )
    if len(rows) > 1:
        # Several copies: the one-or-all question over the offered ids. Never all on
        # the offer's yes (Arch).
        from services.intent_service.temporal_utils import due_day_of

        zone, today = _zone_and_today(user_today, user_zone)
        # CXO (mail 01MASQG8KHEE7XQ5CZCX43DPZG): the person just called this line "the
        # overdue one", so the question names it as the list did, not by "due <date>".
        question = tlp.arm_group_line_question(
            tlp.VERB_COMPLETE,
            rows,
            noun,
            origin.get("original_message") or "",
            session_id,
            intent_service.workflow_offer_service,
            payload.get("user_id"),
            tag=tlp.listed_line_tag(due_day_of(getattr(rows[0], "due_date", None), zone), today),
            tag_as_listed=True,
        )
        logger.info("todo_overdue_line_offer_to_line", session_id=session_id, copies=len(rows))
        return {
            "message": question or "",
            "intent_data": {
                "category": "execution",
                "action": tlp.CLARIFY_GROUP_LINE_WORKFLOW,
                tlp.GROUP_LINE_PENDING_FLAG: True,
            },
            "requires_clarification": True,
        }
    from services.consciousness.todo_consciousness import due_tag
    from services.intent_service.todo_handlers import (
        another_line_shares_title,
        completed_line_naming_its_line,
    )

    row = rows[0]
    zone, today = _zone_and_today(user_today, user_zone)
    # CXO item 6: the list line's own overdue form, read before the row is completed,
    # and only when another open line still shares the title (issue 2821).
    tag = (
        due_tag(row, today, zone).strip().strip("()")
        if another_line_shares_title(row, todos, offered)
        else ""
    )
    service = intent_service.todo_handlers.todo_service
    try:
        completed = await service.complete_todo(todo_id=UUID(str(row.id)), user_id=todo_user_id)
    except Exception as e:  # silent-ok: reported as not done, nothing else touched
        logger.warning("todo_overdue_line_offer_complete_failed", error_type=type(e).__name__)
        completed = None
    if not completed:
        return {
            "message": "I couldn't complete that to-do. It might have been deleted.",
            "intent_data": _data(complete_failed=True),
        }
    logger.info("todo_overdue_line_offer_completed", session_id=session_id)
    return {
        "message": completed_line_naming_its_line(completed, tag),
        "intent_data": _data(overdue_line_offer="completed"),
    }


async def _decline(
    payload: Dict[str, Any],
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Dict[str, Any]:
    """No: nothing is written; the first line's one-or-all question again, re-armed over
    its RECORDED ids (Arch: not a fresh read), with its tag worked out this turn."""
    from services.intent_service import todo_line_pick as tlp

    origin = await tlp._with_fresh_line_tag(payload.get("origin") or {}, user_id, intent_service)
    ids = [str(i) for i in origin.get("line_ids") or []]
    question = declined_line(
        origin.get("line_text") or "",
        len(ids),
        shown_line_number(session_id, payload.get("user_id") or user_id, ids),
        origin.get("line_tag") or "no due date",
    )
    # The question stored is the one said this turn (issue 1665), armed here.
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        tlp._offer(
            origin.get("verb") or tlp.VERB_COMPLETE,
            ids,
            origin.get("line_text") or "",
            origin.get("noun") or "todo",
            origin.get("user_id"),
            origin.get("original_message") or "",
            question,
            reasked=False,
            tag=origin.get("line_tag") or "",
            tag_as_listed=bool(origin.get("line_tag_as_listed")),
        ),
        user_id=user_id,
    )
    logger.info("todo_overdue_line_offer_declined", session_id=session_id)
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": tlp.CLARIFY_GROUP_LINE_WORKFLOW,
            tlp.GROUP_LINE_PENDING_FLAG: True,
            "overdue_line_offer": "declined",
        },
        "requires_clarification": True,
    }


async def _ask_again(
    payload: Dict[str, Any],
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Dict[str, Any]:
    """Neither yes nor no, first time: the offer once more, over the same ids. The
    line's number and day are worked out this turn; rows that cannot be read leave the
    day unsaid rather than repeat a stored one."""
    from services.intent_service.reminder_clear import answer_day

    offered = [str(i) for i in payload.get("offered_ids") or []]
    principal = str(user_id) if user_id else payload.get("user_id")
    was_due = ""
    read = await _open_rows(payload, user_id, intent_service)
    if read is None:
        return {"message": _LOOKUP_FAILED, "intent_data": _data()}
    by_id = {str(t.id): t for t in read[1]}
    rows = [by_id[i] for i in offered if i in by_id]
    user_today, user_zone = await answer_day(principal, payload.get("noun") or "todo")
    zone, today = _zone_and_today(user_today, user_zone)
    was_due = _was_due(rows, zone, today)
    number = shown_line_number(session_id, payload.get("user_id") or user_id, offered)
    if number is None and not was_due:
        # Nothing true to name the line by: close the question, nothing changed.
        return {"message": _release_line(payload), "intent_data": _data()}
    question = offer_question_again(number, len(offered), was_due)
    again = {**payload, "offer_reasked": True}
    intent_service.workflow_offer_service.set_pending_offer(
        session_id, _offer(again, question), user_id=user_id
    )
    logger.info("todo_overdue_line_offer_reasked", session_id=session_id)
    return {
        "message": question,
        "intent_data": _data(**{OVERDUE_LINE_OFFER_PENDING_FLAG: True}),
        "requires_clarification": True,
    }


def _release_line(payload: Dict[str, Any]) -> str:
    from services.intent_service.delete_todo_pick import VERB_COMPLETE, _decline_message

    return _decline_message(payload.get("noun") or "todo", VERB_COMPLETE)


async def handle_overdue_line_offer_turn(
    pending_offer: Dict[str, Any],
    message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """The ANSWER half, at the pop seam. Yes, no, or neither (asked once more, then
    released with the existing line). A message that is another command returns
    ``None``: the record, already popped, is released and the turn goes on."""
    payload = pending_offer.get("pending_action") or {}
    if payload.get("kind") != OVERDUE_LINE_OFFER_KIND or not payload.get("offered_ids"):
        return None
    text = (message or "").strip()
    if not text:
        return None
    from services.intent_service.reminder_clear import _principal_mismatch

    if _principal_mismatch(payload, user_id):
        logger.warning("todo_overdue_line_offer_principal_mismatch", session_id=session_id)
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
        return await _accept(payload, session_id, user_id, intent_service)
    if verdict is AcceptanceVerdict.DECLINE:
        return await _decline(payload, session_id, user_id, intent_service)

    from services.intent_service.pre_classifier import PreClassifier

    claimed = PreClassifier.pre_classify(text)
    if claimed is not None and claimed.action not in ("greeting", "thanks"):
        logger.info("todo_overdue_line_offer_command_released", claimed_action=claimed.action)
        return None
    from services.intent_service.inversion_live import read_op_claims_turn, registry_category_for
    from services.intent_service.released_question import note_read_claimed

    read_op = await read_op_claims_turn(
        text,
        session_id=session_id,
        user_id=user_id,
        intent_service=intent_service,
        carrier_category=registry_category_for(_ACTION),
    )
    if read_op is not None:
        logger.info("todo_overdue_line_offer_command_released", claimed_action=read_op)
        note_read_claimed(read_op)
        return None
    if payload.get("offer_reasked"):
        # The no-loop rule: a second miss closes the question, in code.
        logger.info("todo_overdue_line_offer_released", session_id=session_id)
        return {
            "message": _release_line(payload),
            "intent_data": _data(overdue_line_offer="released"),
        }
    return await _ask_again(payload, session_id, user_id, intent_service)


async def run_confirm_todo_overdue_line_offer_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """Generic-accept landing (registered ``confirm_todo_overdue_line_offer``,
    action_triggered=False). The answer turn above takes a yes before the generic seam
    sees it, so this is reached only by an accept that turn did not take. It writes
    nothing: it runs the answer turn's own second ask. effect: READ (the precedent of
    the other pick landings)."""
    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != OVERDUE_LINE_OFFER_KIND or intent_service is None:
        logger.error("todo_overdue_line_offer_missing_or_foreign_payload", kind=payload.get("kind"))
        return None
    return await _ask_again(payload, session_id, user_id, intent_service)
