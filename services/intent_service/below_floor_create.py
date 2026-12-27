"""Issue 2851: a to-do create the router was unsure of asks before it writes.

Concept: a permission check on one turn's routing record; it reads no words.

The live router's answer is used only at or above a confidence floor
(``inversion_live.live_min_confidence``, 0.8 by default). Below it the turn takes the
classifier's road, with no router arguments. The floor was set so a doubtful answer
prefers that road as the safe side, and for a read it is. For a create it is not: that
road stores the words after the noun as the title, so ``create a to-do for 12/28``
stored a to-do titled ``for 12/28`` (served on beta, 2026-12-26), and a titled create
kept ``due Dec 28`` in the title with no date stored. Issues 2524 and 2773 removed
those outcomes on the router's road only.

Arch's ruling (mail 01MASMHWQSDT7CFC54X5HTDWPP; ADR-080: the model decides meaning,
code decides permission): a to-do create reached on the classifier's road BECAUSE the
router answered below the floor does not write on that turn. It asks the existing
create consent question, which shows the exact title that would be stored, and nothing
is stored without a yes. The floor is the system's own signal that the meaning is
uncertain, so that is where code withholds permission.

Not here, by the same ruling: lowering the floor; reading the router's below-floor
arguments to write or to fill a stored value; code deciding that "for 12/28" is a date.

Issue 2860 (CXO's rule, mail 01MATHT85K2AP3J7C2VFKWC1CB; Arch's placement, mail
01MATJAGRNS6Q6T1J3NT700HAW) narrows that in one way. When the router named a create
with NO title argument, there is nothing to confirm, and the no-title statement (issue
2773) is the right reply at any confidence. So the record carries the router's
arguments for a below-floor single route (``below_floor_args``), and they are read
only to choose between two replies that both store nothing: this question and that
statement. They never write, never fill a title or a date, and never skip the ask on a
titled create. A record with no arguments (None), and the plan case, still ask.

The carrier is the record the live consult already publishes for every turn
(``inversion_live.LiveRouteProvenance``, a ContextVar): per turn, in memory, cleared at
the start of the next consult and taken after the turn. Nothing is stored. Its reason
``sub_threshold`` means the router was consulted, the operation it named was live, and
its confidence was under the floor. A turn the router was never asked about, or one
whose operation is not live, has another reason and is unchanged.

Arch's review (mail 01MASVYTZHYE5PY3VVGENDTMYG) adds the plan case: when the router
planned several steps and one was under the floor, the whole turn goes to the older
road with no arguments, under the reason ``plan_sub_threshold``. That is the same
uncertainty signal reaching the same create path, so it asks too. The other ``plan_*``
reasons (not live, not rail-dispatchable, not a read) are not confidence signals and
stay out.
"""

from typing import Any

BELOW_FLOOR_REASON = "sub_threshold"
PLAN_BELOW_FLOOR_REASON = "plan_sub_threshold"
#: The reasons on a turn's route record that mean "the router answered under its floor".
BELOW_FLOOR_REASONS = frozenset({BELOW_FLOOR_REASON, PLAN_BELOW_FLOOR_REASON})


def create_reached_below_floor(intent: Any) -> bool:
    """True when this turn's create is on the classifier's road because the router's
    answer was under the floor. The create rail entry declares it as its
    ask-first predicate, so PROCEED becomes COLLABORATE and the entry's own question
    is asked. A turn that carries the router's arguments was routed live and is never
    this case."""
    from services.intent_service.inversion_live import peek_live_route_provenance

    record = peek_live_route_provenance()
    if record is None or record.routed_live or record.reason not in BELOW_FLOOR_REASONS:
        return False
    context = getattr(intent, "context", None) or {}
    if context.get("inversion_args"):
        return False
    # Issue 2860: no title to confirm, so the create handler's no-title statement
    # answers instead of the question. The handler's gate reads the same function.
    return not router_gave_no_title_below_floor()


#: The operation the no-title statement belongs to.
_CREATE_OPERATION = "create_todo"


def below_floor_no_title_args() -> Any:
    """The router's arguments when it named a to-do create under the floor with no
    title among them; None otherwise. None when the record holds no arguments at all
    (not known to be untitled: the question is asked), on a plan, and on any other
    reason. "No title" is issue 2773's own test (``todo_no_title.args_hold_no_title``),
    so the two roads cannot disagree on what a title is."""
    from services.intent_service import todo_no_title
    from services.intent_service.inversion_live import peek_live_route_provenance
    from services.intent_service.todo_handlers import TodoIntentHandlers

    record = peek_live_route_provenance()
    if record is None or record.routed_live or record.reason != BELOW_FLOOR_REASON:
        return None
    if _CREATE_OPERATION not in (record.operation, record.canonical):
        return None
    args = getattr(record, "below_floor_args", None)
    if not isinstance(args, dict):
        return None
    if not todo_no_title.args_hold_no_title(TodoIntentHandlers, args):
        return None
    return args


def router_gave_no_title_below_floor() -> bool:
    """True only when the router named a to-do create under the floor and gave it no
    title argument. Used at both points: the ask-first predicate steps aside, and the
    create handler's no-title gate says the statement."""
    return below_floor_no_title_args() is not None
