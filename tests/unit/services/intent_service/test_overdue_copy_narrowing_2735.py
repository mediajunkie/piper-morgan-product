"""Issue 2735: "the overdue one" on a delete pick with a GROUPED line is resolved over
every copy, by id (CXO's three forms, mail 01MAABZ7RRV7FFVS5ZWRE7ZSWV; Arch's
conditions, mails 01MAA7XCC38ZHEENDBQJN8TSCN and 01MAABZ8NNCJ83B09X84BCWWR5).

Served 2026-12-20: a group of four "call mom" with two overdue copies answered "the
overdue one" with "Delete one of your 4 "call mom" to-dos? (yes/no)".

Drives the REAL ``IntentService.process_intent``; only the LLM boundary and the to-do
store are replaced. Overdue copies are due in December 2020 and the others in 2099, so
the real clock decides nothing here.
"""

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from services.intent_service.destructive_confirm import GROUP_COPY_IDS_KEY
from services.intent_service.overdue_copy_narrowing import narrow_overdue_copies
from tests.unit.services.intent_service.test_grouped_confirm_ordinal_2735 import (
    _USER,
    _armed,
    _NoService,
    _record,
    _service,
    _todo,
    _turn,
)

_LATER = datetime(2099, 1, 1, tzinfo=timezone.utc)
_TAIL = "Say the number or the name, or 'never mind' to leave them alone."


def _past(day):
    return datetime(2020, 12, day, tzinfo=timezone.utc)  # all-day, long overdue


def _store(monkeypatch, mom, tomorrow=(_LATER, _LATER)):
    """Four "call mom" copies with the due dates given, then two "call mom tomorrow".
    No list is shown: "delete the call mom todo" asks the pick over the two lines."""
    from services.todo.todo_management_service import TodoManagementService

    t = [_todo("call mom", d) for d in mom] + [_todo("call mom tomorrow", d) for d in tomorrow]
    state = {"todos": t, "deleted": [], "sid": f"e2e-2735-copies-{uuid4()}"}

    async def _list_todos(self, user_id, include_completed=False):
        return [x for x in state["todos"] if x.id not in set(state["deleted"])]

    async def _delete(self, todo_id, user_id):
        state["deleted"].append(str(todo_id))
        return True

    monkeypatch.setattr(TodoManagementService, "list_todos", _list_todos)
    monkeypatch.setattr(TodoManagementService, "delete_todo", _delete)
    return state


async def _pick(service, state):
    pick = await _turn(service, state, "delete the call mom todo")
    assert "call mom (×4)" in pick.message and "call mom tomorrow (×2)" in pick.message
    return pick


# ── form 1: several overdue copies on the same day ──


@pytest.mark.asyncio
async def test_two_overdue_copies_on_one_day_ask_one_confirm_that_says_so(monkeypatch):
    """The served case: copies 1 and 3 of four are overdue, same day. Never "one of
    your 4"; the first overdue copy is armed by id (Arch), and yes deletes it."""
    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    confirm = await _turn(service, state, "the overdue one")
    assert confirm.message == (
        'Delete one of your 2 overdue "call mom" to-dos (due Dec 19)? (yes/no)'
    )
    assert "one of your 4" not in confirm.message and "2020" not in confirm.message
    rec = _record(service, state)
    assert rec["todo_id"] == state["todos"][0].id
    assert rec[GROUP_COPY_IDS_KEY] == [state["todos"][0].id, state["todos"][2].id]
    done = await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][0].id]
    assert done.message == 'Deleted one "call mom". 3 are left on your list.'


@pytest.mark.asyncio
async def test_the_first_overdue_copy_is_armed_even_when_it_is_not_the_first_copy(monkeypatch):
    state = _store(monkeypatch, mom=(_LATER, _past(19), _LATER, _past(19)))
    service = _service()
    await _pick(service, state)
    confirm = await _turn(service, state, "the overdue one")
    assert confirm.message == (
        'Delete one of your 2 overdue "call mom" to-dos (due Dec 19)? (yes/no)'
    )
    assert _record(service, state)["todo_id"] == state["todos"][1].id
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][1].id]


@pytest.mark.asyncio
async def test_an_ordinal_after_the_narrowed_confirm_counts_the_overdue_copies(monkeypatch):
    """ "The second one" after "one of your 2 overdue" is the second OVERDUE copy; "the
    third one" is past them and asks the same confirm again."""
    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    narrowed = await _turn(service, state, "the overdue one")
    again = await _turn(service, state, "the third one")
    assert again.message == narrowed.message and state["deleted"] == []
    await _turn(service, state, "the second one")
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][2].id]


# ── form 3 and Arch's pin: one overdue copy, wherever it sits ──


@pytest.mark.asyncio
async def test_a_group_whose_third_copy_is_the_overdue_one_binds_that_copy(monkeypatch):
    """Arch's pin. Before: the group read as not overdue (its first copy is not), so
    the answer was "None of these is overdue."."""
    state = _store(monkeypatch, mom=(_LATER, _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    confirm = await _turn(service, state, "the overdue one")
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 19)? (yes/no)'
    rec = _record(service, state)
    assert rec["todo_id"] == state["todos"][2].id
    assert "copies" not in rec
    done = await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][2].id]
    assert done.message == 'Deleted the to-do "call mom".'


@pytest.mark.asyncio
async def test_a_group_whose_first_copy_is_the_only_overdue_one_says_its_date(monkeypatch):
    state = _store(monkeypatch, mom=(_past(18), _LATER, _LATER, _LATER))
    service = _service()
    await _pick(service, state)
    confirm = await _turn(service, state, "the overdue one")
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 18)? (yes/no)'
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][0].id]


# ── form 2: several overdue copies on different days ──


@pytest.mark.asyncio
async def test_overdue_copies_on_different_days_ask_a_pick_over_those_copies(monkeypatch):
    state = _store(monkeypatch, mom=(_past(17), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    pick = await _turn(service, state, "the overdue one")
    assert pick.message == (
        "More than one of these is overdue:\n"
        "1. call mom (due Dec 17)\n"
        "2. call mom (due Dec 19)\n"
        "\n"
        "Say the number, or 'never mind' to leave them alone."
    )
    pa = _armed(service, state)["pending_action"]
    assert pa["pick_ids"] == [state["todos"][0].id, state["todos"][2].id]
    confirm = await _turn(service, state, "2")
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 19)? (yes/no)'
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][2].id]


@pytest.mark.asyncio
async def test_the_overdue_one_again_on_the_copy_pick_does_not_loop(monkeypatch):
    state = _store(monkeypatch, mom=(_past(17), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    first = await _turn(service, state, "the overdue one")
    second = await _turn(service, state, "the overdue one")
    assert second.message != first.message
    # The ordinary re-ask, over the same copies, still with the number-only tail (the
    # titles are identical) and never offering "the overdue one".
    assert second.message == (
        "Still not sure which to-do you mean — you have:\n"
        "1. call mom (due Dec 17)\n"
        "2. call mom (due Dec 19)\n"
        "\n"
        "Say the number, or 'never mind' to leave them alone."
    )
    assert "or the name" not in second.message and "overdue one" not in second.message
    assert state["deleted"] == []


@pytest.mark.asyncio
async def test_a_number_after_the_copy_picks_re_ask_still_gets_the_dated_confirm(monkeypatch):
    """The date words stay on the record through the re-arm."""
    state = _store(monkeypatch, mom=(_past(17), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "the overdue one")
    await _turn(service, state, "the overdue one")
    confirm = await _turn(service, state, "1")
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 17)? (yes/no)'
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][0].id]


@pytest.mark.asyncio
async def test_a_third_unresolved_answer_on_the_copy_pick_releases_it(monkeypatch):
    state = _store(monkeypatch, mom=(_past(17), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "the overdue one")
    await _turn(service, state, "the overdue one")
    await _turn(service, state, "the overdue one")
    assert _armed(service, state) is None and state["deleted"] == []


@pytest.mark.asyncio
async def test_never_mind_on_the_copy_pick_deletes_nothing(monkeypatch):
    state = _store(monkeypatch, mom=(_past(17), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    await _turn(service, state, "the overdue one")
    await _turn(service, state, "never mind")
    assert state["deleted"] == [] and _armed(service, state) is None


# ── overdue copies in several lines: 2729's subset pick, then the line's own form ──


@pytest.mark.asyncio
async def test_overdue_copies_in_two_lines_ask_the_subset_pick_over_the_lines(monkeypatch):
    """Neither group's FIRST copy is overdue; both lines still count."""
    state = _store(
        monkeypatch,
        mom=(_LATER, _past(19), _LATER, _LATER),
        tomorrow=(_LATER, _past(18)),
    )
    service = _service()
    await _pick(service, state)
    subset = await _turn(service, state, "the overdue one")
    assert subset.message == (
        "More than one of these is overdue:\n"
        "1. call mom (×4)\n"
        "2. call mom tomorrow (×2)\n"
        "\n" + _TAIL
    )
    again = await _turn(service, state, "the overdue one")  # the ordinary re-ask; no loop
    assert "More than one of these is overdue" not in again.message
    confirm = await _turn(service, state, "1")
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 19)? (yes/no)'
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][1].id]


# ── nothing overdue, and what this never touches ──


@pytest.mark.asyncio
async def test_no_overdue_copy_anywhere_says_none_is_overdue(monkeypatch):
    state = _store(monkeypatch, mom=(_LATER, _LATER, _LATER, _LATER))
    service = _service()
    await _pick(service, state)
    reply = await _turn(service, state, "the overdue one")
    assert reply.message.startswith("None of these is overdue.")
    assert state["deleted"] == []


@pytest.mark.asyncio
async def test_a_number_on_the_pick_still_asks_the_plain_group_confirm(monkeypatch):
    """Named by number, not by date: today's line, no date, the whole group's ids."""
    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    confirm = await _turn(service, state, "1")
    assert confirm.message == 'Delete one of your 4 "call mom" to-dos? (yes/no)'
    assert _record(service, state)[GROUP_COPY_IDS_KEY] == [t.id for t in state["todos"][:4]]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "payload",
    [
        {"verb": "complete", "pick_line_ids": [["a", "b"], ["c"]]},  # not the delete pick
        {"verb": "delete", "pick_line_ids": [["a"], ["c"]]},  # no grouped line
        {"verb": "delete", "pick_line_ids": None},  # a record with no lines
        {"verb": "delete", "pick_line_ids": [["a", "b"]]},  # lines do not match the ids
    ],
)
async def test_the_narrowing_leaves_other_picks_alone_without_reading_anything(payload):
    out = await narrow_overdue_copies(
        payload,
        ids=["a", "c"],
        texts=["x", "y"],
        labels=None,
        session_id="s",
        user_id=_USER,
        intent_service=_NoService(),
        user_today=None,
        user_zone=None,
    )
    assert out is None
