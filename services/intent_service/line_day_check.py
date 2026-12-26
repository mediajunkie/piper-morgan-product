"""Issue 2807: a recorded list line whose copies no longer fall on one due day.

Concept: docs/internal/architecture/current/intent-routing-stack.md

Since issue 2794 a to-do list line is one title and one due day, so every copy on a
line shares its day. A record (the shown list, a pick, the one-or-all question, a
grouped delete confirm) holds a line as the ids of its copies. The one case found in
which those ids stop sharing a day without anyone editing a to-do is a change of the
person's time zone between the list and the answer: a line's key is the due day in the
person's own zone, so two copies due either side of midnight UTC are one line for a
person west of UTC and two lines for a person on UTC.

Arch's ruling (issue 2807, 2026-12-24): that is the same situation as a list edited
between showing and answering, and it gets the same answer, the list-changed reply.
It does not get a pick over the line's copies. Nothing is written.

``copies_share_one_day`` is the check; ``list_changed_reply`` is the reply. They are
called where the removed paths used to branch on a line's copies falling on different
days: the narrowing of "the overdue one", the one-or-all question's "the overdue one",
and the ordinal on a grouped delete confirm. The day is ``temporal_utils.due_day_of``
in the zone ``reminder_clear.answer_day`` gives, the function and the zone source the
list's own grouping reads (``todo_consciousness.due_day``), so the check and the
grouping cannot disagree on what one line is (Arch, mail 01MASEACB6TXX00FPWRYP1TYHV).

CXO's condition (mail 01MASE8X0V35HA8X0P9F5P2TCT): a reply about a recorded line never
repeats date words stored when the record was armed. ``line_day_now`` gives the line's
day as it is this turn, for the two records that store such words (the one-or-all
question's ``line_tag``, the grouped delete confirm's ``line_due``).
"""

from datetime import date, timezone
from typing import Any, Dict, Iterable, Optional, Tuple

import structlog

logger = structlog.get_logger(__name__)

# Stamped on the reply's intent_data, so a test and a log reader can tell this reply
# from the other turns that show the list again.
LINE_DAY_CHANGED_FLAG = "line_day_changed"


def zone_in_force(user_zone: Any) -> Any:
    """The zone the list's grouping reads this turn. ``user_zone`` when the caller has
    one (``reminder_clear.answer_day`` gives the person's zone for a to-do). Else the
    zone this turn's read of the to-dos set (``todo_consciousness.turn_day``), which is
    what ``group_todo_lines`` falls back to itself. Else UTC, as the grouping does.

    Arch's review condition (mail 01MASGXDE0JKQ89FQQFBAN14D0): ``answer_day`` gives no
    zone when the person said "reminder", because its overdue test compares instants.
    The reminders list is one row a line (``_no_list_lines``), so a line of several
    copies answered with the word "reminder" came from the to-do list, which groups by
    day in the turn's zone whatever noun the person uses next. The check must not fall
    straight to UTC there: a line the list showed correctly would get a false
    list-changed reply."""
    if user_zone is not None:
        return user_zone
    from services.consciousness.todo_consciousness import turn_day

    return turn_day()[1] or timezone.utc


def copies_share_one_day(rows: Iterable[Any], user_zone: Any) -> bool:
    """Do these rows (the open copies of one recorded line) all fall on one due day in
    the zone the list's grouping reads this turn (:func:`zone_in_force`)? A row with no
    due date is a day of its own, as the grouping reads it. No rows, or one: True."""
    from services.intent_service.temporal_utils import due_day_of

    zone = zone_in_force(user_zone)
    days = {due_day_of(getattr(r, "due_date", None), zone) for r in rows}
    return len(days) <= 1


async def line_day_now(
    line_ids: Iterable[Any], principal: Any, noun: str, intent_service: Any
) -> Optional[Tuple[Optional[date], bool, Optional[date]]]:
    """A recorded line as it stands this turn: ``(its due day, whether another open row
    has its title on a different line, the person's today)``, each read in the zone in
    force this turn. The day is the line's first open copy's; None for no due date.
    None when the rows cannot be read or no copy of the line is open: the caller then
    says no day."""
    from uuid import UUID

    from services.intent_service.reminder_clear import answer_day
    from services.intent_service.temporal_utils import due_day_of

    try:
        todos = await intent_service.todo_handlers.todo_service.list_todos(
            user_id=UUID(str(principal)), include_completed=False
        )
    except Exception as e:  # silent-ok: logged; the caller says no day, never a stored one
        logger.warning("line_day_now_read_failed", error_type=type(e).__name__)
        return None
    today, zone = await answer_day(principal, noun)
    zone = zone_in_force(zone)
    own = {str(i) for i in line_ids}
    rows = [t for t in todos or [] if str(t.id) in own]
    if not rows:
        return None
    day = due_day_of(getattr(rows[0], "due_date", None), zone)
    title = getattr(rows[0], "text", None)
    shared = any(
        getattr(t, "text", None) == title
        and str(t.id) not in own
        and due_day_of(getattr(t, "due_date", None), zone) != day
        for t in todos or []
    )
    return day, shared, today


async def list_changed_reply(
    verb: str,
    noun: str,
    original_message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    principal: Optional[str],
    intent_service: Any,
    action: str,
) -> Dict[str, Any]:
    """The list-changed reply: CXO's opening (``LIST_CHANGED_OPENING``), the list as it
    stands, and the armed question for ``verb`` over that fresh list (the handlers'
    ``_no_list_ordinal_pick``, as every other turn that shows the list again uses it).
    Nothing is written. A failed read says so and arms nothing."""
    from uuid import UUID

    from services.intent_service.delete_todo_pick import PICK_PENDING_FLAG
    from services.intent_service.reminder_copy import LIST_CHANGED_OPENING

    data: Dict[str, Any] = {
        "category": "execution",
        "action": action,
        LINE_DAY_CHANGED_FLAG: True,
    }
    handlers = intent_service.todo_handlers
    owner = str(user_id) if user_id else principal
    try:
        todos = await handlers.todo_service.list_todos(
            user_id=UUID(str(owner)), include_completed=False
        )
    except Exception as e:  # silent-ok: logged; a failed read says so, never "none"
        logger.warning("line_day_changed_list_failed", error_type=type(e).__name__)
        return {
            # The words the pick's other failed reads already say (todo_line_pick).
            "message": (
                "I couldn't look up your to-dos just now, so I haven't changed anything. "
                "Try again in a moment."
            ),
            "intent_data": data,
        }
    reply, armed = handlers._no_list_ordinal_pick(
        list(todos or []),
        noun,
        verb,
        "",
        original_message,
        session_id,
        owner,
        getattr(intent_service, "workflow_offer_service", None),
        opening=LIST_CHANGED_OPENING,
    )
    logger.info("line_day_changed_list_shown_again", session_id=session_id, armed=armed)
    return {
        "message": reply,
        "intent_data": {**data, **({PICK_PENDING_FLAG: True} if armed else {})},
        "requires_clarification": armed,
    }
