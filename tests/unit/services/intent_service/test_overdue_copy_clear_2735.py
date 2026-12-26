"""Issue 2735, the clear pick: "the overdue one" on a GROUPED line is narrowed to its
overdue copies first, then clear's three branches act on ONE copy, by id (Arch, mail
01MAAF66KM8SAZ2TJTPA73W2M8; CXO's forms, mail 01MAAF1NDWW0M91YK5Y048PEED).

Before: the clear pick judged a grouped line by its first copy, as delete did.

The clear pick's record is armed here as the pick arms it (``_pick_offer``), then every
answer goes through the REAL ``IntentService.process_intent``. The to-do store and the
person's stored meaning of "clear" are replaced. Overdue copies are due in December
2020 and the others in 2099, so the real clock decides nothing here.
"""

from uuid import uuid4

import pytest

from services.intent_service import delete_todo_pick as dtp
from services.intent_service import overdue_copy_clear as occl
from services.intent_service import overdue_copy_complete as occ
from services.intent_service.clear_todos import _clear_disclosure_clause
from services.intent_service.reminder_clear import (
    CLEAR_VERB_QUESTION_KIND,
    VALUE_COMPLETE,
    VALUE_DELETE,
    _due_iso,
    inference_key,
    variant_one_question,
)
from tests.unit.services.intent_service.test_overdue_copy_complete_2735 import (
    _LATER,
    _NUMBER_ONLY,
    _USER,
    _armed,
    _past,
    _service,
    _todo,
    _turn,
)

_DONE_DATED = "Nice - I've marked 'call mom' (due Dec 19, 2020) as done. Good progress!"
# Issue 2830 (CXO, mail 01MANTYZHW0HA85AWDFG1VM36T): the sentence says the lead's noun.
# Every question in this file names a to-do, so it reads "… 'clear' on a to-do, …".
# Before 2830 this was variant_one_question("clear", "reminder"): the lead said "to-do"
# and the sentence said "reminder".
_RATIFIED = variant_one_question("clear", "todo")
_SENTENCE = (
    "Before I touch these — when you say 'clear' on a to-do, do you want me to mark it "
    "done, or delete it? I'll remember for next time. "
    'Say "forget my clear preference" to undo that.'
)


def _store(monkeypatch, mom, meaning=None):
    """Four "call mom" copies and two "call mom tomorrow", and what 'clear' means for
    this person (None: never said)."""
    from services.intent_service import verified_inference as vi
    from services.todo.todo_management_service import TodoManagementService

    t = [_todo("call mom", d) for d in mom] + [_todo("call mom tomorrow", _LATER) for _ in "ab"]
    state = {"todos": t, "completed": [], "deleted": [], "sid": f"e2e-2735-clear-{uuid4()}"}

    async def _list_todos(self, user_id, include_completed=False):
        gone = set(state["completed"]) | set(state["deleted"])
        return [x for x in state["todos"] if x.id not in gone]

    async def _complete(self, todo_id, user_id):
        state["completed"].append(str(todo_id))
        return next(x for x in state["todos"] if x.id == str(todo_id))

    async def _delete(self, todo_id, user_id):
        state["deleted"].append(str(todo_id))
        return True

    real = vi.get_verified_inference

    async def _meaning(user_id, key, *a, **kw):
        if key == inference_key("clear"):
            return {"value": meaning} if meaning else None
        return await real(user_id, key, *a, **kw)

    monkeypatch.setattr(TodoManagementService, "list_todos", _list_todos)
    monkeypatch.setattr(TodoManagementService, "complete_todo", _complete)
    monkeypatch.setattr(TodoManagementService, "delete_todo", _delete)
    monkeypatch.setattr(vi, "get_verified_inference", _meaning)
    return state


def _lines(todos):
    """The list's lines since issue 2794: one line per title and due date, in the
    order each first appears. (Before issue 2807 these tests armed all four "call mom"
    copies as ONE line whatever their dates, a line no list can show any more.)"""
    lines = {}
    for todo in todos:
        lines.setdefault((todo.text, todo.due_date), []).append(todo)
    return list(lines.values())


def _display(lines):
    return [f"{ln[0].text} (×{len(ln)})" if len(ln) > 1 else ln[0].text for ln in lines]


def _arm_clear_pick(service, state, message="clear the ninth one", lines=None):
    """The clear pick over the list's lines, as the pick arms it. ``lines``: a test
    that arms a line the list could not have shown passes its own."""
    lines = lines or _lines(state["todos"])
    record = dtp._pick_offer(
        _USER,
        "todo",
        [line[0].id for line in lines],
        [line[0].text for line in lines],
        [_due_iso(line[0], "todo") for line in lines],
        # A clear pick is armed only by a position the list does not hold
        # (reminder_clear's two position paths), so this is the kind of message it
        # stores. A named clear ("clear the call mom todo") goes to the prose carrier.
        message,
        "q",
        copies=[len(line) for line in lines],
        display=_display(lines),
        verb=dtp.VERB_CLEAR,
        line_ids=[[x.id for x in line] for line in lines],
    )
    service.workflow_offer_service.set_pending_offer(state["sid"], record, user_id=_USER)


async def _overdue_one(monkeypatch, mom, meaning=None, message="clear the ninth one"):
    state = _store(monkeypatch, mom, meaning)
    service = _service()
    _arm_clear_pick(service, state, message)
    out = await _turn(service, state, "the overdue one")
    return service, state, out


# ── 'clear' means done ──


@pytest.mark.asyncio
async def test_done_one_overdue_copy_completes_at_once_with_date_and_disclosure(monkeypatch):
    service, state, out = await _overdue_one(
        monkeypatch, (_LATER, _LATER, _past(19), _LATER), VALUE_COMPLETE
    )
    assert out.message == f"{_DONE_DATED}\n\n{_clear_disclosure_clause()}"
    assert state["completed"] == [state["todos"][2].id] and state["deleted"] == []


@pytest.mark.asyncio
async def test_done_two_overdue_copies_on_one_day_ask_the_complete_yes_no(monkeypatch):
    service, state, out = await _overdue_one(
        monkeypatch, (_LATER, _past(19), _LATER, _past(19)), VALUE_COMPLETE
    )
    assert out.message == 'Mark one of your 2 overdue "call mom" to-dos as done? (yes/no)'
    record = _armed(service, state)["pending_action"]
    assert record["kind"] == occ.COMPLETE_COPY_KIND
    assert record["todo_id"] == state["todos"][1].id
    done = await _turn(service, state, "yes")
    assert done.message == _DONE_DATED
    assert state["completed"] == [state["todos"][1].id] and state["deleted"] == []


# ── 'clear' means delete ──


@pytest.mark.asyncio
async def test_delete_one_overdue_copy_asks_the_dated_one_row_confirm(monkeypatch):
    service, state, out = await _overdue_one(
        monkeypatch, (_LATER, _LATER, _past(19), _LATER), VALUE_DELETE
    )
    assert out.message == 'Delete the to-do "call mom" (due Dec 19, 2020)? (yes/no)'
    assert state["deleted"] == []
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][2].id] and state["completed"] == []


@pytest.mark.asyncio
async def test_delete_two_overdue_copies_on_one_day_ask_deletes_form_one(monkeypatch):
    service, state, out = await _overdue_one(
        monkeypatch, (_past(19), _LATER, _past(19), _LATER), VALUE_DELETE
    )
    assert (
        out.message == 'Delete one of your 2 overdue "call mom" to-dos (due Dec 19, 2020)? (yes/no)'
    )
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][0].id] and state["completed"] == []


# ── no stored meaning: the verb question, over ONE copy's id ──


@pytest.mark.asyncio
async def test_no_meaning_one_overdue_copy_asks_the_verb_question_over_that_copy(monkeypatch):
    service, state, out = await _overdue_one(monkeypatch, (_LATER, _LATER, _past(19), _LATER))
    assert out.message == f'You want to clear the to-do "call mom" (due Dec 19, 2020). {_RATIFIED}'
    record = _armed(service, state)["pending_action"]
    assert record["kind"] == CLEAR_VERB_QUESTION_KIND
    assert record["clear_target_ids"] == [state["todos"][2].id]
    assert state["completed"] == [] and state["deleted"] == []


@pytest.mark.asyncio
async def test_no_meaning_two_on_one_day_ask_the_verb_question_naming_the_count(monkeypatch):
    """CXO: name the count, over the first overdue copy."""
    service, state, out = await _overdue_one(monkeypatch, (_LATER, _past(19), _LATER, _past(19)))
    assert out.message == (
        f'You want to clear one of your 2 overdue "call mom" to-dos (due Dec 19, 2020). {_RATIFIED}'
    )
    record = _armed(service, state)["pending_action"]
    assert record["clear_target_ids"] == [state["todos"][1].id]
    assert record["clear_target_texts"] == ["call mom"]
    assert state["completed"] == [] and state["deleted"] == []


# ── several days: since issue 2794 those are several LINES, so issue 2729's pick over
# the overdue lines asks (each keeping the number the person saw), then the three
# branches on the number. Issue 2807 removed the pick over one line's copies. ──


@pytest.mark.parametrize("meaning", [None, VALUE_COMPLETE, VALUE_DELETE])
@pytest.mark.asyncio
async def test_overdue_rows_on_different_days_ask_2729s_pick_over_their_lines(monkeypatch, meaning):
    """The lines here are (1) call mom, Dec 17; (2) call mom ×2, 2099; (3) call mom,
    Dec 19; (4) call mom tomorrow ×2."""
    service, state, out = await _overdue_one(
        monkeypatch, (_past(17), _LATER, _past(19), _LATER), meaning
    )
    assert out.message.startswith("More than one of these is overdue:")
    assert "(1) call mom" in out.message and "(3) call mom" in out.message
    assert "(2)" not in out.message and "(4)" not in out.message
    assert out.message.endswith(_NUMBER_ONLY)
    record = _armed(service, state)["pending_action"]
    assert record["verb"] == dtp.VERB_CLEAR
    assert record["pick_ids"] == [state["todos"][0].id, state["todos"][2].id]
    assert "pick_due_words" not in record  # issue 2807: no record of a pick over copies
    assert state["completed"] == [] and state["deleted"] == []


@pytest.mark.asyncio
async def test_a_number_on_the_overdue_lines_pick_completes_that_row_when_clear_means_done(
    monkeypatch,
):
    service, state, _ = await _overdue_one(
        monkeypatch, (_past(17), _LATER, _past(19), _LATER), VALUE_COMPLETE
    )
    done = await _turn(service, state, "3")
    assert done.message == f"{_DONE_DATED}\n\n{_clear_disclosure_clause()}"
    assert state["completed"] == [state["todos"][2].id]


@pytest.mark.asyncio
async def test_a_number_on_the_overdue_lines_pick_asks_the_dated_confirm_when_clear_means_delete(
    monkeypatch,
):
    service, state, _ = await _overdue_one(
        monkeypatch, (_past(17), _LATER, _past(19), _LATER), VALUE_DELETE
    )
    confirm = await _turn(service, state, "1")
    assert confirm.message == 'Delete the to-do "call mom" (due Dec 17, 2020)? (yes/no)'
    await _turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][0].id]


@pytest.mark.asyncio
async def test_a_number_on_the_overdue_lines_pick_asks_the_verb_question_with_no_meaning(
    monkeypatch,
):
    service, state, _ = await _overdue_one(monkeypatch, (_past(17), _LATER, _past(19), _LATER))
    ask = await _turn(service, state, "3")
    assert ask.message == f'You want to clear the to-do "call mom" (due Dec 19, 2020). {_RATIFIED}'
    assert _armed(service, state)["pending_action"]["clear_target_ids"] == [state["todos"][2].id]


# ── issue 2807 (Arch): a recorded line whose copies no longer fall on one due day gets
# the list-changed reply, whatever 'clear' means, and nothing is written ──


@pytest.mark.parametrize("meaning", [None, VALUE_COMPLETE, VALUE_DELETE])
@pytest.mark.parametrize(
    "mom",
    [
        (_past(17), _LATER, _past(19), _LATER),  # overdue copies on two days
        (_LATER, _LATER, _past(19), _LATER),  # one overdue copy and three that are not
        (_past(19), _LATER, _past(19), _LATER),  # two overdue on one day, two not
    ],
)
@pytest.mark.asyncio
async def test_a_line_whose_copies_are_on_different_days_gets_the_list_changed_reply(
    monkeypatch, mom, meaning
):
    """The four "call mom" copies armed as ONE line, as a list could show them only
    before issue 2794 (or, since, when the person's zone changed after the list)."""
    from services.intent_service.line_day_check import LINE_DAY_CHANGED_FLAG
    from services.intent_service.reminder_copy import LIST_CHANGED_OPENING

    state = _store(monkeypatch, mom, meaning)
    service = _service()
    t = state["todos"]
    _arm_clear_pick(service, state, lines=[t[:4], t[4:]])
    out = await _turn(service, state, "the overdue one")
    assert out.message.startswith(LIST_CHANGED_OPENING)
    assert out.intent_data[LINE_DAY_CHANGED_FLAG] is True
    assert state["completed"] == [] and state["deleted"] == []
    # What is armed now is a clear pick over the list as it stands: no line of it
    # holds copies on two days.
    record = _armed(service, state)["pending_action"]
    assert record["kind"] == dtp.DELETE_PICK_KIND and record["verb"] == dtp.VERB_CLEAR
    by_id = {x.id: x for x in t}
    for line in record["pick_line_ids"]:
        assert len({by_id[i].due_date for i in line}) == 1


# ── what did not change ──


@pytest.mark.asyncio
async def test_a_number_on_the_clear_pick_still_goes_to_clears_own_branch(monkeypatch):
    """A grouped line picked by number is not narrowed."""
    state = _store(monkeypatch, (_past(19), _LATER, _past(19), _LATER))
    service = _service()
    _arm_clear_pick(service, state)
    out = await _turn(service, state, "1")
    assert out.message == f'You want to clear the to-do "call mom". {_RATIFIED}'
    assert _armed(service, state)["pending_action"]["clear_target_ids"] == [state["todos"][0].id]


def test_the_counted_question_keeps_the_ratified_sentence_whole():
    assert _RATIFIED == _SENTENCE  # the words, written out once (issue 2830)
    q = occl.counted_clear_verb_question("call mom", 3, "todo", "Dec 19")
    assert (
        q == f'You want to clear one of your 3 overdue "call mom" to-dos (due Dec 19). {_RATIFIED}'
    )
    assert occl.dated_clear_verb_question("call mom", "todo", "Dec 19") == (
        f'You want to clear the to-do "call mom" (due Dec 19). {_RATIFIED}'
    )


# ── issue 2740 (Arch): the delete confirm armed from a clear pick carries the resolved
# marker, so the yes deletes the bound row whatever the first message said ──

_NAMED = "clear the call mom todo"


def _marked(service, state):
    from services.intent_service.reminder_clear import CLEAR_FAMILY_RESOLVED_KEY

    intent = _armed(service, state)["pending_action"]["intent"]
    return bool((intent.context or {}).get(CLEAR_FAMILY_RESOLVED_KEY))


async def _named_turns(monkeypatch, mom, answers):
    state = _store(monkeypatch, mom, VALUE_DELETE)
    service = _service()
    _arm_clear_pick(service, state, _NAMED)
    for answer in answers:
        await _turn(service, state, answer)
    assert _marked(service, state)
    await _turn(service, state, "yes")
    order = [t.id for t in state["todos"]]
    assert state["completed"] == []
    return [order.index(i) for i in state["deleted"]]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "mom, answers, deleted",
    [
        # one overdue copy: the dated one-row confirm
        ((_LATER, _LATER, _past(19), _LATER), ["the overdue one"], [2]),
        # two overdue on one day: the counted confirm, the first overdue copy
        ((_past(19), _LATER, _past(19), _LATER), ["the overdue one"], [0]),
        # an ordinal answer to that counted confirm: the one-row confirm it arms
        ((_past(19), _LATER, _past(19), _LATER), ["the overdue one", "the second one"], [2]),
        # different days: 2729's pick over the overdue lines, then the line's number
        ((_past(17), _LATER, _past(19), _LATER), ["the overdue one", "3"], [2]),
        # a number on the clear pick itself: clear's own branch (line 3 is the
        # "call mom tomorrow" line)
        ((_past(19), _LATER, _past(19), _LATER), ["3"], [4]),
    ],
)
async def test_2740_named_first_message_yes_deletes_the_confirmed_row_and_no_other(
    monkeypatch, mom, answers, deleted
):
    assert await _named_turns(monkeypatch, mom, answers) == deleted


@pytest.mark.asyncio
async def test_2740_a_delete_pick_confirm_does_not_carry_the_clear_marker(monkeypatch):
    """The marker is clear's own: a confirm armed from a delete pick is not marked."""
    state = _store(monkeypatch, (_LATER, _LATER, _past(19), _LATER), VALUE_DELETE)
    service = _service()
    lines = _lines(state["todos"])
    record = dtp._pick_offer(
        _USER,
        "todo",
        [line[0].id for line in lines],
        [line[0].text for line in lines],
        [_due_iso(line[0], "todo") for line in lines],
        "delete the ninth one",
        "q",
        copies=[len(line) for line in lines],
        display=_display(lines),
        line_ids=[[x.id for x in line] for line in lines],
    )
    service.workflow_offer_service.set_pending_offer(state["sid"], record, user_id=_USER)
    out = await _turn(service, state, "the overdue one")
    assert out.message == 'Delete the to-do "call mom" (due Dec 19, 2020)? (yes/no)'
    assert not _marked(service, state)


def test_a_reminder_named_keeps_reminder_in_both_questions_2830():
    """CXO: a reminder named reads the same sentence with "on a reminder"."""
    tail = (
        "Before I touch these — when you say 'clear' on a reminder, do you want me to mark "
        "it done, or delete it? I'll remember for next time. "
        'Say "forget my clear preference" to undo that.'
    )
    assert occl.counted_clear_verb_question("call mom", 3, "reminder", "Dec 19") == (
        f'You want to clear one of your 3 overdue "call mom" reminders (due Dec 19). {tail}'
    )
    assert occl.dated_clear_verb_question("call mom", "reminder", "Dec 19") == (
        f'You want to clear the reminder "call mom" (due Dec 19). {tail}'
    )
