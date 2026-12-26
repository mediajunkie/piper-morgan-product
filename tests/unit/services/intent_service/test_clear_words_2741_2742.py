"""Issues 2741 and 2742: two of clear's own replies.

2741 (CXO, mail 01MAATVR9T644T330YPQ1PC6J4): the delete confirm of a clear that
means delete names the item by the noun every other confirm uses, so it and the
line after the yes agree.

2742 (CXO, same mail; Arch, mail 01MAATVMKP25HNGMGKNXRYZGJF): on clear's verb
question, "never mind" closes with the decline line, and a second unresolved answer
in a row releases the question. Neither stores a meaning.

Whole turns through ``process_intent``; the harness is the 2735 clear file's.
"""

import pytest

from services.intent_service.reminder_clear import (
    CLARIFY_CLEAR_VERB_WORKFLOW,
    VALUE_DELETE,
)
from tests.unit.services.intent_service import test_overdue_copy_clear_2735 as h

_ONE_OVERDUE = (h._LATER, h._LATER, h._past(19), h._LATER)
_REASK = "Just so I get it right — for these to-dos: mark them done, or delete them?"
_REASK_REMINDERS = "Just so I get it right — for these reminders: mark them done, or delete them?"


def _armed_type(service, state):
    armed = service.workflow_offer_service.peek_pending_offer(state["sid"], user_id=h._USER)
    return (armed or {}).get("workflow_type")


async def _to_verb_question(monkeypatch, first="clear the ninth one"):
    state = h._store(monkeypatch, _ONE_OVERDUE)
    service = h._service()
    h._arm_clear_pick(service, state, first)
    out = await h._turn(service, state, "the overdue one")
    assert out.message.startswith("You want to clear the ")
    assert _armed_type(service, state) == CLARIFY_CLEAR_VERB_WORKFLOW
    return service, state


def _nothing_written(state):
    return state["completed"] == [] and state["deleted"] == []


# ── 2742 ──


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["never mind", "no"])
async def test_2742_never_mind_closes_the_verb_question_with_the_decline_line(monkeypatch, answer):
    service, state = await _to_verb_question(monkeypatch)
    out = await h._turn(service, state, answer)
    assert out.message == "Okay — I haven't touched your to-dos. Nothing has been changed."
    assert _armed_type(service, state) is None
    assert _nothing_written(state)


@pytest.mark.asyncio
async def test_2742_the_decline_line_uses_the_noun_the_question_used(monkeypatch):
    service, state = await _to_verb_question(monkeypatch, "clear my ninth reminder")
    out = await h._turn(service, state, "never mind")
    assert out.message == "Okay — I haven't touched your reminders. Nothing has been changed."
    assert _armed_type(service, state) is None


@pytest.mark.asyncio
async def test_2742_one_unresolved_answer_re_asks_and_never_mind_still_closes(monkeypatch):
    service, state = await _to_verb_question(monkeypatch)
    again = await h._turn(service, state, "hmm")
    assert again.message == _REASK
    assert _armed_type(service, state) == CLARIFY_CLEAR_VERB_WORKFLOW
    out = await h._turn(service, state, "never mind")
    assert out.message == "Okay — I haven't touched your to-dos. Nothing has been changed."
    assert _armed_type(service, state) is None
    assert _nothing_written(state)


@pytest.mark.asyncio
async def test_2742_a_second_unresolved_answer_in_a_row_releases_the_question(monkeypatch):
    """Arch: the no-loop release. The second miss is not answered by the verb
    question again, and the verb question is no longer armed."""
    service, state = await _to_verb_question(monkeypatch)
    assert (await h._turn(service, state, "hmm")).message == _REASK
    out = await h._turn(service, state, "hmm")
    assert out.message != _REASK
    assert _armed_type(service, state) != CLARIFY_CLEAR_VERB_WORKFLOW
    assert _nothing_written(state)


@pytest.mark.asyncio
async def test_2742_the_re_ask_says_reminders_when_the_person_said_reminder(monkeypatch):
    service, state = await _to_verb_question(monkeypatch, "clear my ninth reminder")
    assert (await h._turn(service, state, "hmm")).message == _REASK_REMINDERS


# ── 2741 ──


async def _number_on_the_clear_pick(monkeypatch, first):
    state = h._store(monkeypatch, (h._past(19), h._LATER, h._past(19), h._LATER), VALUE_DELETE)
    service = h._service()
    h._arm_clear_pick(service, state, first)
    # Issue 2807: the shared fixture arms the lines a list shows (one per title and due
    # day), so the two dated "call mom" lines are 1 and 2 and "call mom tomorrow" is 3.
    confirm = await h._turn(service, state, "3")
    done = await h._turn(service, state, "yes")
    return confirm.message, done.message, state


@pytest.mark.asyncio
async def test_2741_the_confirm_says_to_do_for_a_to_do_and_agrees_with_the_result(monkeypatch):
    confirm, done, state = await _number_on_the_clear_pick(monkeypatch, "clear the ninth one")
    assert confirm == (
        "You've set 'clear' to mean delete — " 'delete the to-do "call mom tomorrow"? (yes/no)'
    )
    assert done == 'Deleted the to-do "call mom tomorrow".'
    assert state["deleted"] == [state["todos"][4].id]


@pytest.mark.asyncio
async def test_2741_the_confirm_says_reminder_when_the_person_said_reminder(monkeypatch):
    confirm, done, _ = await _number_on_the_clear_pick(monkeypatch, "clear my ninth reminder")
    assert confirm == (
        "You've set 'clear' to mean delete — " 'delete the reminder "call mom tomorrow"? (yes/no)'
    )
    assert done == 'Deleted the reminder "call mom tomorrow".'
