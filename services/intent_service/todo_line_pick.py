"""#2219 Gap A: an ordinal on a grouped line of the todo list asks one, or all.

"show my todos" numbers its lines and groups repeats ("3. review prs (×3)").
A number names a LINE, not a copy (CXO 11-06 07:35), so "complete the third
one" on a grouped line cannot know whether the person means one copy or all
of them. It asks, in CXO's words:

``"review prs" is on your list 3 times. Complete one, or all 3?``

The answer "one" completes the FIRST copy in list order; "all" / "all 3" /
"both" completes every copy. A one-copy line never reaches here (it completes
at once, Gap B).

Complete only. CXO's delete form ("Delete one …, or all 3?") would delete
several rows on one answer, which xian's #2019 cap (``delete_cap.DELETE_CAP``
= 1) forbids until soft delete and undo (issue 2021); a grouped delete binds
one copy and gets the one-item confirm in ``todo_handlers`` instead. Arch
11-06 09:17: no delete path may live here while the cap holds, so
``arm_group_line_question`` refuses any other verb.

The question ARMS via the #846 pending-offer store and is answered at the pop
seam kind-specifically, before generic accept/decline: the #1987
``delete_todo_pick`` shape. The record carries the copies' ids bound at ask
time (#1665), so the answer acts on exactly the rows the question named.
Pleasantries survive, a farewell releases, a decline drops honestly, a bare
"yes" lands on the registered offer-only workflow (``clarify_todo_group_line``,
action_triggered=False) which re-asks, a claimed command releases and routes,
and a second unresolved answer releases. The answer is read with word-set
checks only: no new extraction regex (the #1595 ratchet does not move).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from uuid import UUID

import structlog

from services.intent_service.released_question import (
    note_ends_in_code,
    note_read_claimed,
    note_released,
)
from services.intent_service.reminder_copy import markdown_literal

logger = structlog.get_logger(__name__)

# The #846 record kind (handled kind-specifically at the pop seam).
GROUP_LINE_KIND = "todo_group_line_question"
# The registered offer-only workflow: the generic seam's ACCEPT path lands a
# bare "yes" here, which re-asks and re-arms.
CLARIFY_GROUP_LINE_WORKFLOW = "clarify_todo_group_line"
# The intent_data flag a turn that (re-)arms the question stamps, so
# ``_apply_soft_offer`` never clobbers the one-slot store (the #1648 belt).
GROUP_LINE_PENDING_FLAG = "todo_group_line_pending"

VERB_COMPLETE = "complete"

# Word sets for the answer (CXO: "one" / "all" / "all 3" / "both"). The line's
# own count joins the all-set per question ("3" against "or all 3?").
_ONE_WORDS = frozenset({"one", "1", "single"})
_ALL_WORDS = frozenset({"all", "both", "every", "everything"})
# Issue 2743 (Arch, mail 01MAAXETJKV156CWFW7WY86N7A): a scope word binds only when it
# is the WHOLE answer. These are the only words allowed beside it ("just one", "one
# please", "all of them"). Any other word ("the overdue one", "the newest one", "not
# that one") names a copy this question cannot see, so it is not a scope answer.
_SCOPE_FILLER = frozenset(
    {"just", "only", "please", "of", "them", "the", "yes", "ok", "okay", "sure", "copy", "copies"}
)
# The pleasantries an armed question survives, as in delete_todo_pick (CXO's
# 2026-10-13 copy); a farewell releases.
_PLEASANTRY_ACTIONS = frozenset({"greeting", "thanks"})
_PLEASANTRY_ACK = {"thanks": "You're welcome.", "greeting": "Hi!"}


def _one_or_all_question(count: int) -> str:
    every = "both" if count == 2 else f"all {count}"
    return f"Complete one, or {every}?"


def render_group_line_question(verb: str, text: str, count: int, tag: str = "") -> str:
    """CXO's words (11-06 07:35), verbatim; with two copies, "both" (CXO 11-06 15:58).
    "both" is already an accepted answer (``_ALL_WORDS``).

    Issue 2794 (CXO 2026-12-24, 01MAMYHAPA): ``tag`` names the line when another line
    shares the title (``todo_handlers.shared_title_line_tag``), so the count is true of
    what the parenthesis names: ``"review prs" (due Dec 26) is on your list 2 times.
    Complete one, or both?`` / ``"review prs" (no due date) is on your list …``."""
    named = f" ({tag})" if tag else ""
    return f'"{markdown_literal(text)}"{named} is on your list {count} times. {_one_or_all_question(count)}'


def _decline_message(verb: str, text: str) -> str:
    """The existing Okay-family decline (#1943 complete)."""
    return "Okay — I won't mark those done. Nothing has been changed."


def _offer(
    verb: str,
    ids: List[str],
    text: str,
    noun: str,
    principal: Optional[str],
    original_message: str,
    question: str,
    reasked: bool = False,
    tag: str = "",
    tag_as_listed: bool = False,
) -> Dict[str, Any]:
    return {
        "workflow_type": CLARIFY_GROUP_LINE_WORKFLOW,
        "question": question,
        "pending_action": {
            "kind": GROUP_LINE_KIND,
            "action": CLARIFY_GROUP_LINE_WORKFLOW,
            "user_id": principal,
            "verb": verb,
            "line_ids": list(ids),
            "line_text": text,
            "line_tag": tag,  # issue 2794: the words that name this line, or ""
            # Issue 2808 (CXO, mail 01MASQG8KHEE7XQ5CZCX43DPZG): this question followed
            # "the overdue one", so an overdue line's tag is the list's own words.
            "line_tag_as_listed": tag_as_listed,
            "noun": noun,
            "original_message": original_message,
            "line_reasked": reasked,
            "summary": f"{verb} one or all of a repeated {noun}",
        },
        "decline_message": _decline_message(verb, text),
    }


def _rearm(offer_service: Any, session_id: Optional[str], user_id: Any, payload: Dict, **kw):
    question = render_group_line_question(
        payload.get("verb") or VERB_COMPLETE,
        payload.get("line_text") or "",
        len(payload.get("line_ids") or []),
        payload.get("line_tag") or "",
    )
    offer_service.set_pending_offer(
        session_id,
        _offer(
            payload.get("verb") or VERB_COMPLETE,
            payload.get("line_ids") or [],
            payload.get("line_text") or "",
            payload.get("noun") or "todo",
            payload.get("user_id"),
            payload.get("original_message") or "",
            question,
            reasked=kw.get("reasked", bool(payload.get("line_reasked"))),
            tag=payload.get("line_tag") or "",
            tag_as_listed=bool(payload.get("line_tag_as_listed")),
        ),
        user_id=user_id,
    )
    return question


def arm_group_line_question(
    verb: str,
    rows: List[Any],
    noun: str,
    original_message: str,
    session_id: Optional[str],
    offer_service: Any,
    principal: Optional[str],
    tag: str = "",
    tag_as_listed: bool = False,
) -> Optional[str]:
    """The ARM half, called by the todo target handlers when a lone ordinal
    names a line with more than one copy. Returns the question, or ``None``
    when nothing could pop an answer (no session or no store). ``tag`` (issue 2794):
    the words naming this line when another line shares its title. ``tag_as_listed``
    (issue 2808): the tag was given in the list's own words (:func:`listed_line_tag`),
    and a later turn that says it again works it out the same way."""
    if verb != VERB_COMPLETE:
        # Arch 11-06 09:17: no path around xian's #2019 delete cap lives here.
        raise ValueError(f"todo_line_pick arms complete only, not {verb!r}")
    if not session_id or offer_service is None or len(rows) < 2:
        return None
    text = rows[0].text
    question = render_group_line_question(verb, text, len(rows), tag)
    offer_service.set_pending_offer(
        session_id,
        _offer(
            verb,
            [str(t.id) for t in rows],
            text,
            noun,
            principal,
            original_message,
            question,
            tag=tag,
            tag_as_listed=tag_as_listed,
        ),
        user_id=principal,
    )
    logger.info("todo_group_line_armed", session_id=session_id, verb=verb, copies=len(rows))
    return question


def listed_line_tag(day: Any, today: Any) -> str:
    """Issue 2808 (CXO, mail 01MASQG8KHEE7XQ5CZCX43DPZG): the tag of a line reached by
    "the overdue one", in the words the list gave that line (``overdue, was due Mon,
    Dec 21``), so the person does not read "due" for what they just called overdue.
    Only an overdue day is said this way; any other day keeps 2794's tag. The words are
    ``todo_consciousness.due_tag``'s own for an overdue day."""
    from services.consciousness.todo_consciousness import short_date
    from services.intent_service.reminder_copy import due_short

    if day is None:
        return "no due date"
    if today is not None and day < today:
        return f"overdue, was due {short_date(day, today.year)}"
    return f"due {due_short(day, today.year if today is not None else None)}"


async def _with_fresh_line_tag(
    payload: Dict[str, Any], user_id: Optional[str], intent_service: Any
) -> Dict[str, Any]:
    """Issue 2807 (CXO, mail 01MASE8X0V35HA8X0P9F5P2TCT): ``line_tag`` is date words
    stored when the question was armed (``due Dec 26``). If the person's zone has
    changed since, those words can name a day the line is no longer on. So an answer
    turn that may say the tag again computes it this turn, by the rule that wrote it
    (``todo_handlers.shared_title_line_tag``): the line's day when another line shares
    the title, ``no due date`` for an undated line, nothing when no line shares it.
    Rows that cannot be read: no tag, so no day is said. A record with no tag is
    returned as it is, with no read."""
    if not payload.get("line_tag"):
        return payload
    from services.intent_service.line_day_check import line_day_now
    from services.intent_service.reminder_copy import due_short

    principal = str(user_id) if user_id else payload.get("user_id")
    now = await line_day_now(
        payload.get("line_ids") or [], principal, payload.get("noun") or "todo", intent_service
    )
    tag = ""
    if now is not None and now[1]:
        day, _shared, today = now
        if payload.get("line_tag_as_listed"):
            tag = listed_line_tag(day, today)  # issue 2808
        else:
            tag = (
                f"due {due_short(day, today.year if today is not None else None)}"
                if day is not None
                else "no due date"
            )
    return {**payload, "line_tag": tag}


def _answer_scope(text: str, count: int) -> Optional[str]:
    """ "one" or "all" when the answer says exactly one of them and nothing else but
    filler, else ``None`` (issue 2743: a qualified answer is not a scope answer)."""
    words = {w.strip(".,!?;:'\"()").lower() for w in (text or "").split()} - {""}
    all_words = _ALL_WORDS | {str(count)}
    if words - _ONE_WORDS - all_words - _SCOPE_FILLER:
        return None
    says_all = bool(words & all_words)
    says_one = bool(words & _ONE_WORDS)
    if says_all and not says_one:
        return "all"
    if says_one and not says_all:
        return "one"
    return None


async def handle_todo_group_line_turn(
    pending_offer: Dict[str, Any],
    message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """The ANSWER half, at the pop seam. Returns ``None`` to fall through to
    the generic seam: a state question (re-armed silently), a decline (the
    record's ``decline_message``), a bare "yes" (the registered landing
    re-asks), a released command, or a second unresolved answer."""
    payload = pending_offer.get("pending_action") or {}
    if payload.get("kind") != GROUP_LINE_KIND:
        return None
    text = (message or "").strip()
    if not text:
        return None

    from services.intent_service.reminder_clear import _principal_mismatch

    if _principal_mismatch(payload, user_id):
        logger.warning(
            "todo_group_line_principal_mismatch",
            offer_user=payload.get("user_id"),
            turn_user=user_id,
        )
        return {
            "message": "Let's hold off on that — nothing has been changed.",
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_GROUP_LINE_WORKFLOW,
                "principal_mismatch": True,
            },
        }

    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )

    axes = declared_axes_for_workflow(CLARIFY_GROUP_LINE_WORKFLOW)
    verdict = evaluate_acceptance(
        text,
        effect=axes[0] if axes else None,
        outwardness=axes[1] if axes else None,
        armed_question=pending_offer.get("question"),
    )
    if verdict in (
        AcceptanceVerdict.STATE_QUESTION,
        AcceptanceVerdict.DECLINE,
        AcceptanceVerdict.ACCEPT,
    ):
        logger.info("todo_group_line_generic_seam", session_id=session_id, verdict=verdict.name)
        return None

    payload = await _with_fresh_line_tag(payload, user_id, intent_service)  # issue 2807
    ids = [str(i) for i in payload.get("line_ids") or []]
    offer_service = intent_service.workflow_offer_service
    from services.intent_service.reminder_clear import _asks_for_overdue

    if _asks_for_overdue(text):
        # Issue 2743 (Arch): read BEFORE the scope words, and resolved over the
        # line's copies by id, through the narrowing's complete arms (issue 2735).
        return await _overdue_answer(payload, ids, session_id, user_id, intent_service)
    scope = _answer_scope(text, len(ids))
    if scope is not None:
        return await _act(scope, payload, ids, user_id, intent_service)

    from services.intent_service.pre_classifier import PreClassifier

    claimed = PreClassifier.pre_classify(text)
    if claimed is not None and claimed.action in _PLEASANTRY_ACTIONS:
        # As in delete_todo_pick (Arch's condition 3 on #1987): a pleasantry
        # keeps the question; a farewell is not in the set and releases below.
        question = _rearm(offer_service, session_id, user_id, payload)
        logger.info("todo_group_line_survives_pleasantry", session_id=session_id)
        return {
            "message": f"{_PLEASANTRY_ACK[claimed.action]}\n{question}",
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_GROUP_LINE_WORKFLOW,
                GROUP_LINE_PENDING_FLAG: True,
            },
            "requires_clarification": True,
        }
    if claimed is not None:
        logger.info("todo_group_line_command_released", claimed_action=claimed.action)
        return None

    from services.intent_service.inversion_live import (
        read_op_claims_turn,
        registry_category_for,
    )

    verb = payload.get("verb") or VERB_COMPLETE
    read_op = await read_op_claims_turn(
        text,
        session_id=session_id,
        user_id=user_id,
        intent_service=intent_service,
        carrier_category=registry_category_for(f"{verb}_todo"),
    )
    if read_op is not None:
        logger.info("todo_group_line_command_released", claimed_action=read_op)
        note_read_claimed(read_op)  # issue 2755
        return None
    if payload.get("line_reasked"):
        logger.info("todo_group_line_release_after_reask", session_id=session_id)
        note_released()  # issue 2746
        note_ends_in_code()  # this question's released turn ends in code (Arch)
        return None  # second unresolved answer in a row: release, no loop

    question = _rearm(offer_service, session_id, user_id, payload, reasked=True)
    logger.info("todo_group_line_reasked", session_id=session_id)
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_GROUP_LINE_WORKFLOW,
            GROUP_LINE_PENDING_FLAG: True,
        },
        "requires_clarification": True,
    }


def none_overdue_line(text: str, noun: str) -> str:
    """Issue 2743: no copy of the line is overdue. Said before the question again."""
    from services.intent_service.reminder_copy import noun_plural

    return f'None of your "{markdown_literal(text)}" {noun_plural(noun)} is overdue.'


def none_overdue_on_named_line(text: str, count: int, tag: str) -> str:
    """Issue 2794 (CXO 2026-12-24, 01MAMYHAPA), verbatim: when another line shares the
    title, "none of your … to-dos is overdue" can be false, so the sentence names the
    line asked about and then asks again: ``Neither of the 2 "review prs" (no due date)
    is overdue. Complete one, or both?`` / ``None of the 3 "review prs" (due Dec 26) is
    overdue. Complete one, or all 3?``"""
    lead = "Neither" if count == 2 else "None"
    return f'{lead} of the {count} "{markdown_literal(text)}" ({tag}) is overdue. {_one_or_all_question(count)}'


async def _overdue_answer(
    payload: Dict[str, Any],
    ids: List[str],
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """ "The overdue one" on the one-or-all question. A line's copies share one due
    day (issue 2794), so they are overdue together: several ask the counted yes/no
    (``overdue_copy_narrowing``'s complete arm); a line with one open copy left
    completes it by id. No overdue copy: said, then the same question again; a second
    unresolved answer then releases. Copies that no longer share a day: the
    list-changed reply (issue 2807)."""
    from services.intent_service.overdue_copy_narrowing import narrow_overdue_copies
    from services.intent_service.reminder_clear import answer_day

    text = payload.get("line_text") or ""
    noun = payload.get("noun") or "todo"
    data = {
        "category": "execution",
        "action": f"{VERB_COMPLETE}_todo",
        "todo_group_line": "overdue",
    }
    principal = str(user_id) if user_id else payload.get("user_id")
    service = intent_service.todo_handlers.todo_service
    try:
        todo_user_id = UUID(str(principal))
        todos = await service.list_todos(user_id=todo_user_id, include_completed=False)
    except Exception as e:  # silent-ok: logged; honest no-op copy, nothing changed, nothing armed
        logger.error("todo_group_line_list_failed", error_type=type(e).__name__)
        return {
            "message": (
                "I couldn't look up your to-dos just now, so I haven't changed anything. "
                "Try again in a moment."
            ),
            "intent_data": data,
        }
    from services.intent_service.reminder_clear import _due_iso, overdue_indices
    from services.intent_service.reminder_copy import due_short
    from services.intent_service.temporal_utils import due_day_of

    user_today, user_zone = await answer_day(principal, noun)
    by_id = {str(t.id): t for t in todos or []}
    rows = [by_id[i] for i in ids if i in by_id]
    from services.intent_service.line_day_check import copies_share_one_day, list_changed_reply

    if not copies_share_one_day(rows, user_zone):
        # Issue 2807 (Arch): the line's copies no longer fall on one due day (the
        # person's zone changed since the list), so "the overdue one" would name a
        # copy the list never showed apart. The list-changed reply; nothing is
        # completed. Before 2807 one overdue copy among others was completed here and
        # overdue copies on several days asked a pick over the copies.
        logger.info("todo_group_line_day_changed", session_id=session_id)
        return await list_changed_reply(
            VERB_COMPLETE,
            noun,
            payload.get("original_message") or "",
            session_id=session_id,
            user_id=user_id,
            principal=payload.get("user_id"),
            intent_service=intent_service,
            action=f"{VERB_COMPLETE}_todo",
        )
    hits = overdue_indices([_due_iso(r, noun) for r in rows], noun, user_today, user_zone)
    if len(hits) == 1:
        # The line's one open copy, overdue (its other copies have closed since the
        # question): completed by id, and the line says which (CXO's words).
        row = rows[hits[0]]
        try:
            ok = await service.complete_todo(todo_id=UUID(str(row.id)), user_id=todo_user_id)
        except Exception as e:  # silent-ok: reported as not done, nothing else touched
            logger.warning("todo_group_line_item_failed", error_type=type(e).__name__)
            ok = None
        if not ok:
            return {
                "message": (
                    f'I can\'t find "{markdown_literal(text)}" on your list anymore. '
                    "Say 'show my to-dos' to see the list — nothing has been changed."
                ),
                "intent_data": {**data, "line_target_gone": True},
            }
        from datetime import timezone as _tz

        from services.intent_service.todo_handlers import one_copy_result

        due = due_short(
            due_day_of(getattr(row, "due_date", None), user_zone or _tz.utc),
            user_today.year if user_today is not None else None,
        )
        logger.info("todo_group_line_overdue_completed", session_id=session_id)
        return {
            "message": one_copy_result(VERB_COMPLETE, text, len(rows) - 1, due=due),
            "intent_data": data,
        }
    if len(hits) > 1:
        # Several overdue, on the line's one day: the counted yes/no, as the complete
        # pick asks it (issue 2735).
        narrowed = await narrow_overdue_copies(
            {**payload, "verb": VERB_COMPLETE, "pick_line_ids": [list(ids)]},
            ids=ids[:1],
            texts=[text],
            labels=None,
            session_id=session_id,
            user_id=user_id,
            intent_service=intent_service,
            user_today=user_today,
            user_zone=user_zone,
            only_line=0,
        )
        if narrowed is not None:
            logger.info("todo_group_line_overdue_narrowed", session_id=session_id)
            return narrowed
    if not hits and payload.get("line_tag"):
        # Issue 2808: none of this line's copies is overdue, and another line shares
        # the title. When exactly one other line of it is overdue, offer that line
        # (a yes/no bound to its ids); otherwise 2794's reply below stands.
        from services.intent_service.overdue_line_offer import (
            arm_overdue_line_offer,
            other_overdue_line,
        )

        other = other_overdue_line(todos or [], ids, text, user_today, user_zone)
        offered = other and arm_overdue_line_offer(
            payload,
            other,
            session_id=session_id,
            user_id=user_id,
            user_today=user_today,
            user_zone=user_zone,
            intent_service=intent_service,
        )
        if offered:
            return offered
    if payload.get("line_reasked"):
        # The no-loop rule: a second unresolved answer in a row releases.
        logger.info("todo_group_line_release_after_reask", session_id=session_id)
        note_released()  # issue 2746
        note_ends_in_code()  # this question's released turn ends in code (Arch)
        return None
    question = _rearm(
        intent_service.workflow_offer_service, session_id, user_id, payload, reasked=True
    )
    if hits:
        # Arch (mail 01MAAYWJ801BTS1ME86ENK2DZ8): copies ARE overdue but the narrowing
        # could not resolve them (its own read failed, say). Never the none-overdue
        # line then: the plain question again, as one miss.
        logger.info("todo_group_line_overdue_unresolved", session_id=session_id)
        return {
            "message": question,
            "intent_data": {**data, GROUP_LINE_PENDING_FLAG: True},
            "requires_clarification": True,
        }
    logger.info("todo_group_line_none_overdue", session_id=session_id)
    tag = payload.get("line_tag") or ""
    return {
        "message": (
            none_overdue_on_named_line(text, len(ids), tag)
            if tag
            else f"{none_overdue_line(text, noun)}\n\n{question}"
        ),
        "intent_data": {**data, GROUP_LINE_PENDING_FLAG: True, "none_overdue": True},
        "requires_clarification": True,
    }


async def _act(
    scope: str,
    payload: Dict[str, Any],
    ids: List[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Dict[str, Any]:
    """Complete the bound copies: the first one in list order, or all of them.
    Each row is re-read first; a copy gone since the ask is reported, never
    replaced by another row."""
    from services.intent_service.todo_handlers import _batch_summary, one_copy_result

    verb = VERB_COMPLETE
    text = payload.get("line_text") or ""
    data = {"category": "execution", "action": f"{verb}_todo", "todo_group_line": scope}
    principal = str(user_id) if user_id else payload.get("user_id")
    try:
        todo_user_id = UUID(str(principal))
    except (ValueError, TypeError):
        return {
            "message": f"I need you to be logged in to {verb} to-dos. Nothing has been changed.",
            "intent_data": {**data, "error_type": "AuthenticationRequired"},
        }
    service = intent_service.todo_handlers.todo_service
    try:
        rows = await service.list_todos(user_id=todo_user_id, include_completed=True)
    except (
        Exception
    ) as e:  # silent-ok: error-logged with exc_info; honest no-op copy, nothing changed
        logger.error("todo_group_line_list_failed", error=str(e), exc_info=True)
        return {
            "message": (
                "I couldn't look up your to-dos just now, so I haven't changed anything. "
                "Try again in a moment."
            ),
            "intent_data": data,
        }
    live = {str(t.id): t for t in rows or []}
    present = [i for i in ids if i in live and not live[i].completed]
    chosen = present[:1] if scope == "one" else present
    if not chosen:
        return {
            "message": (
                f'I can\'t find "{markdown_literal(text)}" on your list anymore. '
                "Say 'show my to-dos' to see the list — nothing has been changed."
            ),
            "intent_data": {**data, "line_target_gone": True},
        }

    done: List[str] = []
    failed = []
    for tid in chosen:
        try:
            ok = await service.complete_todo(todo_id=UUID(tid), user_id=todo_user_id)
        except Exception as e:  # silent-ok: counted and reported per copy, as the batch paths do
            logger.warning("todo_group_line_item_failed", todo_id=tid, error=str(e))
            ok = None
        if ok:
            done.append(text)
        else:
            failed.append((text, "no longer there"))
    logger.info("todo_group_line_acted", verb=verb, scope=scope, done=len(done))
    if scope == "one" and len(done) == 1:
        # CXO 11-06 08:3x: one copy of a grouped line says how many are still
        # open, counted from the copies the question was armed with.
        message = one_copy_result(VERB_COMPLETE, text, len(ids) - 1)
    else:
        message = _batch_summary(done, failed, [])
    return {"message": message, "intent_data": data}


async def run_clarify_todo_group_line_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """Generic-accept landing (registered ``clarify_todo_group_line``,
    action_triggered=False): a bare "yes" answers neither one nor all, so
    re-ask and re-arm. effect: READ (nothing is written here; the act happens
    on an answered turn at the pop seam)."""
    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != GROUP_LINE_KIND or intent_service is None:
        logger.error(
            "todo_group_line_missing_or_foreign_payload",
            kind=payload.get("kind"),
            has_intent_service=intent_service is not None,
        )
        return None
    payload = await _with_fresh_line_tag(payload, user_id, intent_service)  # issue 2807
    question = _rearm(intent_service.workflow_offer_service, session_id, user_id, payload)
    return {
        "message": "Just so I get it right: " + question,
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_GROUP_LINE_WORKFLOW,
            GROUP_LINE_PENDING_FLAG: True,
        },
        "requires_clarification": True,
    }
