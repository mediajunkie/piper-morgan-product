"""A fresh "complete the overdue one" is a description of a row, never a title.

Concept: docs/internal/architecture/current/intent-routing-stack.md (the complete
road). Issue 2864 change A (Arch, mail 01MATWJBW0AD6ECNGKARFNFRZG; CXO's words,
mail 01MATWFYA3KA9VKA82E7ZDBXG6).

Served on beta 9b0959cbdc: "complete the overdue one", said with no pick armed, was
read as the name ``overdue one`` and matched the to-do "zz throwaway one" by the
word ``one``; the reply asked about a row that was not overdue.

The guard here only shrinks: a complete whose message, or whose one router name,
is the crisp overdue ask the pick's answer turn already reads
(``reminder_clear._asks_for_overdue``; no new pattern) is never name-matched to a
title. What the person gets instead depends on how many list lines are overdue on
their own day, read the way the list reads it (``due_day`` and ``group_todo_lines``):

- none: CXO's statement, and nothing changes;
- exactly one: the caller's own one-row confirm, bound by id (this module hands the
  row back; it arms nothing for it);
- several: the armed complete pick over the overdue lines only.

Nothing here writes. Every branch ends in a statement or a question.
"""

from dataclasses import dataclass
from typing import Any, List, Optional

import structlog

logger = structlog.get_logger()

#: CXO's words (mail 01MATWFYA3KA9VKA82E7ZDBXG6), verbatim.
NONE_OVERDUE_LINE = "None of your to-dos is overdue."


def several_overdue_opening(count: int) -> str:
    """CXO's preferred opening for the pick over the overdue lines (same mail): the
    count, then the builder's own question after the rows."""
    return f"You have {count} overdue to-dos."


@dataclass
class OverdueReference:
    """What a fresh overdue ask resolved to. ``row`` is set only for ``kind == "one"``
    on a line with a single copy: the caller asks its own one-row confirm about it.
    Otherwise ``reply`` is the whole turn, and ``armed`` says a question is pending."""

    kind: str  # "none" | "one" | "several"
    row: Any = None
    reply: Optional[str] = None
    armed: bool = False


#: Issue 2870 (Arch, mail 01MAWAGGXGXSAFN5NX2K5BD8H1): the closed list of endings a
#: fresh complete may carry after the overdue ask ("mark the overdue one as done").
#: Literal suffixes, longest first so "as done" is taken before "done". Not a pattern.
COMPLETION_TAILS = ("as completed", "as complete", "as finished", "as done", "done")
_END_PUNCTUATION = ".!?,;: "
_ARTICLES = frozenset({"the", "a", "an"})


def without_completion_tail(message: Optional[str]) -> Optional[str]:
    """``message`` with one closing completion tail removed, or ``None`` when it ends
    with none. Read after the end punctuation is dropped, whatever the case; the tail
    must be its own words ("undone" is not "done")."""
    text = (message or "").strip().rstrip(_END_PUNCTUATION).casefold()
    for tail in COMPLETION_TAILS:
        if text.endswith(" " + tail):
            return text[: -len(tail)].rstrip()
    return None


def with_leading_article(name: Optional[str]) -> Optional[str]:
    """A router name that starts with "overdue" and holds no article, with "the" put
    in front ("overdue one" becomes "the overdue one"); else ``None``. The router
    drops the article from the person's words; the test that decides is unchanged."""
    words = (name or "").strip().casefold().split()
    if not words or words[0] != "overdue" or _ARTICLES.intersection(words):
        return None
    return "the " + " ".join(words)


def asks_for_overdue_row(message: Optional[str], names: Optional[List[str]] = None) -> bool:
    """The person's whole message, or the single name the router lifted from it, is
    the crisp overdue ask. ``names`` are router name targets with ``name:`` removed;
    more than one target is not this ask (the router's own resolver runs).

    Issue 2870, on this fresh ask only (the armed picks read
    ``reminder_clear._asks_for_overdue`` themselves and are not changed): the message
    is read once more with a closing completion tail removed
    (:func:`without_completion_tail`), and the one router name once more with "the"
    in front (:func:`with_leading_article`). ``_asks_for_overdue`` still decides.

    "complete the overdue report" and "mark file the overdue report as done" are
    False: they only mention overdue, and are matched as names as before."""
    from services.intent_service.reminder_clear import _asks_for_overdue

    if _asks_for_overdue(message or ""):
        return True
    untailed = without_completion_tail(message)
    if untailed is not None and _asks_for_overdue(untailed):
        return True
    if not names or len(names) != 1:
        return False
    name = names[0] or ""
    if _asks_for_overdue(name):
        return True
    with_article = with_leading_article(name)
    return with_article is not None and _asks_for_overdue(with_article)


def router_name_targets(targets: List[str]) -> List[str]:
    """The router's targets as bare names when every one is a ``name:`` token; else
    ``[]`` (a number, a range, ``all`` and ``last`` are not names)."""
    names: List[str] = []
    for raw in targets or []:
        tok = (raw or "").strip().strip("\"'“”‘’").strip()
        if not tok.lower().startswith("name:"):
            return []
        names.append(tok[5:].strip().strip("\"'“”‘’"))
    return names


async def overdue_lines(todos: List[Any], user_id: Any) -> List[List[Any]]:
    """The open list lines that are overdue on the person's own day, in list order.
    The day and zone are the pick answer turn's (``reminder_clear.answer_day``); a
    line is overdue by the rule its own tag uses (``due_tag``: its due day is before
    today), so this count and the list cannot disagree."""
    from services.consciousness.todo_consciousness import due_day, group_todo_lines
    from services.intent_service.overdue_line_offer import _zone_and_today
    from services.intent_service.reminder_clear import answer_day

    today, zone = await answer_day(user_id, "todo")
    zone, today = _zone_and_today(today, zone)
    lines = []
    for line in group_todo_lines(list(todos or []), zone):
        day = due_day(line[0], zone, site="overdue_reference")
        if day is not None and day < today:
            lines.append(line)
    return lines


async def resolve_overdue_reference(
    handlers: Any,
    todos: List[Any],
    message: str,
    session_id: Optional[str],
    user_id: Any,
    principal: Any,
    offer_service: Any,
) -> OverdueReference:
    """Answer a fresh overdue ask on a complete (see the module docstring). The caller
    has already decided the turn is one (:func:`asks_for_overdue_row`) and passes the
    open to-dos it read. ``handlers`` is the ``TodoIntentHandlers`` in force: its
    existing builders ask the questions."""
    lines = await overdue_lines(todos, user_id)
    logger.info("overdue_reference_resolved", overdue_lines=len(lines), session_id=session_id)
    if not lines:
        return OverdueReference(kind="none", reply=NONE_OVERDUE_LINE)
    if len(lines) == 1:
        line = lines[0]
        if len(line) == 1:
            return OverdueReference(kind="one", row=line[0])
        # One overdue line holding identical copies: the list's one-or-all question.
        reply, armed = handlers._ask_group_line(
            "complete",
            line,
            "todos",
            message,
            session_id,
            offer_service,
            principal,
            others=list(todos or []),
        )
        return OverdueReference(kind="one", reply=reply, armed=armed)
    reply, armed = handlers._no_list_ordinal_pick(
        [t for line in lines for t in line],
        "todo",
        "complete",
        "",
        message,
        session_id,
        principal,
        offer_service,
        opening=several_overdue_opening(len(lines)),
    )
    return OverdueReference(kind="several", reply=reply, armed=armed)
