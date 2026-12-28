"""Interim one-item cap on todo/reminder deletes (issue 2019).

xian's ruling (2026-10-14): no irreversible bulk delete until soft delete with
undo exists (issue 2021; Arch's design note
``docs/internal/architecture/design-records/design-note-todo-soft-delete-undo-2026-10-14.md``
holds the exit criteria that lift this cap). PPM's interim (B), Arch's
placement: the cap lives in the DELETE HANDLERS, not the router allowlist, so
every way into a delete gets it.

When the RESOLVED set has more than one item, Piper arms no delete carrier,
deletes nothing, and answers with CXO's capped copy (the issue's copy comment,
2026-10-14), which names the items in the order the user sees them and ends
on the same "Nothing has been changed." the N5 decline uses. A single delete
keeps its existing named confirm; mark done on a bulk set stays uncapped.

#2318 (CXO 11-07 09:23; Arch 09:24, mechanism): where the cap can bind an answer,
it asks an ARMED question instead (``delete_todo_pick.capped_pick_question``, the
#1987 pick over the capped lines, labelled as the person saw them), so "2" or the
name reaches the single-line confirm. Where nothing can be armed (no session or
store), CXO's 11:05 floor: a true statement and no question (the 10-14 closing
instruction is retired everywhere).

The copy lives HERE, in one place; every capped site calls
:func:`capped_delete_reply`. Callers (see the issue-2019 session log for the
full entry-path map): ``todo_handlers.handle_delete_todo_targets`` (ask and
confirmed re-entry; the ``clear_todos`` re-entries land here),
``delete_todo_pick.handle_delete_todo_pick_turn`` (an answer naming several
candidates), and ``reminder_clear``'s bulk-delete arms (explicit bulk,
variant 3, the verb answer, the ALWAYS_ASK this-time branch, the correction
turn) plus its confirmed sink ``run_clear_reminders_delete_workflow``.
"""

from __future__ import annotations

from typing import Any, Optional, Sequence

# The most items one delete may touch while the cap holds. Lifted (with this
# module) once soft delete + undo is live (issue 2021).
DELETE_CAP = 1

# Issue 2744 (CXO): the capped reply lists ten rows at most, as every other list; the
# rest are counted in "…and N more.". The recorded numbered list is the rows shown.
CAPPED_LIST_ROWS = 10

# intent_data marker on every capped turn (observability; tests pin it).
DELETE_CAPPED_FLAG = "delete_capped"


def exceeds_delete_cap(count: int) -> bool:
    """True when a resolved delete set is larger than the cap allows."""
    return count > DELETE_CAP


def capped_delete_reply(
    texts: Sequence[str], noun: str = "reminder", copies: Optional[Sequence[int]] = None
) -> str:
    """CXO's capped reply, verbatim, with the resolved items numbered 1..N in
    the order the user sees them. ``noun`` is the kind word the calling path
    already uses ("reminder" or "todo"). ``copies`` (#2219, CXO 11-06 09:16): an
    item that is one copy of a grouped list line shows the line's count as the
    list showed it, ``"review prs" (×3)``; 1 or absent shows no count."""
    # Issue 2655 (CXO 2026-12-12): ``noun`` is a key; the word a person reads comes
    # from ``noun_word`` ("to-do", with the hyphen).
    from services.intent_service.reminder_copy import markdown_literal, noun_word, overflow_line

    word = noun_word(noun)
    counts = list(copies) if copies is not None else [1] * len(texts)
    shown = list(zip(texts, counts))[:CAPPED_LIST_ROWS]
    lines = [f"I can delete one {word} at a time for now. You asked about these:"]
    lines += [
        # Issue 2886: the title as typed.
        f'{i}. "{markdown_literal(text)}"' + (f" (×{n})" if n > 1 else "")
        for i, (text, n) in enumerate(shown, 1)
    ]
    if len(texts) > len(shown):  # issue 2744
        lines.append(overflow_line(len(texts) - len(shown)))
    # Blank line before the instruction: the chat page renders Markdown, and a
    # line straight after a list item would render inside it (#2002).
    # #2318 (CXO 11-07 11:05): with nothing armed the reply asks nothing; it ends on a
    # true statement (the retired 10-14 line was an instruction with no arm behind it).
    return (
        "\n".join(lines)
        + "\n\nNothing has been changed. "
        + f'Ask me to delete one by name, like "delete {word} call mom".'
    )


def remember_capped_list(
    session_id: Optional[str],
    principal: Any,
    ids: Sequence[Any],
    texts: Sequence[str],
    kind: str,
) -> None:
    """Record the capped list as the session's last NUMBERED list, so the
    user's follow-up ("delete the first one") binds against the numbers they
    were just shown. Context only: this arms nothing. Best-effort, like every
    other numbered-list write."""
    from services.intent_service.todo_handlers import TodoIntentHandlers

    TodoIntentHandlers._remember_numbered_list(
        session_id,
        principal,
        kind,
        [str(i) for i in ids][:CAPPED_LIST_ROWS],  # issue 2744: the rows shown
        list(texts)[:CAPPED_LIST_ROWS],
    )
