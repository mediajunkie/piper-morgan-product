"""Issue 2758, the binder half (Arch 01MACTF7TXDT25A1RG659PT8AW; HOST
01MACTDTW7HYRNX0MM3FTMV610): a delete pick whose record carries two lines with the
same number.

Served on beta 12-21: "delete all my to-dos" over a list with grouped lines armed a
pick that showed "(1)" twice and "(5)" twice. ``_valid_labels`` rejected those labels,
and the pick then read a number as a POSITION, so "5" asked about the fifth line
shown, which displayed "(4)".

Now a record that carries labels which fail validation binds nothing by position. A
whole title still binds by name. A number gets CXO's re-ask once (it asks for the
name and does not echo the number); a second number releases the pick.

Drives the REAL ``IntentService.process_intent``; only the LLM emission and the todo
store are replaced."""

import json
from uuid import uuid4

import pytest

from services.domain.models import Todo
from services.intent.intent_service import IntentService
from services.intent_service.classifier import IntentClassifier
from services.intent_service.delete_todo_pick import (
    REJECTED_LABELS_REASK,
    _label_bind,
    _pick_offer,
    _position_reading,
    capped_pick_question,
)
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.intent_service.workflow_entries import register_default_workflows
from tests.unit.services.intent_service import test_numbered_delete_always_asks_2675 as h

_USER = "3f7b8a52-2758-4c00-9e00-000000002758"

# The served pick's first six lines: two entries for one grouped line, each with that
# line's number.
_TEXTS = [
    "call mom",
    "call mom",
    "zz throwaway one",
    "zz throwaway two",
    "audit the current navigation",
    "review prs",
]
_LABELS = [1, 1, 2, 3, 4, 5]


class _Emission:
    async def complete(self, task_type=None, **kwargs):
        return json.dumps(
            {
                "category": "execution",
                "action": "delete_todo",
                "confidence": 0.9,
                "reasoning": "delete a named todo",
            }
        )


def _todo(text):
    return Todo(id=str(uuid4()), text=text, priority="medium", status="pending", completed=False)


@pytest.fixture
def store(monkeypatch):
    from services.todo.todo_management_service import TodoManagementService

    state = {"todos": [_todo(t) for t in _TEXTS], "deleted": [], "sid": f"e2e-2758-{uuid4()}"}

    async def _list_todos(self, user_id, include_completed=False):
        return [x for x in state["todos"] if x.id not in set(state["deleted"])]

    async def _delete(self, todo_id, user_id):
        state["deleted"].append(str(todo_id))
        return True

    monkeypatch.setattr(TodoManagementService, "list_todos", _list_todos)
    monkeypatch.setattr(TodoManagementService, "delete_todo", _delete)
    return state


def _service():
    register_default_workflows()
    return IntentService(intent_classifier=IntentClassifier(llm_service=_Emission()))


def _arm(service, store, labels):
    """The record as the capped ask writes it, with the labels given."""
    ids = [t.id for t in store["todos"]]
    service.workflow_offer_service.set_pending_offer(
        store["sid"],
        _pick_offer(
            _USER,
            "todo",
            ids,
            list(_TEXTS),
            [None] * len(ids),
            "delete all my to-dos",
            capped_pick_question(_TEXTS, "todo", labels=labels),
            labels=labels,
        ),
        user_id=_USER,
    )


async def _turn(service, store, message):
    return await service.process_intent(message=message, session_id=store["sid"], user_id=_USER)


# --- the answer turn ------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["5", "the fifth one", "number 5", "1", "the first one"])
async def test_a_number_binds_nothing_on_a_record_with_a_repeated_label(store, answer):
    service = _service()
    _arm(service, store, _LABELS)
    result = await _turn(service, store, answer)
    assert result.message == (
        "I'm not sure which one you mean by that number. Say the name, or 'never mind' to "
        "leave them alone."
    )
    assert result.message == REJECTED_LABELS_REASK
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_after_the_re_ask_a_name_binds_and_never_mind_closes(store):
    service = _service()
    _arm(service, store, _LABELS)
    await _turn(service, store, "5")
    confirm = await _turn(service, store, "review prs")
    assert confirm.message == 'Delete the to-do "review prs"? (yes/no)'
    store["sid"] = f"e2e-2758-{uuid4()}"
    service = _service()
    _arm(service, store, _LABELS)
    await _turn(service, store, "5")
    result = await _turn(service, store, "never mind")
    assert result.message == "Okay — I haven't touched your to-dos. Nothing has been deleted."
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_a_second_number_releases_the_pick_and_binds_nothing(monkeypatch, store):
    """No loop: the second number in a row lets the question go (issue 2746's mark),
    and the turn is read like any other message."""
    from services.intent_service import delete_todo_pick

    released = []
    real = delete_todo_pick.note_released
    monkeypatch.setattr(delete_todo_pick, "note_released", lambda: (released.append(1), real())[1])
    service = _service()
    _arm(service, store, _LABELS)
    await _turn(service, store, "5")
    assert released == []
    result = await _turn(service, store, "5")
    assert released == [1]
    assert result.message != REJECTED_LABELS_REASK
    assert not result.message.startswith("Delete the to-do")
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_a_whole_title_still_binds_by_name(store):
    service = _service()
    _arm(service, store, _LABELS)
    confirm = await _turn(service, store, "audit the current navigation")
    assert confirm.message == 'Delete the to-do "audit the current navigation"? (yes/no)'
    service = _service()
    store["sid"] = f"e2e-2758-{uuid4()}"
    _arm(service, store, _LABELS)
    confirm = await _turn(service, store, "zz throwaway two, number 3")
    assert confirm.message == 'Delete the to-do "zz throwaway two"? (yes/no)'
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_a_title_two_entries_share_does_not_bind_with_a_number(store):
    service = _service()
    _arm(service, store, _LABELS)
    result = await _turn(service, store, "call mom, number 1")
    assert result.message == REJECTED_LABELS_REASK
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_never_mind_still_closes_the_pick(store):
    service = _service()
    _arm(service, store, _LABELS)
    result = await _turn(service, store, "never mind")
    assert result.message == "Okay — I haven't touched your to-dos. Nothing has been deleted."
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_distinct_labels_bind_by_label_as_before(store):
    """The control: the same lines with one number each."""
    service = _service()
    _arm(service, store, [2, 3, 4, 5, 6, 7])
    confirm = await _turn(service, store, "5")
    assert confirm.message == 'Delete the to-do "zz throwaway two"? (yes/no)'


@pytest.mark.asyncio
async def test_a_record_with_no_labels_binds_by_position_as_before(store):
    service = _service()
    _arm(service, store, None)
    confirm = await _turn(service, store, "5")
    assert confirm.message == 'Delete the to-do "audit the current navigation"? (yes/no)'


# --- the served path that wrote such a record -------------------------------------------


def _show_grouped(store):
    """The list as "show my to-dos" records it: "call mom" is one line of two copies."""
    t = store["todos"]
    lines = [[t[0], t[1]], [t[2]], [t[3]], [t[4]], [t[5]]]
    TodoIntentHandlers._remember_numbered_list(
        store["sid"],
        _USER,
        "todos",
        [line[0].id for line in lines],
        [line[0].text for line in lines],
        groups=[[x.id for x in line] for line in lines],
    )


_TAIL = (
    "Which one should I delete first? Say the number or the name, or 'never mind' to "
    "leave them alone."
)


async def _say(monkeypatch, service, store, message, router_targets=None):
    h._classified(monkeypatch, service, message, router_targets)
    return await _turn(service, store, message)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,targets", [("delete all my to-dos", ["all"]), ("delete to-dos 1 through 5", ["1-5"])]
)
async def test_a_set_over_a_grouped_line_lists_each_line_once(monkeypatch, store, message, targets):
    """``all`` fails before the fix: ``(1) "call mom" (×2)`` was listed twice, once per
    copy, so two lines carried the number 1. The range is the control: it already
    named each line once."""
    _show_grouped(store)
    service = _service()
    ask = await _say(monkeypatch, service, store, message, targets)
    assert [line for line in ask.message.splitlines() if line] == [
        "I can delete one to-do at a time for now. You asked about these:",
        '1. "call mom" (×2)',
        '2. "zz throwaway one"',
        '3. "zz throwaway two"',
        '4. "audit the current navigation"',
        '5. "review prs"',
        _TAIL,
    ]
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_the_number_shown_is_the_line_asked_about(monkeypatch, store):
    """The served turn: "5" asks about the line that shows 5, and "1" about the
    grouped line, one copy of it."""
    _show_grouped(store)
    service = _service()
    await _say(monkeypatch, service, store, "delete all my to-dos", ["all"])
    confirm = await _say(monkeypatch, service, store, "5")
    assert confirm.message == 'Delete the to-do "review prs"? (yes/no)'
    store["sid"] = f"e2e-2758-{uuid4()}"
    _show_grouped(store)
    service = _service()
    await _say(monkeypatch, service, store, "delete all my to-dos", ["all"])
    confirm = await _say(monkeypatch, service, store, "1")
    assert confirm.message == 'Delete one of your 2 "call mom" to-dos? (yes/no)'
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_a_range_past_the_first_line_keeps_the_numbers_shown(monkeypatch, store):
    """Issue 2752's served turn 2: the pick is armed over the lines named, with the
    numbers the person was shown, and "4" asks about the line that shows 4."""
    _show_grouped(store)
    service = _service()
    ask = await _say(monkeypatch, service, store, "delete to-dos 2 through 4", ["2-4"])
    assert [line for line in ask.message.splitlines() if line] == [
        "I can delete one to-do at a time for now. You asked about these:",
        '(2) "zz throwaway one"',
        '(3) "zz throwaway two"',
        '(4) "audit the current navigation"',
        _TAIL,
    ]
    confirm = await _say(monkeypatch, service, store, "4")
    assert confirm.message == 'Delete the to-do "audit the current navigation"? (yes/no)'
    assert store["deleted"] == []


# --- the binder's own functions ---------------------------------------------------------


def test_label_bind_never_takes_one_of_two_equal_labels():
    assert _label_bind("1", [1, 1, 2]) == ("not_a_label", None)
    assert _label_bind("number 1", [1, 1, 2]) == ("not_a_label", None)
    assert _label_bind("2", [1, 1, 2]) == ("bound", 2)
    assert _label_bind("4", [2, 4, 6]) == ("bound", 1)


def test_position_reading_is_a_number_or_an_ordinal_word_only():
    assert _position_reading("5", 6)
    assert _position_reading("the fifth one", 6)
    assert _position_reading("call 3 vendors", 6)
    assert not _position_reading("audit the current navigation", 6)
    assert not _position_reading("never mind", 6)
    assert not _position_reading("", 6)


@pytest.mark.asyncio
async def test_the_ordinary_re_ask_numbers_the_lines_and_then_reads_those_numbers(store):
    """An answer that is no number and no name takes the pick's ordinary re-ask, which
    numbers the lines 1..k. The record drops the bad labels with it, so the number
    the person then sees is the line they get."""
    service = _service()
    _arm(service, store, _LABELS)
    result = await _turn(service, store, "that one")
    assert result.message.splitlines()[:7] == [
        "Still not sure which to-do you mean — you have:",
        "1. call mom",
        "2. call mom",
        "3. zz throwaway one",
        "4. zz throwaway two",
        "5. audit the current navigation",
        "6. review prs",
    ]
    confirm = await _turn(service, store, "5")
    assert confirm.message == 'Delete the to-do "audit the current navigation"? (yes/no)'
    assert store["deleted"] == []
