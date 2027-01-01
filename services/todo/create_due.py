"""The ONE place that decides a to-do create's due date (goal 1, step 0; issue 2945).

Design: ``docs/internal/architecture/current/todo-create-due-decision-design-arch-2027-01-01.md``
and its Addendum 1 (Arch's six rulings). Every chat create route asks here and nothing
else decides: the direct create, the create entry's project questions, the consent
question that shows a date, and the answer turns that write what a question bound.

The order, written once:

1. ``bound``: a record an earlier question armed. Whatever it bound is stored, a date
   or none, and nothing else is read: no words, no reader, no clock (issues 2304, 2797
   and 2820).
2. The router's due words, when they READ as a date (``read_router_due_date``, the
   store's reading since issue 2937), under the honesty guard and only beside a title
   of the router's own (issue 2524). The person's zone decides which date.
3. The reader's due words (issue 2810), only when the router read none. They are read
   by ``read_due_date``, never by the router's reader, whose bare weekday and ordinal
   rule is for the router's slot only.
4. Nothing.

When both the router and the reader read a date and the two differ, the router's
stands and ``reader_due_overruled`` is true. When the reader was asked, the router read
a date and the reader has none, ``reader_refused`` is true: its pieces are refused and
today's path goes on.

The function is synchronous. A caller fetches the person's zone and passes it in.
"""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Mapping, Optional, Tuple

from services.intent_service.temporal_utils import (
    _anchor_now,
    read_due_date,
    read_router_due_date,
)

SOURCE_BOUND = "bound"
SOURCE_ROUTER = "router"
SOURCE_READER = "reader"
SOURCE_NONE = "none"


@dataclass(frozen=True)
class CreateDueInputs:
    """Everything a create route knows about the due date, and nothing else.

    ``bound`` is the record an earlier question armed, or None. ``reader_due`` is the
    reader's own due WORDS, or None; ``reader_asked`` says whether the reader ran on
    this turn at all (false on every route until issue 2810 is served).
    ``person_today`` is the date on the person's clock when the caller knows it."""

    router_args: Any
    bound: Any
    reader_due: Any
    reader_asked: bool
    message: str
    user_tz: Optional[str]
    person_today: Optional[date]


@dataclass(frozen=True)
class CreateDue:
    """The decision. ``due`` is the calendar day at 00:00 UTC, as a to-do stores it, or
    None. ``this_year`` is the year on the person's clock when the date was decided
    (the reply says a date's year when it differs), None with no date."""

    due: Optional[datetime]
    this_year: Optional[int]
    source: str
    reader_refused: bool = False
    reader_due_overruled: bool = False


def decide_create_due(inputs: CreateDueInputs) -> CreateDue:
    """The due date a to-do create stores and says, and where it came from."""
    bound = inputs.bound
    if isinstance(bound, Mapping) and bound:
        due, year = _bound_due(bound)
        return CreateDue(due=due, this_year=year, source=SOURCE_BOUND)

    router_due = _router_due(inputs.router_args, inputs.message or "", inputs.user_tz)
    reader_due = _reader_due(inputs.reader_due, inputs.user_tz)
    if router_due is not None:
        return CreateDue(
            due=router_due,
            this_year=_this_year(inputs),
            source=SOURCE_ROUTER,
            reader_refused=bool(inputs.reader_asked) and reader_due is None,
            reader_due_overruled=reader_due is not None and reader_due != router_due,
        )
    if reader_due is not None:
        return CreateDue(due=reader_due, this_year=_this_year(inputs), source=SOURCE_READER)
    return CreateDue(due=None, this_year=None, source=SOURCE_NONE)


def _bound_due(bound: Mapping[str, Any]) -> Tuple[Optional[datetime], Optional[int]]:
    """Issue 2797: the date a question bound (an ISO string, with the year on the
    person's clock when it was asked), or ``(None, None)`` when the question showed no
    date or the bound value is not a date. A plain function of the record."""
    raw = bound.get("due")
    if not isinstance(raw, str):
        return None, None
    try:
        due = datetime.fromisoformat(raw)
    except ValueError:
        return None, None
    year = bound.get("this_year")
    return due, year if isinstance(year, int) else None


def _router_due(router_args: Any, message: str, user_tz: Optional[str]) -> Optional[datetime]:
    """The ONE reading of a single to-do's due date from the router's guarded due
    words (issue 2524), moved here from the handler unchanged.

    None when the words fail the honesty guard, when the router gave no title of its
    own (the title then comes from the message and keeps the words), and when the
    words do not read as a date."""
    from services.intent_service.todo_handlers import TodoIntentHandlers

    # Issue 2788: the same one-key reading the title guard uses.
    args = TodoIntentHandlers._due_under_one_key(router_args, message)
    phrase = TodoIntentHandlers._router_due_phrase(args, message)
    if not phrase:
        return None
    if not _router_gave_a_title(args, message):
        return None
    # Arch's condition (2026-12-18, 01MA4VCNCX): the title guard and the store go by
    # ONE reading. With no zone the words either read or they do not: when they do
    # not, the title keeps them and no date is stored. The person's zone only decides
    # which date. Issue 2937: the reading is the router's-due one, which also takes a
    # bare weekday or ordinal that is the router's whole due phrase.
    unzoned = read_router_due_date(phrase)
    if unzoned is None:
        return None
    return read_router_due_date(phrase, user_timezone=user_tz) or unzoned


def _router_gave_a_title(args: Any, message: str) -> bool:
    """Whether the router titled the to-do itself: one or more items, or its text. The
    handler's own honesty-guarded readers answer, handed a real Intent (the type they
    are written for). ``consume_due=False`` asks only whether a title exists, so the
    title reader does not come back here."""
    from services.domain.models import Intent
    from services.intent_service.todo_handlers import TodoIntentHandlers
    from services.shared_types import IntentCategory

    probe = Intent(
        original_message=message,
        category=IntentCategory.EXECUTION,
        action="create_todo",
        confidence=1.0,
        context={"inversion_args": args, "original_message": message},
    )
    if TodoIntentHandlers._router_todo_items(probe, message):
        return True
    return bool(TodoIntentHandlers._router_todo_text(probe, message, consume_due=False))


def _reader_due(words: Any, user_tz: Optional[str]) -> Optional[datetime]:
    """The reader's due words as a date, or None. Read by the general due reader with
    the person's zone (Arch's condition on issue 2937: never the router's reader)."""
    if not isinstance(words, str) or not words.strip():
        return None
    return read_due_date(words, user_timezone=user_tz)


def _this_year(inputs: CreateDueInputs) -> int:
    """The year on the person's clock: from the date the caller passed, else from the
    clock in their zone (the server's when the zone is missing or cannot be built)."""
    if inputs.person_today is not None:
        return inputs.person_today.year
    return _anchor_now(inputs.user_tz).year
