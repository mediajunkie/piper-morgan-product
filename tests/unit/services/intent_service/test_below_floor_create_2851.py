"""Issue 2851: a to-do create the router was unsure of asks before it writes.

Served on beta dbaf230b2e (Web, 2026-12-26): ``create a to-do for 12/28`` stored a
to-do titled ``for 12/28``. Lead's free check the same day: with the router's measured
arguments the turn says CXO's line and stores nothing; with NO router arguments (the
classifier's road, where a below-floor turn goes) it stores the words after the noun.

Arch's ruling (mail 01MASMHWQSDT7CFC54X5HTDWPP): on that road after a below-floor
router answer the create asks the existing consent question and stores nothing
without a yes. CXO (mail 01MASNSCFXKNMAWDJJ2X915QZN) accepted that question as the
floor and quoted the three it gives here.

Layer: whole turns through ``process_intent``. The classifier is stood in as category
execution, action ``create_todo``, with no router arguments; the router consult is
stood in by a function that publishes the routing record a real consult publishes and
returns nothing (the turn takes the classifier's road). No model, not served.
"""

import pytest

from services.intent_service import below_floor_create as bfc
from services.intent_service import inversion_live
from services.intent_service.inversion_live import LiveRouteProvenance
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
    todos,
)
from tests.unit.services.intent_service.test_todo_no_title_2773 import (  # noqa: F401
    _send,
    _sid,
    created,
)

BELOW = LiveRouteProvenance(
    routed_live=False, operation="create_todo", confidence=0.75, reason="sub_threshold"
)

# The three messages of the free check, with the question CXO quoted for each.
PROBES = [
    ("create a to-do for 12/28", "for 12/28"),
    ("create a to-do for friday", "for friday"),
    ("add a to-do to polish the barometer due Dec 28", "polish the barometer due Dec 28"),
]


def _router_says(monkeypatch, record):
    """Stand in for the live consult: publish ``record`` as this turn's routing record
    and return no intent, as a consult that does not dispatch does."""

    async def _consult(message, **kwargs):
        inversion_live.publish_live_route_provenance(record)
        return None

    monkeypatch.setattr(inversion_live, "consult_inversion_live", _consult)


@pytest.fixture(autouse=True)
def _no_record_left_behind():
    yield
    inversion_live.publish_live_route_provenance(None)


@pytest.mark.asyncio
@pytest.mark.parametrize("said,title", PROBES)
async def test_a_below_floor_create_asks_first_and_writes_nothing(
    monkeypatch, service, todos, created, said, title
):
    _router_says(monkeypatch, BELOW)
    out = await _send(monkeypatch, service, _sid(), said, None)
    assert out.message == f'Add "{title}" to your to-dos? (yes/no)'
    assert created == []


@pytest.mark.asyncio
@pytest.mark.parametrize("said,title", PROBES)
async def test_yes_stores_exactly_what_the_question_showed(
    monkeypatch, service, todos, created, said, title
):
    _router_says(monkeypatch, BELOW)
    sid = _sid()
    await _send(monkeypatch, service, sid, said, None)
    assert created == []  # nothing before the yes
    _router_says(monkeypatch, None)
    out = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert [c["text"] for c in created] == [title]
    assert created[0].get("due_date") is None  # the question showed no date
    assert title in out.message


@pytest.mark.asyncio
async def test_no_stores_nothing(monkeypatch, service, todos, created):
    _router_says(monkeypatch, BELOW)
    sid = _sid()
    await _send(monkeypatch, service, sid, PROBES[0][0], None)
    _router_says(monkeypatch, None)
    await service.process_intent(message="no", session_id=sid, user_id=_USER)
    assert created == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "record",
    [
        None,  # the router was never asked
        LiveRouteProvenance(
            routed_live=False, operation="create_todo", reason="not_live_categorized"
        ),
        LiveRouteProvenance(routed_live=False, reason="router_clarify"),
    ],
    ids=["no_record", "operation_not_live", "another_reason"],
)
async def test_a_create_that_is_not_below_the_floor_is_unchanged(
    monkeypatch, service, todos, created, record
):
    """Arch's pin: only the below-floor reason asks first. These turns still create at
    once, as before this change."""
    _router_says(monkeypatch, record)
    out = await _send(monkeypatch, service, _sid(), "add a to-do to wax the oar locks", None)
    assert not out.message.endswith("(yes/no)")
    assert [c["text"] for c in created] == ["wax the oar locks"]


@pytest.mark.asyncio
async def test_a_turn_with_router_arguments_is_unchanged(monkeypatch, service, todos, created):
    """At or above the floor the router's arguments are on the turn and it was routed
    live: it creates at once, whatever record is left on the turn."""
    _router_says(monkeypatch, BELOW)
    out = await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to wax the oar locks",
        {"text": "wax the oar locks"},
    )
    assert not out.message.endswith("(yes/no)")
    assert [c["text"] for c in created] == ["wax the oar locks"]


def _intent(args=None):
    from types import SimpleNamespace

    return SimpleNamespace(context={"inversion_args": args} if args else {})


def test_the_predicate_reads_the_record_and_nothing_else():
    inversion_live.publish_live_route_provenance(BELOW)
    assert bfc.create_reached_below_floor(_intent()) is True
    assert bfc.create_reached_below_floor(_intent({"text": "x"})) is False
    inversion_live.publish_live_route_provenance(
        LiveRouteProvenance(routed_live=True, operation="create_todo", confidence=0.9)
    )
    assert bfc.create_reached_below_floor(_intent()) is False
    inversion_live.publish_live_route_provenance(None)
    assert bfc.create_reached_below_floor(_intent()) is False


def test_the_reason_is_the_one_the_consult_writes():
    """The strings are the consult's own; if one is renamed there this fails."""
    import inspect

    assert bfc.BELOW_FLOOR_REASON == "sub_threshold"
    assert 'reason = "sub_threshold"' in inspect.getsource(inversion_live.consult_inversion_live)
    assert bfc.PLAN_BELOW_FLOOR_REASON == "plan_sub_threshold"
    assert 'return None, "plan_sub_threshold"' in inspect.getsource(
        inversion_live._resolve_plan_for_dispatch
    )
    assert bfc.BELOW_FLOOR_REASONS == {"sub_threshold", "plan_sub_threshold"}


# --- Arch's review (mail 01MASVYTZHYE5PY3VVGENDTMYG): a plan with a step under the floor


PLAN_BELOW = LiveRouteProvenance(routed_live=False, reason="plan_sub_threshold")


@pytest.mark.asyncio
async def test_a_plan_with_a_step_under_the_floor_asks_before_its_create(
    monkeypatch, service, todos, created
):
    """The router planned several steps and one was under the floor, so the whole turn
    is on the older road with no arguments. A create reached there asks, and stores
    nothing before the yes."""
    _router_says(monkeypatch, PLAN_BELOW)
    sid = _sid()
    out = await _send(monkeypatch, service, sid, "add a to-do to wax the oar locks", None)
    assert out.message == 'Add "wax the oar locks" to your to-dos? (yes/no)'
    assert created == []
    _router_says(monkeypatch, None)
    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert [c["text"] for c in created] == ["wax the oar locks"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason", ["plan_not_live", "plan_not_rail_dispatchable", "plan_not_read_effect"]
)
async def test_the_other_plan_reasons_are_not_confidence_signals(
    monkeypatch, service, todos, created, reason
):
    _router_says(monkeypatch, LiveRouteProvenance(routed_live=False, reason=reason))
    out = await _send(monkeypatch, service, _sid(), "add a to-do to wax the oar locks", None)
    assert not out.message.endswith("(yes/no)")
    assert [c["text"] for c in created] == ["wax the oar locks"]


def test_only_the_to_do_create_declares_it():
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    declared = {
        name
        for name, e in get_action_workflows().items()
        if e.router_filled_values is bfc.create_reached_below_floor
    }
    assert "create_todo" in declared
    entry = get_action_workflows()["create_todo"]
    assert all(get_action_workflows()[name] is entry for name in declared)
