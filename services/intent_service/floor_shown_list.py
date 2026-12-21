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
    return lines


async def build_shown_list_view(session_id: Any, user_id: Any) -> Optional[Dict[str, Any]]:
    """The last numbered list this session showed, with every line's rows re-read now.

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
    return {"kind": getattr(shown, "kind", None), "lines": lines}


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
        view = await build_shown_list_view(session_id, user_id)
    except Exception as e:  # silent-ok: logged; the context is left as gathered
        logger.warning("floor_shown_list_failed", error=type(e).__name__, session_id=session_id)
        return ctx
    added = {SHOWN_LIST_KEY: view} if view is not None else {NO_LIST_SHOWN_KEY: True}
    logger.info(
        "floor_shown_list_attached",
        session_id=session_id,
        shown=view is not None,
        lines=len(view["lines"]) if view else 0,
    )
    return dataclasses.replace(ctx, domain_context={**domain, **added})
