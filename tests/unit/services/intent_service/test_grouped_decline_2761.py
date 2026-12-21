"""Issue 2761 (CXO's words, 2026-12-21): "no" to a grouped delete confirm names the
group and its count.

Served 2026-12-21 (beta ``12400780a8``): after ``Delete one of your 4 "call mom"
to-dos? (yes/no)``, "no" got ``Okay — I won't delete the to-do "call mom". Nothing has
been changed.`` The question was about one of four copies; the reply spoke of one.

Drives the REAL ``IntentService.process_intent`` through the harnesses of issue 2735
(the to-do store and the legacy ``delete_todo`` emission are replaced). The grouped
confirm is reached here by a number on a shown grouped line, by a pick that binds a
grouped line, and by a name that matches one grouped line. The to-do handler's own
grouped confirm (the batch record) is pinned in ``test_todo_list_ordinals_2219.py``.
The overdue form's decline names its own count (CXO, mail 01MAD8YVBAESWWDHP1G2PWSFNX):
the overdue copies the question asked about, not the whole group. The one-row decline
is pinned unchanged.
"""

import pytest

from services.intent_service.todo_handlers import (
    grouped_delete_confirm_question,
    grouped_delete_decline_line,
)
from tests.unit.services.intent_service import test_grouped_confirm_ordinal_2735 as h
from tests.unit.services.intent_service import test_overdue_copy_narrowing_2735 as overdue

_GROUP_NO = 'Okay — I won\'t delete any of your 3 "review prs" to-dos. Nothing has been changed.'


def _nothing_left_open(service, state):
    return state["deleted"] == [] and h._armed(service, state) is None


@pytest.mark.asyncio
async def test_no_to_a_numbered_grouped_line_names_the_group_and_its_count(monkeypatch):
    state = h._store(monkeypatch)
    service = h._service()
    confirm = await h._turn(service, state, "delete todo 2")
    assert confirm.message == h._GROUP
    out = await h._turn(service, state, "no")
    assert out.message == _GROUP_NO
    assert _nothing_left_open(service, state)


@pytest.mark.asyncio
async def test_no_after_a_pick_bound_the_grouped_line_says_the_same(monkeypatch):
    state = h._store(monkeypatch)
    service = h._service()
    state["todos"].append(h._todo("review prs for alpha"))
    await h._turn(service, state, "delete the review prs todos")
    confirm = await h._turn(service, state, "review prs")
    assert confirm.message == h._GROUP
    out = await h._turn(service, state, "no")
    assert out.message == _GROUP_NO
    assert _nothing_left_open(service, state)


@pytest.mark.asyncio
async def test_no_after_a_name_matched_one_grouped_line_says_the_same(monkeypatch):
    state = h._store(monkeypatch)
    service = h._service()
    confirm = await h._turn(service, state, "delete the review prs todos")
    assert confirm.message == h._GROUP
    out = await h._turn(service, state, "no")
    assert out.message == _GROUP_NO
    assert _nothing_left_open(service, state)


@pytest.mark.asyncio
async def test_the_one_row_decline_is_unchanged(monkeypatch):
    state = h._store(monkeypatch)
    service = h._service()
    confirm = await h._turn(service, state, "delete todo 1")
    assert confirm.message == 'Delete the to-do "urgent task"? (yes/no)'
    out = await h._turn(service, state, "no")
    assert (
        out.message == 'Okay — I won\'t delete the to-do "urgent task". Nothing has been changed.'
    )
    assert _nothing_left_open(service, state)


@pytest.mark.asyncio
async def test_the_overdue_form_declines_in_its_own_count(monkeypatch):
    """``Delete one of your 2 overdue …?`` answered ``no`` names the 2 the question
    named (the group has 4) and keeps ``overdue``; the due date is not repeated."""
    state = overdue._store(
        monkeypatch, mom=(overdue._past(19), overdue._LATER, overdue._past(19), overdue._LATER)
    )
    service = h._service()
    await overdue._pick(service, state)
    confirm = await h._turn(service, state, "the overdue one")
    assert confirm.message.startswith('Delete one of your 2 overdue "call mom" to-dos')
    out = await h._turn(service, state, "no")
    assert out.message == (
        'Okay — I won\'t delete any of your 2 overdue "call mom" to-dos. '
        "Nothing has been changed."
    )
    assert "due" not in out.message.replace("overdue", "")
    assert _nothing_left_open(service, state)


def test_the_decline_says_the_count_and_noun_the_question_said():
    for noun, plural in (("todo", "to-dos"), ("reminder", "reminders")):
        question = grouped_delete_confirm_question("call mom", 4, noun)
        decline = grouped_delete_decline_line("call mom", 4, noun)
        assert f'4 "call mom" {plural}' in question and f'4 "call mom" {plural}' in decline
    assert grouped_delete_decline_line("call mom", 4) == (
        'Okay — I won\'t delete any of your 4 "call mom" to-dos. Nothing has been changed.'
    )
