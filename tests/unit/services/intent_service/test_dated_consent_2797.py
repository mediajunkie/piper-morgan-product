"""Issue 2797 part (a): the to-do consent question shows the due date and binds it.

Arch's bound values (2026-12-23, mail 01MAJCRBZ0R6Y82DM16NTCY641): the date is read
once, at question time, by the direct create's own reading; the question binds the
title with the due words consumed and the date VALUE; a yes stores the bound date and
reads nothing again. CXO's words (mail 01MAJC8FBZ570MY692P03QEAFY). A date that does
not read keeps today's undated question, with the word in the title (issue 2524). The
project form keeps today's undated behaviour (CXO, mail 01MAJD188PQYHX008RE4PVGA8F).

The yes road is the real ``run_confirm_pending_action_workflow``; only the storage
seam, the person's zone and the clock are replaced.
"""

import inspect
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import pytest

from services.domain.models import Intent
from services.intent_service import temporal_utils, write_confirm_words
from services.intent_service.consent_gate import build_consent_check_offer
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.workflow_entries import (
    register_default_workflows,
    run_confirm_pending_action_workflow,
)
from services.intent_service.write_confirm_words import (
    WRITE_ASK_BOUND_KEY,
    WriteAskRequest,
    resolve_write_ask,
)
from services.shared_types import IntentCategory
from services.todo import create_due
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _USER,
    _service,
    boundary,
)

PACIFIC = "America/Los_Angeles"
# A Friday morning on the person's clock; tomorrow is Saturday, December 19.
FRIDAY = datetime(2026, 12, 18, 6, 19, tzinfo=ZoneInfo(PACIFIC))
SATURDAY_UTC = datetime(2026, 12, 19, tzinfo=timezone.utc)
DATE_FIRST = "tomorrow, add a to-do to buy milk"
ROUTER_ARGS = {"text": "buy milk", "due": "tomorrow"}
DATED_QUESTION = 'Add "buy milk" to your to-dos, due Saturday, December 19? (yes/no)'


@pytest.fixture
def clock(monkeypatch):
    """The person's zone and a movable clock; ``clock["now"]`` is what the reader sees."""
    import services.utils.user_timezone as tz_mod

    state = {"now": FRIDAY}
    monkeypatch.setattr(temporal_utils, "_anchor_now", lambda tz=None: state["now"])
    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value=PACIFIC))
    return state


@pytest.fixture
def stored(monkeypatch):
    """Every ``create_todo`` the service is asked to make, with its keyword values."""
    from services.todo.todo_management_service import TodoManagementService

    calls = []

    async def _create(self, user_id, text, priority="medium", **kwargs):
        calls.append({"text": text, **kwargs})
        return MagicMock(id="t-2797", text=text, priority=priority, completed=False)

    monkeypatch.setattr(TodoManagementService, "create_todo", _create)
    return calls


def _intent(message, args):
    return Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        confidence=0.9,
        original_message=message,
        context={"original_message": message, "user_id": _USER, "inversion_args": args},
    )


async def _ask(service, message, args, sid="s-2797"):
    register_default_workflows()
    intent = _intent(message, args)
    ask = await resolve_write_ask(
        get_action_workflows()["create_todo"],
        WriteAskRequest(
            intent=intent,
            message=message,
            intent_service=service,
            principal=_USER,
            session_id=sid,
            user_id=_USER,
        ),
    )
    return intent, ask


async def _yes(service, intent, ask, sid="s-2797"):
    offer = build_consent_check_offer(intent, ask.words)
    return await run_confirm_pending_action_workflow(
        sid,
        _USER,
        context={"pending_action": offer.offer["pending_action"], "intent_service": service},
    )


# --- the question ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_a_readable_date_is_shown_in_the_question_and_bound_as_a_value(clock, stored):
    intent, ask = await _ask(_service(action="create_todo"), DATE_FIRST, ROUTER_ARGS)
    assert ask.words.question == DATED_QUESTION
    bound = intent.context[WRITE_ASK_BOUND_KEY]
    assert bound == {
        "op": "create_todo",
        "text": "buy milk",
        "due": SATURDAY_UTC.isoformat(),
        "this_year": 2026,
    }
    assert "tomorrow" not in bound["text"]
    assert stored == []  # asking writes nothing


@pytest.mark.asyncio
async def test_the_whole_consent_turn_keeps_the_mode_line_above_the_dated_question(clock, stored):
    intent, ask = await _ask(_service(action="create_todo"), DATE_FIRST, ROUTER_ARGS)
    offer = build_consent_check_offer(intent, ask.words)
    assert offer.question == (
        "(If you'd rather I just act on requests like this without checking, "
        'say "just do things directly from now on.")\n\n' + DATED_QUESTION
    )


@pytest.mark.asyncio
async def test_a_trailing_date_reaching_the_question_is_dated_the_same_way(clock, stored):
    intent, ask = await _ask(
        _service(action="create_todo"), "I'd like to add a to-do to buy milk tomorrow", ROUTER_ARGS
    )
    assert ask.words.question == DATED_QUESTION


@pytest.mark.asyncio
async def test_a_single_router_item_with_a_due_is_titled_by_the_item_and_dated(clock, stored):
    """Arch (01MAJEWV54BH529BJHFAXPFZ3T): the ``items`` road. One item and a readable
    ``due``: the title is the item, as the direct create titles it, with no date word."""
    service = _service(action="create_todo")
    args = {"items": ["buy milk"], "due": "tomorrow"}
    intent, ask = await _ask(service, DATE_FIRST, args)
    assert ask.words.question == DATED_QUESTION
    assert intent.context[WRITE_ASK_BOUND_KEY]["text"] == "buy milk"
    await _yes(service, intent, ask)
    assert stored == [{"text": "buy milk", "due_date": SATURDAY_UTC}]
    # The direct create titles the same args the same way.
    direct = service.todo_handlers.resolve_create_titles(_intent(DATE_FIRST, args), DATE_FIRST)
    assert direct == ["buy milk"]


# --- yes stores what the question showed -----------------------------------------------


@pytest.mark.asyncio
async def test_yes_stores_the_title_and_the_bound_date_and_says_the_dated_create(clock, stored):
    service = _service(action="create_todo")
    intent, ask = await _ask(service, DATE_FIRST, ROUTER_ARGS)
    result = await _yes(service, intent, ask)
    assert stored == [{"text": "buy milk", "due_date": SATURDAY_UTC}]
    assert result["message"] == "I've added 'buy milk' to your to-dos, due Saturday, December 19."


@pytest.mark.asyncio
async def test_a_bound_date_survives_a_clock_move_past_the_day(clock, stored):
    """A yes four days later stores the date the question showed, not a new "tomorrow"."""
    service = _service(action="create_todo")
    intent, ask = await _ask(service, DATE_FIRST, ROUTER_ARGS)
    clock["now"] = datetime(2026, 12, 22, 9, 0, tzinfo=ZoneInfo(PACIFIC))
    result = await _yes(service, intent, ask)
    assert stored == [{"text": "buy milk", "due_date": SATURDAY_UTC}]
    assert "Saturday, December 19" in result["message"]


@pytest.mark.asyncio
async def test_a_bound_date_survives_a_changed_message_and_changed_args(clock, stored):
    """Nothing is read again on yes: not the message, not the router's args."""
    service = _service(action="create_todo")
    intent, ask = await _ask(service, DATE_FIRST, ROUTER_ARGS)
    intent.original_message = "add a to-do to sell bread next week"
    intent.context = {
        **intent.context,
        "original_message": "add a to-do to sell bread next week",
        "inversion_args": {"text": "sell bread", "due": "next week"},
    }
    await _yes(service, intent, ask)
    assert stored == [{"text": "buy milk", "due_date": SATURDAY_UTC}]


def test_the_yes_road_reads_no_clock_and_no_zone_for_a_bound_title():
    """The bound rule is a plain function of the bound record. Step 0 (issue 2945)
    moved it into the one decision's module as ``_bound_due``; the assertions are the
    same ones."""
    source = inspect.getsource(create_due._bound_due)
    assert "read_due_date" not in source
    assert "get_user_timezone" not in source
    assert "_anchor_now" not in source
    assert not inspect.iscoroutinefunction(create_due._bound_due)


@pytest.mark.parametrize(
    "bound, expected",
    [
        ({"text": "x"}, (None, None)),
        ({"text": "x", "due": None}, (None, None)),
        ({"text": "x", "due": "tomorrow"}, (None, None)),  # a phrase is never a bound date
        ({"text": "x", "due": 20261219}, (None, None)),
        ({"text": "x", "due": SATURDAY_UTC.isoformat()}, (SATURDAY_UTC, None)),
        (
            {"text": "x", "due": SATURDAY_UTC.isoformat(), "this_year": 2026},
            (SATURDAY_UTC, 2026),
        ),
    ],
)
def test_only_an_iso_date_value_counts_as_a_bound_date(bound, expected):
    assert create_due._bound_due(bound) == expected


# --- a date that does not read: today's undated question -------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message, args, title",
    [
        # a form the reader does not take: the word stays in the title
        # (issue 2937: a bare "friday" in the router's due slot reads now, so this row
        # uses a phrase that still does not)
        (
            "add a to-do: this friday buy milk",
            {"text": "buy milk", "due": "this friday"},
            "this friday buy milk",
        ),
        # a word the person did not say fails the guard
        ("add a to-do: asap buy milk", {"text": "buy milk", "due": "tomorrow"}, "asap buy milk"),
        # no date at all
        ("add a to-do: buy milk", {"text": "buy milk"}, "buy milk"),
    ],
)
async def test_an_unreadable_date_gets_the_undated_question_and_binds_no_date(
    clock, stored, message, args, title
):
    service = _service(action="create_todo")
    intent, ask = await _ask(service, message, args)
    assert ask.words.question == f'Add "{title}" to your to-dos? (yes/no)'
    assert ", due " not in ask.words.question
    assert intent.context[WRITE_ASK_BOUND_KEY] == {"op": "create_todo", "text": title}
    await _yes(service, intent, ask)
    assert stored == [{"text": title}]  # no due_date: the question showed none


@pytest.mark.asyncio
async def test_a_zone_lookup_failure_falls_back_to_the_undated_question(clock, stored, monkeypatch):
    import services.utils.user_timezone as tz_mod

    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(side_effect=OSError("db down")))
    intent, ask = await _ask(_service(action="create_todo"), DATE_FIRST, ROUTER_ARGS)
    assert ", due " not in ask.words.question
    assert "due" not in intent.context[WRITE_ASK_BOUND_KEY]


# --- no stores nothing; the decline words are unchanged --------------------------------


@pytest.mark.asyncio
async def test_the_decline_words_are_todays_and_asking_stored_nothing(clock, stored):
    intent, ask = await _ask(_service(action="create_todo"), DATE_FIRST, ROUTER_ARGS)
    offer = build_consent_check_offer(intent, ask.words)
    assert (
        offer.offer["decline_message"]
        == 'Okay — I won\'t add "buy milk" to your to-dos. Nothing has been changed.'
    )
    assert stored == []


# --- one reading, shared; the direct road is unchanged ----------------------------------


def test_the_question_and_the_direct_create_share_one_reading():
    # Step 0 (issue 2945) moved the shared reading into ``services/todo/create_due.py``.
    # Both roads reach it through the handler's one gathering step.
    asker = inspect.getsource(write_confirm_words._dated_create_todo_ask)
    direct = inspect.getsource(TodoIntentHandlers.handle_create_todo)
    assert "_decide_create_due(" in asker
    assert "_decide_create_due(" in direct
    assert "decide_create_due(" in inspect.getsource(TodoIntentHandlers._decide_create_due)
    # The asker holds no reading of its own.
    assert "read_due_date(" not in asker
    assert "_due_under_one_key" not in asker


@pytest.mark.asyncio
async def test_the_direct_create_is_unchanged(clock, stored):
    service = _service(action="create_todo")
    handlers = service.todo_handlers
    message = "add a to-do to buy milk tomorrow"
    reply = await handlers.handle_create_todo(_intent(message, ROUTER_ARGS), "s-2797-direct", _USER)
    assert stored == [{"text": "buy milk", "due_date": SATURDAY_UTC}]
    assert reply == "I've added 'buy milk' to your to-dos, due Saturday, December 19."


def test_the_project_form_is_not_dated_in_this_change():
    """CXO (2026-12-23): the project question keeps today's undated behaviour; the dated
    builder runs only after the project branch has returned."""
    source = inspect.getsource(write_confirm_words.create_todo_write_ask)
    assert source.index("router_project_name") < source.index("_dated_create_todo_ask")
    # Issue 2894: the project name is written escaped; the words are unchanged. The
    # pin was ``"to {project.name}? (yes/no)" in source``.
    assert "to {markdown_literal(project.name)}? (yes/no)" in source


# --- the whole turn, through the real process_intent, the router's reply pinned ---------


def _pin_router(monkeypatch):
    """A pinned router reading, ``create_todo {text: buy milk, due: tomorrow}``. No
    model call. It is the reading issue 2796's second candidate gave for this phrase
    (2026-12-23); main's router read the phrase as a reminder that day, so this pins
    the consent road, not what main's router says for the phrase."""
    from services.intent_service import inversion_live
    from services.intent_service import inversion_router as ir
    from services.intent_service.inversion_router import RoutingDecision

    async def _route(message, session_state=None, **kwargs):
        return RoutingDecision(
            outcome="operation", operation="create_todo", confidence=0.95, args=dict(ROUTER_ARGS)
        )

    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "create_todo")
    monkeypatch.setattr(ir, "route", _route)


@pytest.mark.asyncio
async def test_whole_turn_date_first_asks_the_dated_question_and_yes_stores_it(
    boundary, clock, stored, monkeypatch
):
    _pin_router(monkeypatch)
    service = _service(category="execution", action="create_todo")
    sid = "e2e-2797-yes"
    asked = await service.process_intent(message=DATE_FIRST, session_id=sid, user_id=_USER)
    assert asked.message.endswith(DATED_QUESTION)
    assert "tomorrow buy milk" not in asked.message
    assert stored == []
    done = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert stored == [{"text": "buy milk", "due_date": SATURDAY_UTC}]
    assert done.message == "I've added 'buy milk' to your to-dos, due Saturday, December 19."


@pytest.mark.asyncio
async def test_whole_turn_no_stores_nothing(boundary, clock, stored, monkeypatch):
    _pin_router(monkeypatch)
    service = _service(category="execution", action="create_todo")
    sid = "e2e-2797-no"
    await service.process_intent(message=DATE_FIRST, session_id=sid, user_id=_USER)
    declined = await service.process_intent(message="no", session_id=sid, user_id=_USER)
    assert (
        declined.message
        == 'Okay — I won\'t add "buy milk" to your to-dos. Nothing has been changed.'
    )
    assert stored == []
