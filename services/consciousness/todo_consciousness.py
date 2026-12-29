"""
Consciousness Wrapper for Todo/List Responses

Transforms todo data into conscious narrative expression.
Part of Phase 3: Proof of Concept Transforms (#407)

Uses the consciousness injection framework to apply standup patterns
to todo responses, making them feel like Piper is present and aware.

Issue: #407 MUX-VISION-STANDUP-EXTRACT
ADR: ADR-056 Consciousness Expression Patterns
"""

import functools
from contextvars import ContextVar
from datetime import date, datetime, timedelta, timezone, tzinfo
from typing import Any, Awaitable, Callable, List, Optional, Tuple

import structlog

from services.consciousness.validation import validate_mvc
from services.domain.models import Todo

logger = structlog.get_logger(__name__)


def format_todo_list_conscious(
    todos: List[Todo],
    include_completed: bool = False,
    user_today: Optional[date] = None,
    user_zone: Optional[tzinfo] = None,
) -> str:
    """The "show my todos" reply: the empty-list line, or the grouped list (#2219).

    #2219 (CXO 10-30) replaced the narrative ("I checked your todo list - looks like
    quite a bit going on … The first one is 'review prs'. Then there's 'review prs'.")
    that read repeats out one by one and never showed the list.
    """
    if not todos:
        return _format_empty_list_conscious()
    # #2219 (CXO): "show my todos" shows the list, with identical items grouped, never
    # one sentence per repeat.
    return format_todo_list_grouped(
        todos, include_completed=include_completed, user_today=user_today, user_zone=user_zone
    )


def _todo_is_done(todo: Todo) -> bool:
    return bool(getattr(todo, "completed", False) or getattr(todo, "status", "") == "completed")


# Issue 2794 (Arch 2026-12-24, 01MAMRQ2AT and 01MAMSH1CX): the person's today and
# zone for THIS turn. One setter: the intent layer's to-do load
# (``services/intent_service/person_day_todos.py``) sets it the first time a turn
# loads a person's rows. One resetter: :func:`resets_turn_day` on the function that
# processes a chat turn. Every place that groups or words a list line in the turn
# reads this one value, so the lines a reply shows and the lines it records cannot
# disagree. A read while it is unset uses UTC and logs one WARNING naming the
# reading site, so a path that never loaded through the setter shows in the logs.
_TURN_DAY: ContextVar[Optional[Tuple[date, tzinfo]]] = ContextVar(
    "todo_list_turn_day", default=None
)


def set_turn_day(user_today: date, user_zone: tzinfo) -> None:
    """Record the person's today and zone for the rest of this turn."""
    _TURN_DAY.set((user_today, user_zone))


def turn_day_is_set() -> bool:
    return _TURN_DAY.get() is not None


def turn_day() -> Tuple[Optional[date], Optional[tzinfo]]:
    """``(today, zone)`` as this turn resolved them, or ``(None, None)``."""
    held = _TURN_DAY.get()
    return held if held is not None else (None, None)


def resets_turn_day(turn: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    """Decorator for the function that processes one chat turn: the holder starts
    unset and is put back in a ``finally``, so a turn that raises cannot leave one
    person's day behind for the next turn on the same task."""

    @functools.wraps(turn)
    async def _turn(*args: Any, **kwargs: Any) -> Any:
        token = _TURN_DAY.set(None)
        try:
            return await turn(*args, **kwargs)
        finally:
            _TURN_DAY.reset(token)

    return _turn


def _zone_for(site: str) -> tzinfo:
    """This turn's zone for a dated row, or UTC with a WARNING that names only the
    reading site (no title, no date, no person)."""
    zone = turn_day()[1]
    if zone is None:
        logger.warning("todo_list_turn_day_unset", site=site)
        return timezone.utc
    return zone


def due_day(todo: Any, user_zone: Optional[tzinfo] = None, site: str = "due_day") -> Optional[date]:
    """Issue 2794: the calendar day a list line shows for a to-do, or ``None`` for an
    undated one. The person's own day (``due_day_of``, issue 2722): the zone given,
    else this turn's (:func:`turn_day`), else UTC. This is the ONE source for both the line's words (:func:`due_tag`) and
    the list's grouping (:func:`group_todo_lines`), so two rows are one line exactly
    when a person would see the same title and the same date (Arch 2026-12-24,
    01MAMP7NZ2)."""
    from services.intent_service.temporal_utils import due_day_of

    due = getattr(todo, "due_date", None)
    if not isinstance(due, datetime):
        return None
    return due_day_of(due, user_zone or _zone_for(site))


def short_date(day: date, this_year: Optional[int] = None) -> str:
    """``Thu, Dec 24`` (CXO, issue 2794), with the year only when it is not the year
    on the person's clock (the rule ``said_date`` follows, issue 2524)."""
    said = f"{day:%a}, {day:%b} {day.day}"
    if this_year is not None and day.year != this_year:
        said = f"{said}, {day.year}"
    return said


def due_tag(
    todo: Any, user_today: Optional[date] = None, user_zone: Optional[tzinfo] = None
) -> str:
    """Issue 2794 (CXO acceptance rows 1, 2 and 6): the due date after a list line's
    title, or nothing for an undated to-do. ``(due today)``, ``(due tomorrow)``,
    ``(due Thu, Dec 24)``, ``(overdue, was due Mon, Dec 21)``. The day is
    :func:`due_day`'s. A done to-do is never called overdue (CXO: the date is a
    record). A dated to-do ALWAYS gets a tag, so two lines that differ only by date
    never read the same: when the person's today is not known, the plain date with
    its year and no relative word."""
    day = due_day(todo, user_zone, site="due_tag")
    if day is None:
        return ""
    if user_today is None:
        user_today = turn_day()[0]
    if user_today is None:
        return f" (due {short_date(day)}, {day.year})"
    said = short_date(day, user_today.year)
    if _todo_is_done(todo):
        return f" (due {said})"
    if day < user_today:
        return f" (overdue, was due {said})"
    if day == user_today:
        return " (due today)"
    if day == user_today + timedelta(days=1):
        return " (due tomorrow)"
    return f" (due {said})"


def group_todo_lines(todos: List[Todo], user_zone: Optional[tzinfo] = None) -> List[List[Todo]]:
    """#2219: the list's LINES, one per distinct (text, done, due) in the list's order,
    each holding every copy in list order. The reply numbers these lines and
    ``handle_list_todos`` records them (CXO 11-06 07:35: numbers count lines, not
    copies), so the render and the ordinals read one grouping.

    Issue 2794 (CXO acceptance row 3): rows are one line only when the title AND the
    due date a person would see are the same (:func:`due_day`, in ``user_zone``); no
    line hides a date by grouping, and no two lines show the same title and date.
    Every caller that numbers or records lines passes the same zone the render uses."""
    groups: List[List[Todo]] = []
    index: dict = {}
    for todo in todos:
        key = (todo.text, _todo_is_done(todo), due_day(todo, user_zone, site="group_todo_lines"))
        if key not in index:
            index[key] = len(groups)
            groups.append([])
        groups[index[key]].append(todo)
    return groups


def format_todo_list_grouped(
    todos: List[Todo],
    include_completed: bool = False,
    header: Optional[str] = None,
    user_today: Optional[date] = None,
    user_zone: Optional[tzinfo] = None,
) -> str:
    """#2219 (CXO 10-30): the list itself. ``You have 13 open todos. Here they are:``,
    then one line per distinct item in the list's order (priority, then oldest first),
    repeats grouped as ``review prs (×3)``. An item keeps its priority note; a done one
    says so. One line shown reads ``Here it is:`` (CXO 11-06 07:23). The lines are
    numbered, done lines too (CXO 11-06 07:35), so "the first one" can name a line.
    ``header`` (#2301): another first line over the same numbered lines.
    Issue 2794: a dated line says its date after the title (:func:`due_tag`), in the
    person's own day, given ``user_today`` and ``user_zone``."""
    from services.intent_service.reminder_copy import markdown_literal

    groups = group_todo_lines(todos, user_zone)
    open_count = sum(1 for t in todos if not _todo_is_done(t))
    done_count = len(todos) - open_count
    noun = "to-do" if open_count == 1 else "to-dos"  # issue 2655: the shown word
    here = "Here it is:" if len(groups) == 1 else "Here they are:"
    if include_completed and done_count:
        # CXO's form (#2219, ruled 11-05 19:25).
        count_header = f"You have {open_count} open {noun} and {done_count} done. {here}"
    else:
        count_header = f"You have {open_count} open {noun}. {here}"
    lines = [header if header is not None else count_header]
    for number, group in enumerate(groups, 1):
        first = group[0]
        # Issue 2894 (Web's served finding, 2026-12-29): the title is the person's
        # text, written with no quotation marks, so it is escaped here.
        line = f"{number}. {markdown_literal(first.text)}{due_tag(first, user_today, user_zone)}"
        if len(group) > 1:
            line += f" (×{len(group)})"
        if first.priority == "urgent":
            line += " (urgent)"
        elif first.priority == "high":
            # CXO 11-06: the Todos page names this level "High".
            line += " (high)"
        if _todo_is_done(first):
            line += " ✓ done"
        lines.append(line)
    return "\n".join(lines)


def format_next_todo_line(open_todos: List[Todo]) -> str:
    """#2219 (CXO 11-05 20:47, kept 11-06): the one next todo, the first open row in
    the list's own order, with its repeats counted.

    ``Your next todo is "review prs" (×3). Say "show my todos" for the rest.``"""
    from services.intent_service.reminder_copy import markdown_literal

    first = open_todos[0]
    copies = sum(1 for t in open_todos if t.text == first.text)
    repeat = f" (×{copies})" if copies > 1 else ""
    return f'Your next to-do is "{markdown_literal(first.text)}"{repeat}. Say "show my to-dos" for the rest.'


def format_completed_todos(done_todos: List[Todo]) -> str:
    """#2295 (CXO 11-06 07:35): only the completed todos, never "open"."""
    if not done_todos:
        return "You haven't completed any to-dos yet."
    groups: List[List[Todo]] = []
    index: dict = {}
    for todo in done_todos:
        if todo.text not in index:
            index[todo.text] = len(groups)
            groups.append([])
        groups[index[todo.text]].append(todo)
    count = len(done_todos)
    noun = "to-do" if count == 1 else "to-dos"  # issue 2655: the shown word
    here = "Here it is:" if len(groups) == 1 else "Here they are:"
    # Issue 2885: the list through the one helper (a Markdown list the chat page renders).
    from services.intent_service.reminder_copy import listed

    return listed(
        f"You have {count} completed {noun}. {here}",
        [group[0].text for group in groups],
        suffixes=[(f" (×{len(group)})" if len(group) > 1 else "") + " ✓" for group in groups],
    )


def format_todo_created_conscious(
    todo: Todo, due_date: Any = None, this_year: Optional[int] = None, today: Any = None
) -> str:
    """The confirmation for one todo added to no project: one sentence, with the title.

    Issue 2427 (CXO 2026-11-23, 01M852NDAN): "I've added 'confirm the caterer' to your
    list." It is the attach line's voice ("I've added 'book the venue' to Launch.").
    Before this it was three sentences: the fact, the fact again with the title, and a
    closing offer that nothing armed. A priority the person gave is still said, in the
    same sentence.
    """
    from services.intent_service.reminder_copy import markdown_literal

    priority_note = ""
    if todo.priority != "medium":
        priority_note = f", and I've marked it as {todo.priority} priority"
    if due_date is not None:
        # Issue 2524 (CXO 2026-12-18, 01MA4RGHWY): "to-dos" in this line, the date said
        # as a date so a wrong read shows at once, never a time of day, never "reminder".
        return f"I've added '{markdown_literal(todo.text)}' to your to-dos, {due_words(due_date, this_year, today)}{priority_note}."
    # Issue 2797 (CXO 2026-12-23, mails 01MAJPZSA657YRV50AFKARJ1QB and
    # 01MAJQQ63BZC7BT9REZFZXBYM6): "to your to-dos", the dated line's noun. One thing,
    # one name. It was "to your list" (issue 2427).
    return f"I've added '{markdown_literal(todo.text)}' to your to-dos{priority_note}."


def said_date(due_date: Any, this_year: Optional[int] = None) -> str:
    """A due date as a person reads it: "Saturday, December 19". The value is a calendar
    date at 00:00 UTC (issue 2524), so its own year, month and day are the date.

    CXO (2026-12-18, 01MA4V18ZD): the year is said when the date is not in the person's
    current year ("Friday, January 8, 2027"), and only then. ``this_year`` is the year
    on the person's clock; without it the year is not said."""
    said = f"{due_date:%A}, {due_date:%B} {due_date.day}"
    if this_year is not None and due_date.year != this_year:
        said = f"{said}, {due_date.year}"
    return said


def due_words(due_date: Any, this_year: Optional[int] = None, today: Any = None) -> str:
    """The due date as a create reply says it: "due Saturday, December 19", or, when
    the day is already past on the person's calendar, "overdue, was due Sunday,
    December 20" (issue 2855, CXO 2026-12-26: the list's own words for such a row).
    ``today`` is the date on the person's clock; without it the day is never called
    overdue. The value is an all-day date at 00:00 UTC, so its own date is the day."""
    said = said_date(due_date, this_year)
    day = due_date.date() if hasattr(due_date, "hour") else due_date
    if today is not None and day < today:
        return f"overdue, was due {said}"
    return f"due {said}"


def with_due_clause(
    sentence: str, due_date: Any, this_year: Optional[int] = None, today: Any = None
) -> str:
    """``sentence`` with ", due Saturday, December 19" before its closing full stop, or
    unchanged when there is no due date (issue 2524). A day already past is said as
    overdue (``due_words``, issue 2855)."""
    if due_date is None:
        return sentence
    body = sentence[:-1] if sentence.endswith(".") else sentence
    return f"{body}, {due_words(due_date, this_year, today)}."


def format_todo_completed_conscious(todo: Todo) -> str:
    """
    Format todo completion with consciousness.

    Transforms from:
        "✓ Completed: Review PR"

    To:
        "Nice - I've marked 'Review PR' as done. Good progress!"

    CXO ruling 2026-10-05: the closing "What's next on your list?" was an
    unarmed question (nothing resolved a reply to it) and read oddly after a
    multi-item ask; the warmth stays, the question goes.
    """
    from services.intent_service.reminder_copy import markdown_literal

    return f"Nice - I've marked '{markdown_literal(todo.text)}' as done. Good progress!"


def format_todo_deleted_conscious(todo_text: str) -> str:
    """
    Format todo deletion with consciousness.

    Transforms from:
        "✓ Removed: Review PR"

    To:
        "I've removed 'Review PR' from your list. If that was a mistake,
         just add it again. Anything else you need?"
    """
    from services.intent_service.reminder_copy import markdown_literal

    return (
        f"I've removed '{markdown_literal(todo_text)}' from your list. "
        "If that was a mistake, just add it again. Anything else you need?"
    )


def format_next_todo_conscious(todo: Todo, total_count: int) -> str:
    """
    Format "next todo" response with consciousness.

    Transforms from:
        "Your next todo: 🔴
         Review PR
         Due: 2026-01-25"

    To:
        "Looking at your list, I'd suggest tackling 'Review PR' next -
         it's marked urgent and due on January 25th. You have 5 other
         items after this one. Does that priority feel right?"
    """
    from services.intent_service.reminder_copy import markdown_literal

    sections = []

    # Opening with source attribution
    sections.append("Looking at your list, I'd suggest tackling")

    # The todo with context
    priority_context = ""
    if todo.priority == "urgent":
        priority_context = " - it's marked urgent"
    elif todo.priority == "high":
        priority_context = " - it's high priority"

    due_context = ""
    if todo.due_date:
        due_context = f" and due on {todo.due_date.strftime('%B %d')}"

    sections[0] += f" '{markdown_literal(todo.text)}' next{priority_context}{due_context}."

    # Remaining context
    remaining = total_count - 1
    if remaining > 0:
        item_word = "item" if remaining == 1 else "items"
        sections.append(f"You have {remaining} other {item_word} after this one.")

    # Dialogue invitation
    sections.append("Does that priority feel right?")

    return " ".join(sections)


def _format_empty_list_conscious() -> str:
    """Format empty todo list with consciousness.

    Issue #1096 slice 2 (Pattern-073 discipline): drop "your mind is clear" —
    the system knows the DB returned zero matching todos, not that the user's
    mind is clear (a categorical claim that goes beyond verified knowledge).
    """
    return (
        "I checked your to-do list and it's empty. "
        "If you want to capture something, just say 'add to-do: [your task]'. "
        "Or I can help you think about what might need attention."
    )


def _fix_mvc_gaps(narrative: str, mvc_result) -> str:
    """Fix any missing MVC requirements."""
    fixed = narrative

    if "identity" in mvc_result.missing:
        fixed = "I took a look at your to-dos. " + fixed

    if "uncertainty" in mvc_result.missing:
        # Add "looks like" if not present
        fixed = fixed.replace("you have", "it looks like you have", 1)

    if "invitation" in mvc_result.missing:
        fixed = fixed.rstrip(".") + ". Anything you'd like me to adjust?"

    if "attribution" in mvc_result.missing:
        fixed = "Looking at your to-do list, " + fixed

    return fixed


def format_todos_created_conscious(todos: list) -> str:
    """#2094: several todos from one message, every one named.

    "I've added 3 to-dos: 'draft brief', 'book venue' and 'send invites'."

    Issue 2427 (CXO 2026-11-23, 01M853ANMP): it ends there, as the one-todo line does.
    The closing "Let me know if you want to adjust anything." offered what nothing armed.
    """
    from services.intent_service.reminder_copy import markdown_literal

    names = [f"'{markdown_literal(t.text)}'" for t in todos]
    if len(names) == 1:
        joined = names[0]
    else:
        joined = ", ".join(names[:-1]) + " and " + names[-1]
    # Issue 2797 (CXO 2026-12-23, mail 01MAJQQ63BZC7BT9REZFZXBYM6): no "to your list";
    # "to-dos to your to-dos" would not read.
    return f"I've added {len(todos)} to-dos: {joined}."
