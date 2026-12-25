"""Issue 2735: "the overdue one" on a delete pick with a GROUPED line is resolved over
every copy, by id (CXO's three forms, mail 01MAABZ7RRV7FFVS5ZWRE7ZSWV; Arch's
conditions, mails 01MAA7XCC38ZHEENDBQJN8TSCN and 01MAABZ8NNCJ83B09X84BCWWR5).

Served 2026-12-20: a group of four "call mom" with two overdue copies answered "the
overdue one" with "Delete one of your 4 "call mom" to-dos? (yes/no)".

Drives the REAL ``IntentService.process_intent``; only the LLM boundary and the to-do
store are replaced. Overdue copies are due in December 2020 and the others in 2099, so
the real clock decides nothing here.

Issue 2794 (Arch 01MAMP7NZ2, CXO 01MAMTR5S9, 2026-12-24): a list line is now one title
AND one due date, so "four call mom, two overdue" is two lines, not one group. What
moved here, each named in 2794's landing: the pick shows dated lines; 2735's form 2
(a pick over one line's mixed-date copies) is retired and "the overdue one" over
separate dated lines takes 2729's pick over lines, with the list's own line words,
the numbers the person saw, and the number-only tail when the titles are the same;
a number on a dated line asks that line's confirm with its date; the result after a
delete counts the title. Forms 1 and 3 stand.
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
    No list is shown: "delete the call mom todo" asks the pick over the lines, one per
    title and due date (issue 2794)."""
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


_HEAD = "Which to-do should I delete?"
_LATER_TAG = "(due Thu, Jan 1, 2099)"


async def _pick(service, state, lines=None):
    """The pick every test starts from. ``lines``: its numbered lines, whole and in
    order, when the test pins them; every pick is still checked for the head, the
    tail and one line per title-and-date."""
    pick = await _turn(service, state, "delete the call mom todo")
    body = pick.message.split("\n")
    shown = [ln for ln in body if ln[:1].isdigit()]
    assert body[0] == _HEAD and pick.message.endswith(_TAIL)
    assert len(set(ln.split(". ", 1)[1] for ln in shown)) == len(shown)  # no two lines equal
    if lines is not None:
        assert shown == lines
    return pick


# ── form 1: several overdue copies on the same day ──


@pytest.mark.asyncio
async def test_two_overdue_copies_on_one_day_ask_one_confirm_that_says_so(monkeypatch):
    """The served case: copies 1 and 3 of four are overdue, same day. Never "one of
    your 4"; the first overdue copy is armed by id (Arch), and yes deletes it."""
    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(
        service,
        state,
        lines=[
            "1. call mom (overdue, was due Sat, Dec 19, 2020) (×2)",
            f"2. call mom {_LATER_TAG} (×2)",
            f"3. call mom tomorrow {_LATER_TAG} (×2)",
        ],
    )
    confirm = await _turn(service, state, "the overdue one")
    assert confirm.message == (
        'Delete one of your 2 overdue "call mom" to-dos (due Dec 19, 2020)? (yes/no)'
    )
    # Issue 2794 (CXO 01MAMYHAPA): the date now says its year when it is not the person's
    # current year. Never the ISO form.
    assert "one of your 4" not in confirm.message and "2020-12" not in confirm.message
    rec = _record(service, state)
    assert rec["todo_id"] == state["todos"][0].id
    assert rec[GROUP_COPY_IDS_KEY] == [state["todos"][0].id, state["todos"][2].id]
    done = await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][0].id]
    # Issue 2794 (CXO): the number counts the title, and the line's date is said (with
    # its year: 2020 is not the person's current year).
    assert (
        done.message == 'Deleted one "call mom" (due Dec 19, 2020). 3 "call mom" to-dos are left.'
    )


@pytest.mark.asyncio
async def test_the_first_overdue_copy_is_armed_even_when_it_is_not_the_first_copy(monkeypatch):
    state = _store(monkeypatch, mom=(_LATER, _past(19), _LATER, _past(19)))
    service = _service()
    await _pick(service, state)
    confirm = await _turn(service, state, "the overdue one")
    assert confirm.message == (
        'Delete one of your 2 overdue "call mom" to-dos (due Dec 19, 2020)? (yes/no)'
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
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 19, 2020)? (yes/no)'
    rec = _record(service, state)
    assert rec["todo_id"] == state["todos"][2].id
    assert "copies" not in rec
    done = await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][2].id]
    # Issue 2821 (CXO 01MANB33XJ): the result says the date the question said and how
    # many of the title are left. Before: 'Deleted the to-do "call mom".'
    assert done.message == (
        'Deleted the to-do "call mom" (due Dec 19, 2020). 3 "call mom" to-dos are left.'
    )


@pytest.mark.asyncio
async def test_a_group_whose_first_copy_is_the_only_overdue_one_says_its_date(monkeypatch):
    state = _store(monkeypatch, mom=(_past(18), _LATER, _LATER, _LATER))
    service = _service()
    await _pick(service, state)
    confirm = await _turn(service, state, "the overdue one")
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 18, 2020)? (yes/no)'
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][0].id]


# ── overdue on different days: separate dated lines, so 2729's pick over lines ──
# (2735's form 2, a pick over one line's mixed-date copies, is retired by issue 2794.)

_OVERDUE_LINES = (
    "(1) call mom (overdue, was due Thu, Dec 17, 2020)\n"
    "\n"
    "(3) call mom (overdue, was due Sat, Dec 19, 2020)\n"
    "\n"
    "Say the number, or 'never mind' to leave them alone."
)


@pytest.mark.asyncio
async def test_overdue_rows_on_different_days_ask_2729s_pick_over_their_lines_2794(monkeypatch):
    """Arch's one test for the retired form: the same title overdue on two days is two
    lines, and "the overdue one" asks 2729's pick over them: the list's own line
    words, the numbers the person saw (1 and 3), and no "or the name" (CXO: every
    line has the same title)."""
    state = _store(monkeypatch, mom=(_past(17), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(
        service,
        state,
        lines=[
            "1. call mom (overdue, was due Thu, Dec 17, 2020)",
            f"2. call mom {_LATER_TAG} (×2)",
            "3. call mom (overdue, was due Sat, Dec 19, 2020)",
            f"4. call mom tomorrow {_LATER_TAG} (×2)",
        ],
    )
    pick = await _turn(service, state, "the overdue one")
    assert pick.message == "More than one of these is overdue:\n\n" + _OVERDUE_LINES
    pa = _armed(service, state)["pending_action"]
    assert pa["pick_ids"] == [state["todos"][0].id, state["todos"][2].id]
    confirm = await _turn(service, state, "3")
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 19, 2020)? (yes/no)'
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][2].id]


@pytest.mark.asyncio
async def test_the_overdue_one_again_on_the_overdue_pick_does_not_loop(monkeypatch):
    state = _store(monkeypatch, mom=(_past(17), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    first = await _turn(service, state, "the overdue one")
    second = await _turn(service, state, "the overdue one")
    assert second.message != first.message
    # The ordinary re-ask, over the same lines, still with the number-only tail (the
    # titles are identical) and never offering "the overdue one".
    assert second.message == (
        "Still not sure which to-do you mean — you have:\n\n" + _OVERDUE_LINES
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
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 17, 2020)? (yes/no)'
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
    """Two titles, each with one overdue row on its own dated line. The titles differ,
    so the tail still offers the name."""
    state = _store(
        monkeypatch,
        mom=(_LATER, _past(19), _LATER, _LATER),
        tomorrow=(_LATER, _past(18)),
    )
    service = _service()
    await _pick(
        service,
        state,
        lines=[
            f"1. call mom {_LATER_TAG} (×3)",
            "2. call mom (overdue, was due Sat, Dec 19, 2020)",
            f"3. call mom tomorrow {_LATER_TAG}",
            "4. call mom tomorrow (overdue, was due Fri, Dec 18, 2020)",
        ],
    )
    subset = await _turn(service, state, "the overdue one")
    assert subset.message == (
        "More than one of these is overdue:\n"
        "\n"
        "(2) call mom (overdue, was due Sat, Dec 19, 2020)\n"
        "\n"
        "(4) call mom tomorrow (overdue, was due Fri, Dec 18, 2020)\n"
        "\n" + _TAIL
    )
    again = await _turn(service, state, "the overdue one")  # the ordinary re-ask; no loop
    assert "More than one of these is overdue" not in again.message
    confirm = await _turn(service, state, "2")
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 19, 2020)? (yes/no)'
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
async def test_a_number_on_the_pick_asks_that_lines_confirm_with_its_date_2794(monkeypatch):
    """Named by number: the line's own copies (two, not the title's four), and its
    date because another line has the same title (CXO 01MAMTR5S9). The line's ids
    are the two copies on that date."""
    state = _store(monkeypatch, mom=(_past(19), _LATER, _past(19), _LATER))
    service = _service()
    await _pick(service, state)
    confirm = await _turn(service, state, "1")
    assert confirm.message == (
        'Delete one of your 2 "call mom" to-dos (due Dec 19, 2020)? (yes/no)'
    )
    assert _record(service, state)[GROUP_COPY_IDS_KEY] == [
        state["todos"][0].id,
        state["todos"][2].id,
    ]
    done = await _turn(service, state, "yes")
    assert (
        done.message == 'Deleted one "call mom" (due Dec 19, 2020). 3 "call mom" to-dos are left.'
    )


@pytest.mark.asyncio
async def test_a_number_on_a_line_no_other_line_shares_keeps_the_plain_confirm_2794(monkeypatch):
    """No other line has the title: the confirm and the result stay as they were."""
    state = _store(monkeypatch, mom=(_LATER, _LATER, _LATER, _LATER))
    service = _service()
    await _pick(
        service,
        state,
        lines=[f"1. call mom {_LATER_TAG} (×4)", f"2. call mom tomorrow {_LATER_TAG} (×2)"],
    )
    confirm = await _turn(service, state, "1")
    assert confirm.message == 'Delete one of your 4 "call mom" to-dos? (yes/no)'
    done = await _turn(service, state, "yes")
    assert done.message == 'Deleted one "call mom". 3 are left on your list.'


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
