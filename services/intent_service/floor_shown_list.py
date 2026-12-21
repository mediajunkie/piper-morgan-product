"""Issue 2747 part 1: the floor's to-do context is the list the person saw.

Web's census (beta, 2026-12-20): two floor replies named a real row at the wrong
position ("the one at the bottom" got row 5; "the second one" got line 3). The floor was
given a slice of the person's open rows in store order, which is not the numbered,
grouped list the person was shown. A position said by the person was read against a
view the person never saw.

Arch's ruling (mail 01MAB8K7S0128FR6ER74NM2JPV), part 1, code only:

- when a numbered list was shown in this session (``last_numbered_list``, the record the
  rail binds positions against), the floor's to-do context is that list: its numbers as
  shown, grouped lines with their counts, and each line's title, due day and status
  re-read from the person's rows this turn;
- when none was shown, the context says so, and says its rows are not in the order the
  person would see.

Arch's change on review (mail 01MABAH0MP87S37WZVC7HSKWXQ): a shown list that covers fewer
open rows than the person has (a two-row pick, ten of 31) must not hide the rest. The
other open rows follow the numbered block under their own code-written header, not
numbered, from the same read, capped at the size of the slice the floor is given today.

This is grounding. It decides no meaning, reads no words of the message, and writes
nothing. On any failure the context is left as it was and neither fact is claimed.
"""

from __future__ import annotations

import dataclasses
from typing import Any, Dict, List, Optional

import structlog

logger = structlog.get_logger(__name__)

# Context keys read by the floor's formatter (``conversational_floor``).
SHOWN_LIST_KEY = "shown_todo_list"
NO_LIST_SHOWN_KEY = "no_todo_list_shown"

NO_LIST_SHOWN_FACT = (
    "  - No numbered list has been shown to the user in this conversation. The to-dos "
    "above are not numbered and are not in the order the user would see them."
)


# Issue 2747 part 2 (Arch, mail 01MAB8K7S0128FR6ER74NM2JPV; CXO's shape for the no-list
# reply, mail 01MAB8TAA4MJ97Y91ESX63V861): a position the person says resolves only
# against the list they were shown. Model input, measured under rule 7 before it landed.
# CXO's sentence for candidate 3 (mail 01MABGPASVE1QY69PEFRVS2M7W; Arch agreed,
# 01MABGR1DMDKHEVJ9PSM2CHSA5). Candidate 2 sent the person to places nobody vouched for
# (19 of 168 replies) and told them to ask again (the calendar neighbour, 3 of 3).
NO_ELSEWHERE_RULE = (
    "  - Do not tell the person where else to look, or to ask again, rephrase, retry or "
    "try a fresh request."
)
SHOWN_LIST_POSITION_RULE = (
    '  - A position the user says ("the second one", "the last one", "the one at the '
    'bottom", "number 3") refers to the line numbers of the list the user was shown, '
    "above, and to nothing else. Answer about that line, and say which line you used "
    '("line 2, ..."). If the list has no such line, say so; never pick another to-do '
    "for it. The list is in the order it was shown, which is not the order to-dos were "
    'created: "newest" and "oldest" cannot be read from it, so say that rather than '
    "pick a line."
    "\n" + NO_ELSEWHERE_RULE
)
# CXO's sentence (mail 01MABEHC2A8CG5CX4Q98GWS072). The floor quotes it; code does not
# say it, because whether a message is "position only" is the model's reading (ADR-080,
# Arch's mail 01MABEKPNBM16X1GFTB8856HG4). A change to it is CXO's.
NO_LIST_REPLY = (
    "I haven't shown you a numbered list yet, so there's no position to point at. "
    'Say "show my to-dos" and I\'ll number them.'
)
NO_LIST_POSITION_RULE = (
    "  - This one rule applies ONLY when the user's message picks out a to-do by its "
    'position or order ("the second one", "the last one", "the one at the bottom", '
    '"the top one", "number 3", "the newest one", "the oldest one"). Then do not pick '
    "a to-do for it: there is no numbered list for a position to point at. Reply with "
    f"exactly these two sentences and nothing else, with no bold and no added words: "
    f"{NO_LIST_REPLY} "
    "For every other message (a count, what is due or overdue, a to-do named by its "
    "title, anything else) answer as usual from the to-dos above, and do not mention a "
    'numbered list or "show my to-dos" at all.'
    "\n" + NO_ELSEWHERE_RULE
)


def shown_list_header(line_count: int, open_total: Optional[int], kind: Optional[str]) -> str:
    """The block's first line: what the list is, written by code. A list of reminders
    keeps its word (the per-item vocabulary rule of #1569)."""
    noun = "reminder" if "reminder" in (kind or "") else "todo"
    total = f" The user has {open_total} open to-dos in all." if open_total is not None else ""
    return (
        f"- THE NUMBERED LIST THE USER WAS SHOWN ({line_count} "
        f"{'line' if line_count == 1 else 'lines'}), numbered as the user saw it, with "
        f"each line's state read from the user's to-dos just now.{total} Call each one "
        f"a '{noun}':"
    )


def other_rows_header(shown: int, total: int) -> str:
    """The header of the unnumbered block (Arch's words, with the two counts)."""
    count = f"{total}" if shown >= total else f"{shown} of {total}"
    return (
        f"- OTHER OPEN TO-DOS, NOT IN THE LIST THE USER WAS SHOWN ({count}). They are not "
        "numbered; a position the user says never refers to these:"
    )


def _state_words(row: Dict[str, Any]) -> str:
    """One row's state in the words the pending block uses for the same facts."""
    from services.intent_service.temporal_utils import overdue_age_label

    if row.get("completed"):
        return "done"
    due = row.get("due_day") or row.get("due_date")
    proximity = row.get("deadline_proximity", "none")
    if proximity == "overdue":
        days = int(row.get("days_overdue") or 0)
        age = f", {overdue_age_label(days)}" if days > 0 else ""
        return f"open, OVERDUE, was due {due}{age}"
    if proximity == "due_today":
        return "open, due today"
    if due and proximity in ("due_this_week", "later"):
        return f"open, due {due}"
    return "open, no due date"


def render_shown_list(view: Dict[str, Any], open_total: Optional[int]) -> List[str]:
    """The block as prompt lines. ``view`` is what :func:`build_shown_list_view` made."""
    lines = [shown_list_header(len(view["lines"]), open_total, view.get("kind"))]
    for line in view["lines"]:
        copies = line["copies"]
        if not copies:
            lines.append(f"    {line['number']}. {line['text']}: no longer on the user's list")
            continue
        title = copies[0]["text"]
        if line["shown_count"] > 1:
            states = "; ".join(_state_words(c) for c in copies)
            gone = line["shown_count"] - len(copies)
            tail = f"; {gone} no longer on the list" if gone > 0 else ""
            lines.append(
                f"    {line['number']}. {title} (×{line['shown_count']} when shown), "
                f"one state per copy: {states}{tail}"
            )
        else:
            lines.append(f"    {line['number']}. {title}: {_state_words(copies[0])}")
    others = view.get("others") or []
    if others:
        lines.append(other_rows_header(len(others), int(view.get("others_total") or 0)))
        lines.extend(f"    • {row['text']}: {_state_words(row)}" for row in others)
    lines.append(SHOWN_LIST_POSITION_RULE)
    return lines


async def build_shown_list_view(
    session_id: Any, user_id: Any, others_cap: int = 0
) -> Optional[Dict[str, Any]]:
    """The last numbered list this session showed, with every line's rows re-read now.

    ``others`` holds the open rows that are on no shown line, in the order the read
    returned them, at most ``others_cap`` of them; ``others_total`` is how many there
    are. One read serves both (HOST's condition): no second read by ids.

    ``None`` when no list was shown. Raises on a failed read: the caller claims nothing.
    """
    from uuid import UUID

    from services.intent_service.context_assembler import _resolve_user_today, _todo_to_dict
    from services.intent_service.conversation_context import get_or_create_context
    from services.todo.todo_management_service import TodoManagementService

    shown = get_or_create_context(str(session_id), user_id=str(user_id)).last_numbered_list
    ids = [str(i) for i in (getattr(shown, "ids", None) or [])]
    if not ids:
        return None
    rows = await TodoManagementService().list_todos(
        user_id=UUID(str(user_id)), include_completed=True
    )
    user_today, user_zone = await _resolve_user_today(str(user_id))
    by_id = {str(t.id): t for t in rows or []}
    groups = [[str(i) for i in g] for g in (getattr(shown, "groups", None) or [])]
    if len(groups) != len(ids):
        groups = [[i] for i in ids]
    texts = list(getattr(shown, "texts", None) or [])
    lines = []
    for n, (first_id, group) in enumerate(zip(ids, groups), 1):
        copies = [
            {
                **_todo_to_dict(by_id[i], user_today, user_zone),
                "completed": bool(by_id[i].completed),
            }
            for i in (group or [first_id])
            if i in by_id
        ]
        lines.append(
            {
                "number": n,
                "text": texts[n - 1] if n - 1 < len(texts) else "",
                "shown_count": len(group or [first_id]),
                "copies": copies,
            }
        )
    on_a_line = {i for group in groups for i in group} | set(ids)
    other_rows = [t for t in rows or [] if not t.completed and str(t.id) not in on_a_line]
    others = [
        {**_todo_to_dict(t, user_today, user_zone), "completed": False}
        for t in other_rows[: max(others_cap, 0)]
    ]
    return {
        "kind": getattr(shown, "kind", None),
        "lines": lines,
        "others": others,
        "others_total": len(other_rows),
    }


async def with_shown_list_view(ctx: Any) -> Any:
    """Called once by the floor before it writes its prompt. Returns ``ctx`` with the
    shown list, or the no-list fact, added to a COPY of its domain context (the gathered
    dict is never mutated). Acts only when the turn carries the to-do context at all.
    Never raises: a failed read leaves ``ctx`` as it was."""
    domain = getattr(ctx, "domain_context", None)
    session_id, user_id = getattr(ctx, "session_id", None), getattr(ctx, "user_id", None)
    if not isinstance(domain, dict) or "pending_todos" not in domain:
        return ctx
    from services.intent_service.unrun_query_action import MARKER as UNRUN_QUERY_MARKER

    if domain.get(UNRUN_QUERY_MARKER):
        # Issues 2683 and 2698: that turn's directive describes the PENDING TODOS block
        # by name and by count, in words that were measured. It is left as gathered.
        return ctx
    if not session_id or not user_id:
        return ctx
    try:
        gathered = domain.get("pending_todos")
        cap = len(gathered) if isinstance(gathered, list) else 0
        view = await build_shown_list_view(session_id, user_id, others_cap=cap)
    except Exception as e:  # silent-ok: logged; the context is left as gathered
        logger.warning("floor_shown_list_failed", error=type(e).__name__, session_id=session_id)
        return ctx
    added = {SHOWN_LIST_KEY: view} if view is not None else {NO_LIST_SHOWN_KEY: True}
    logger.info(
        "floor_shown_list_attached",
        session_id=session_id,
        shown=view is not None,
        lines=len(view["lines"]) if view else 0,
        others=len(view["others"]) if view else 0,
    )
    return dataclasses.replace(ctx, domain_context={**domain, **added})
