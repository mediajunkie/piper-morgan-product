"""Issue 2860: a below-floor create with no title gets the no-title statement.

Concept: when the router names a to-do create and gives it no title, there is nothing
to confirm, so the statement is the right reply at any confidence. The router's
below-floor arguments are read only to choose between two replies that both store
nothing (2851's question and 2773's statement).

CXO's rule (mail 01MATHT85K2AP3J7C2VFKWC1CB); Arch's placement and safety pins (mail
01MATJAGRNS6Q6T1J3NT700HAW). Found on 2796's table 1 (2026-12-26): "add a to-do for
tomorrow" answered at 0.75 asked `Add "for tomorrow" to your to-dos? (yes/no)`, where
a yes stores the date words as a title.

The check sits in two places (the ask-first predicate steps aside; the create
handler's gate says the statement). If the first stepped aside and the second missed,
the turn would store the words with no question. So every phrase is pinned as a whole
turn on BOTH the reply and the stored rows.

Layer: whole turns through ``process_intent`` with the routing record stood in, as
2851's pins do. No model, not served.
"""

import pytest

from services.intent_service import below_floor_create as bfc
from services.intent_service import inversion_live, todo_no_title
from services.intent_service.inversion_live import LiveRouteProvenance
from services.intent_service.todo_handlers import TodoIntentHandlers
from tests.unit.services.intent_service.test_below_floor_create_2851 import (  # noqa: F401
    _no_record_left_behind,
    _router_says,
)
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


def _below(args, operation="create_todo", reason="sub_threshold"):
    return LiveRouteProvenance(
        routed_live=False,
        operation=operation,
        confidence=0.75,
        reason=reason,
        below_floor_args=args,
    )


# The router's below-floor answers as recorded on 2026-12-26 (table 1, rows 7 to 9).
UNTITLED = [
    ("add a to-do for tomorrow", {"due_date": "tomorrow"}),
    ("create a to-do for 12/28", {"date": "12/28"}),
    ("create a to-do for friday", {"due_date": "Friday"}),
    ("create a to-do for 12/28", {"due_date": "12/28"}),
    ("add a to-do for tomorrow", {}),
]


@pytest.mark.asyncio
@pytest.mark.parametrize("said, args", UNTITLED)
async def test_no_title_below_the_floor_says_the_statement_and_stores_nothing(
    monkeypatch, service, todos, created, said, args
):
    _router_says(monkeypatch, _below(dict(args)))
    sid = _sid()
    out = await _send(monkeypatch, service, sid, said, None)
    assert out.message.startswith("I haven't added anything yet.")
    assert "(yes/no)" not in out.message
    assert created == []
    # Nothing was armed either: a yes on the next turn stores nothing.
    _router_says(monkeypatch, None)
    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert created == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "said, args, words",
    [
        ("add a to-do for tomorrow", {"due_date": "tomorrow"}, "tomorrow"),
        ("add a to-do for tomorrow", {"date": "tomorrow"}, "tomorrow"),
        ("create a to-do for 12/28", {"date": "12/28"}, "12/28"),
    ],
)
async def test_the_statement_quotes_the_date_under_any_read_key(
    monkeypatch, service, todos, created, said, args, words
):
    _router_says(monkeypatch, _below(dict(args)))
    out = await _send(monkeypatch, service, _sid(), said, None)
    assert out.message == todo_no_title.no_title_line(words)
    assert words in out.message


@pytest.mark.asyncio
async def test_date_words_the_person_did_not_type_are_not_quoted(
    monkeypatch, service, todos, created
):
    """The honesty guard holds on this road too."""
    _router_says(monkeypatch, _below({"due_date": "next Thursday"}))
    out = await _send(monkeypatch, service, _sid(), "add a to-do for tomorrow", None)
    assert out.message == todo_no_title.no_title_line("")
    assert "Thursday" not in out.message
    assert created == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "args",
    [
        {"title": "polish the barometer", "due_date": "Dec 28"},
        {"text": "polish the barometer"},
        {"task": "polish the barometer", "date": "Dec 28"},
    ],
)
async def test_a_titled_create_below_the_floor_still_asks_first(
    monkeypatch, service, todos, created, args
):
    _router_says(monkeypatch, _below(dict(args)))
    out = await _send(
        monkeypatch, service, _sid(), "add a to-do to polish the barometer due Dec 28", None
    )
    assert out.message.startswith('Add "polish the barometer')
    assert out.message.endswith("(yes/no)")
    assert created == []


@pytest.mark.asyncio
@pytest.mark.parametrize("said", ["add a to-do for tomorrow", "create a to-do for 12/28"])
async def test_a_record_with_no_arguments_still_asks_first(
    monkeypatch, service, todos, created, said
):
    """The fail-safe direction: None means it is not known to be untitled."""
    _router_says(monkeypatch, _below(None))
    out = await _send(monkeypatch, service, _sid(), said, None)
    assert out.message.endswith("(yes/no)")
    assert created == []


@pytest.mark.asyncio
async def test_a_plan_under_the_floor_still_asks_even_if_it_carried_arguments(
    monkeypatch, service, todos, created
):
    _router_says(monkeypatch, _below({"due_date": "tomorrow"}, reason="plan_sub_threshold"))
    out = await _send(monkeypatch, service, _sid(), "add a to-do for tomorrow", None)
    assert out.message == 'Add "for tomorrow" to your to-dos? (yes/no)'
    assert created == []


@pytest.mark.asyncio
async def test_another_operation_named_below_the_floor_is_not_this_case(
    monkeypatch, service, todos, created
):
    _router_says(monkeypatch, _below({"time": "tomorrow"}, operation="create_reminder"))
    out = await _send(monkeypatch, service, _sid(), "add a to-do for tomorrow", None)
    assert out.message == 'Add "for tomorrow" to your to-dos? (yes/no)'
    assert created == []


# --- the one function, and the one test of "no title"


@pytest.fixture
def record():
    def _set(value):
        inversion_live.publish_live_route_provenance(value)

    yield _set
    inversion_live.publish_live_route_provenance(None)


def test_the_function_is_true_only_for_an_untitled_create_under_the_floor(record):
    record(None)
    assert bfc.router_gave_no_title_below_floor() is False
    record(_below({"date": "12/28"}))
    assert bfc.router_gave_no_title_below_floor() is True
    assert bfc.below_floor_no_title_args() == {"date": "12/28"}
    for other in (
        _below(None),
        _below({"title": "x"}),
        _below({"items": ["a", "b"]}),
        _below({"date": "12/28"}, reason="plan_sub_threshold"),
        _below({"date": "12/28"}, reason="router_clarify"),
        _below({"date": "12/28"}, operation="list_todos_query"),
        LiveRouteProvenance(
            routed_live=True, operation="create_todo", below_floor_args={"date": "12/28"}
        ),
    ):
        record(other)
        assert bfc.router_gave_no_title_below_floor() is False, other
        assert bfc.below_floor_no_title_args() is None


def test_both_roads_use_one_test_of_no_title():
    """2773's gate and the below-floor function call the same helper, so they cannot
    disagree on what a title is."""
    import inspect

    assert "args_hold_no_title(" in inspect.getsource(todo_no_title.router_gave_no_title)
    assert "args_hold_no_title(" in inspect.getsource(bfc.below_floor_no_title_args)
    h = TodoIntentHandlers
    assert todo_no_title.args_hold_no_title(h, {}) is True
    assert todo_no_title.args_hold_no_title(h, {"due": "tomorrow"}) is True
    assert todo_no_title.args_hold_no_title(h, {"text": "  "}) is True
    for key in h.ROUTER_TODO_TEXT_KEYS:
        assert todo_no_title.args_hold_no_title(h, {key: "x"}) is False
    assert todo_no_title.args_hold_no_title(h, None) is False


def test_the_ask_first_predicate_steps_aside_for_exactly_that_case(record):
    from tests.unit.services.intent_service.test_below_floor_create_2851 import _intent

    record(_below({"date": "12/28"}))
    assert bfc.create_reached_below_floor(_intent()) is False
    record(_below({"title": "x"}))
    assert bfc.create_reached_below_floor(_intent()) is True
    record(_below(None))
    assert bfc.create_reached_below_floor(_intent()) is True
