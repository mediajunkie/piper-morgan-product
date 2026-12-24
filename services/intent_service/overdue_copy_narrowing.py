"""Issue 2735: "the overdue one" on a delete pick that holds GROUPED lines is resolved
over every copy of every line, not over each line's first copy.

A grouped line ("call mom (×4)") was bound, and judged overdue or not, by its first
copy alone (``_arm_line_pick`` stores ``line[0]``'s id and due date). So:
- a group with two overdue copies went to "Delete one of your 4 …?" with no word about
  which (served 2026-12-20);
- a group whose first copy is not overdue and whose third is read as not overdue.

CXO's forms (mail 01MAABZ7RRV7FFVS5ZWRE7ZSWV), for the ONE line that holds overdue
copies when that line is a group:
1. several overdue copies on the same due day: one confirm that says what was narrowed,
   ``Delete one of your 2 overdue "call mom" to-dos (due Dec 19)? (yes/no)``;
2. several on different days: a pick over those copies, numbered 1..n, each line with
   its date, the tail without "or the name" (the titles are the same);
3. one overdue copy: the one-row confirm with its date,
   ``Delete the to-do "call mom" (due Dec 19)? (yes/no)``.
Overdue copies in several lines: issue 2729's subset pick over those lines, each with
the number the person saw; a grouped line picked from it then takes form 1, 2 or 3.

Arch's conditions (mails 01MAA7XCC38ZHEENDBQJN8TSCN, 01MAABZ8NNCJ83B09X84BCWWR5): the
confirm arms an overdue copy BY ID, never ``line[0]`` by default; in form 1 it is the
first overdue copy in the group's list order, named at arm time and re-read by id.

This module only ever shrinks what is bound (ADR-080): it returns None, and the pick's
turn goes on exactly as before, whenever the record has no grouped line, no copy is
overdue, the rows cannot be read, or the one line with overdue copies is a single row.
The delete verb only; the complete and clear picks keep their path (issue 2735's row
for them stays open).
"""

from datetime import timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

import structlog

logger = structlog.get_logger(__name__)

# CXO, form 2: the titles are identical, so the name is not offered as an answer.
NUMBER_ONLY_TAIL = "Say the number, or 'never mind' to leave them alone."
# On a pick over copies: each candidate's date words, so the one-row confirm for the
# copy the person picks carries its date (form 3's line).
PICK_DUE_WORDS_KEY = "pick_due_words"


def grouped_overdue_delete_confirm_question(title: str, overdue: int, noun: str, due: str) -> str:
    """CXO's form 1, verbatim: ``Delete one of your 2 overdue "call mom" to-dos (due Dec
    19)? (yes/no)``."""
    from services.intent_service.reminder_copy import noun_plural

    return (
        f'Delete one of your {overdue} overdue "{title}" {noun_plural(noun)} (due {due})? (yes/no)'
    )


def grouped_overdue_delete_decline_line(title: str, overdue: int, noun: str) -> str:
    """Issue 2761 (CXO's words, 2026-12-21): the "no" to the question above. It names
    the question's own group and count (the overdue copies asked about, not the whole
    group) and keeps ``overdue``; the due date stays in the question only."""
    from services.intent_service.reminder_copy import noun_plural

    return (
        f'Okay — I won\'t delete any of your {overdue} overdue "{title}" {noun_plural(noun)}. '
        "Nothing has been changed."
    )


async def narrow_overdue_copies(
    payload: Dict[str, Any],
    *,
    ids: List[str],
    texts: List[str],
    labels: Optional[List[int]],
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
    user_today: Any,
    user_zone: Any,
    only_line: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """The reply for "the overdue one" resolved over copies, or None to leave the turn
    to the pick's own path. ``only_line``: the person picked that line from the 2729
    subset pick, so only its copies are read."""
    from services.intent_service.delete_todo_pick import (
        VERB_CLEAR,
        VERB_COMPLETE,
        VERB_DELETE,
        _arm_bound_delete,
        _arm_overdue_subset_pick,
    )
    from services.intent_service.reminder_clear import _due_iso, overdue_indices
    from services.intent_service.reminder_copy import copy_noun, due_short
    from services.intent_service.temporal_utils import due_day_of

    verb = payload.get("verb") or VERB_DELETE
    if verb not in (VERB_DELETE, VERB_COMPLETE, VERB_CLEAR):
        return None
    lines = payload.get("pick_line_ids") or []
    # Issue 2794: lines split by due date, so one title can be several lines. Such a
    # pick is read here too: a confirm for one of them must say which (its date).
    shared_title = len(set(texts)) < len(texts)
    if len(lines) != len(ids) or not (any(len(line) > 1 for line in lines) or shared_title):
        return None
    noun = payload.get("noun") or "todo"
    principal = str(user_id) if user_id else payload.get("user_id")
    try:
        todos = await intent_service.todo_handlers.todo_service.list_todos(
            user_id=UUID(str(principal)), include_completed=False
        )
    except (
        Exception
    ) as e:  # silent-ok: logged; None leaves the turn to the pick's own path, which binds by id
        logger.warning("overdue_copy_narrowing_read_failed", error_type=type(e).__name__)
        return None
    by_id = {str(t.id): t for t in todos or []}

    def overdue_rows(idx: int) -> List[Any]:
        rows = [by_id[str(i)] for i in lines[idx] if str(i) in by_id]
        hits = overdue_indices([_due_iso(r, noun) for r in rows], noun, user_today, user_zone)
        return [rows[i] for i in hits]

    indices = [only_line] if only_line is not None else list(range(len(ids)))
    overdue = {i: overdue_rows(i) for i in indices}
    with_overdue = [i for i in indices if overdue[i]]
    if not with_overdue:
        return None
    if len(with_overdue) > 1:
        if payload.get("pick_overdue_subset"):
            return None  # already the subset pick: the ordinary re-ask, so it cannot loop
        return _arm_overdue_subset_pick(
            with_overdue,
            payload,
            ids,
            texts,
            labels,
            session_id,
            user_id,
            intent_service,
            due_by_index={i: _due_iso(overdue[i][0], noun) for i in with_overdue},
        )
    line = with_overdue[0]
    title_here = texts[line] if line < len(texts) else ""
    if len(lines[line]) < 2 and texts.count(title_here) < 2:
        return None  # a single row with a title of its own: the pick's own path binds it
    rows = overdue[line]
    title = texts[line] if line < len(texts) else ""
    original_message = payload.get("original_message") or ""
    days = [due_day_of(getattr(r, "due_date", None), user_zone or timezone.utc) for r in rows]
    this_year = user_today.year if user_today is not None else None
    words = [due_short(d, this_year) for d in days]
    logger.info(
        "overdue_copy_narrowing",
        session_id=session_id,
        copies=len(lines[line]),
        overdue=len(rows),
        days=len(set(days)),
    )
    act = verb
    if verb == VERB_CLEAR:
        # Issue 2735, the clear pick (overdue_copy_clear): narrowed first, then clear's
        # three branches by the person's stored meaning. The pick over copies stays a
        # clear pick; its number comes back through clear_copy_bound.
        from services.intent_service import overdue_copy_clear as _clear

        if len(set(days)) > 1:
            return _arm_copy_pick(
                rows, title, words, payload, session_id, user_id, intent_service, verb=VERB_CLEAR
            )
        meaning = await _clear.stored_clear_meaning(user_id)
        if len(rows) == 1:
            return await _clear.clear_copy_bound(
                str(rows[0].id),
                title,
                words[0],
                session_id=session_id,
                user_id=user_id,
                payload=payload,
                intent_service=intent_service,
                meaning=meaning,
            )
        if meaning == _clear.CLEAR_AS_ASK:
            copy = "reminder" if noun == "reminder" else copy_noun(original_message)
            return _clear.counted_clear_verb_question_reply(
                rows,
                title,
                copy,
                original_message,
                session_id=session_id,
                user_id=user_id,
                intent_service=intent_service,
                due=words[0],
            )
        act = VERB_COMPLETE if meaning == _clear.CLEAR_AS_COMPLETE else VERB_DELETE
    if act == VERB_COMPLETE:
        # Issue 2735, the complete pick (overdue_copy_complete): one copy completes at
        # once by id; several on one day ask the yes/no; several days, the copy pick.
        from services.intent_service.overdue_copy_complete import (
            arm_complete_copy_confirm,
            complete_copy_now,
        )

        if len(rows) == 1:
            return await complete_copy_now(
                str(rows[0].id),
                title,
                words[0],
                session_id=session_id,
                user_id=user_id,
                payload=payload,
                intent_service=intent_service,
            )
        if len(set(days)) == 1:
            copy = "reminder" if noun == "reminder" else copy_noun(original_message)
            return arm_complete_copy_confirm(
                str(rows[0].id),
                title,
                len(rows),
                words[0],
                noun,
                copy,
                session_id=session_id,
                user_id=user_id,
                principal=principal,
                intent_service=intent_service,
            )
        return _arm_copy_pick(
            rows, title, words, payload, session_id, user_id, intent_service, verb=VERB_COMPLETE
        )
    if len(rows) == 1:
        return await _arm_bound_delete(
            str(rows[0].id),
            title,
            noun,
            original_message,
            session_id,
            user_id,
            payload,
            intent_service,
            copies=1,
            due=words[0],
            clear_resolved=verb == VERB_CLEAR,
        )
    if len(set(days)) == 1:
        # Arch: the FIRST overdue copy in list order, by id, named now.
        copy = "reminder" if noun == "reminder" else copy_noun(original_message)
        return await _arm_bound_delete(
            str(rows[0].id),
            title,
            noun,
            original_message,
            session_id,
            user_id,
            payload,
            intent_service,
            copies=sum(1 for i in lines[line] if str(i) in by_id),
            copy_ids=[str(r.id) for r in rows],
            question=grouped_overdue_delete_confirm_question(title, len(rows), copy, words[0]),
            decline=grouped_overdue_delete_decline_line(title, len(rows), copy),
            clear_resolved=verb == VERB_CLEAR,
        )
    return _arm_copy_pick(rows, title, words, payload, session_id, user_id, intent_service)


def _arm_copy_pick(
    rows: List[Any],
    title: str,
    words: List[str],
    payload: Dict[str, Any],
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
    verb: str = "delete",
) -> Dict[str, Any]:
    """Form 2: a fresh pick over the overdue COPIES of one group, bound by id, numbered
    1..n, each line carrying its date."""
    from services.intent_service.delete_todo_pick import (
        CLARIFY_DELETE_PICK_WORKFLOW,
        PICK_PENDING_FLAG,
        _pick_offer,
        render_pick_question,
    )
    from services.intent_service.reminder_clear import _due_iso

    noun = payload.get("noun") or "todo"
    display = [f"{title} (due {w})" if w else title for w in words]
    question = render_pick_question(
        noun, display, 0, verb=verb, overdue_subset=True, tail=NUMBER_ONLY_TAIL
    )
    record = _pick_offer(
        payload.get("user_id"),
        noun,
        [str(r.id) for r in rows],
        [title] * len(rows),
        [_due_iso(r, noun) for r in rows],
        payload.get("original_message") or "",
        question,
        reasked=False,
        display=display,
        verb=verb,
        overdue_subset=True,
        due_words=words,
    )
    intent_service.workflow_offer_service.set_pending_offer(session_id, record, user_id=user_id)
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_DELETE_PICK_WORKFLOW,
            PICK_PENDING_FLAG: True,
            "pick_overdue_subset": True,
            "pick_over_copies": True,
        },
        "requires_clarification": True,
    }
