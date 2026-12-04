"""Issue 2513: the turn that drops a pending one-item write confirm says so.

Served on beta 1804c804d2 (Web, 2026-12-04): a delete confirm, then ``show my todos``,
whose list ended ``Still want to delete "call the florist"?``; the ``yes`` that
answered it was told nothing was waiting. Arch's lever: on that turn only, a closing
question that names the dropped item is removed. CXO's words: the reply then ends with
one true line. Both rulings are in the module's docstring.
"""

from unittest.mock import AsyncMock

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingResult, IntentService
from services.intent_service.classifier import IntentClassifier
from services.intent_service.destructive_confirm import CONFIRM_PENDING_ACTION_WORKFLOW
from services.intent_service.dropped_confirm import (
    DroppedConfirmNote,
    dropped_confirm_note,
    finish_reply,
    not_deleted_line,
    not_marked_done_line,
    without_closing_question_naming,
)
from services.intent_service.floor_write_ask import complete_confirm_question
from services.intent_service.reminder_copy import delete_confirm_question
from services.shared_types import IntentCategory

TITLE = "call the florist"
SERVED_LIST = (
    "Here are your 5 open todos:\n\n1. send the invites\n2. book the venue\n"
    "3. order flyers\n4. call the printer\n5. call the florist\n\n"
)
SERVED_REPLY = SERVED_LIST + 'Still want to delete "call the florist"?'


# --- CXO's words ---------------------------------------------------------------------


def test_the_two_lines_are_cxos_words():
    assert not_deleted_line(TITLE) == 'I haven\'t deleted "call the florist".'
    assert not_marked_done_line(TITLE) == 'I haven\'t marked "call the florist" as done.'


# --- the note is read back from the stored ask ---------------------------------------


@pytest.mark.parametrize(
    "ask, line",
    [
        (delete_confirm_question(TITLE), 'I haven\'t deleted "call the florist".'),
        (delete_confirm_question(TITLE, "reminder"), 'I haven\'t deleted "call the florist".'),
        (complete_confirm_question(TITLE), 'I haven\'t marked "call the florist" as done.'),
    ],
)
def test_a_one_item_confirm_gives_its_line_and_title(ask, line):
    note = dropped_confirm_note(ask)
    assert note == line
    assert isinstance(note, DroppedConfirmNote) and note.title == TITLE


@pytest.mark.parametrize(
    "ask",
    [
        None,
        "",
        "Complete 2 todos: call the florist, book the venue? (yes/no)",
        "Close issue #108 in legacy-test/designated-default? (yes/no)",
        'Delete the todo ""? (yes/no)',
        "Which repository is issue #108 in?",
    ],
)
def test_anything_else_gives_no_note(ask):
    assert dropped_confirm_note(ask) is None


def test_a_title_with_quotes_and_a_question_mark_round_trips():
    title = 'ask "why now?" at standup'
    assert dropped_confirm_note(delete_confirm_question(title)).title == title


# --- the closing question (Arch's three pins) ----------------------------------------


def test_the_served_question_goes_and_the_list_stays():
    out = without_closing_question_naming(SERVED_REPLY, TITLE)
    assert out == SERVED_LIST.rstrip()
    assert "Still want to delete" not in out and "5. call the florist" in out


def test_a_closing_question_that_names_a_different_item_stays():
    reply = SERVED_LIST + 'Still want to delete "book the venue"?'
    # The dropped item is the florist todo; the question is about another one.
    assert without_closing_question_naming(reply, "water the plants") == reply


def test_a_question_that_is_not_the_closing_sentence_stays():
    reply = 'Did you mean "call the florist"? Here is the list:\n\n1. call the florist'
    assert without_closing_question_naming(reply, TITLE) == reply


def test_the_title_matches_whatever_its_case_and_trailing_emphasis():
    reply = SERVED_LIST + '**Still want me to delete "Call The Florist"?**'
    assert without_closing_question_naming(reply, TITLE) == SERVED_LIST.rstrip()


def test_a_reply_that_is_only_the_question_is_left_alone():
    reply = 'Still want to delete "call the florist"?'
    assert without_closing_question_naming(reply, TITLE) == reply


def test_finish_reply_whole():
    note = dropped_confirm_note(delete_confirm_question(TITLE))
    assert finish_reply(SERVED_REPLY, note) == (
        SERVED_LIST.rstrip() + '\n\nI haven\'t deleted "call the florist".'
    )
    # CXO's wider scope: the line is said even when no question was removed.
    assert finish_reply(
        SERVED_LIST.rstrip(), dropped_confirm_note(complete_confirm_question(TITLE))
    ) == (SERVED_LIST.rstrip() + '\n\nI haven\'t marked "call the florist" as done.')


def test_an_ordinary_suffix_removes_nothing():
    """On a turn that dropped nothing, nothing is removed (Arch's third pin): the
    restated-ask suffix is a plain string and the reply is only appended to."""
    assert finish_reply(SERVED_REPLY, "Still pending: Close issue #108? (yes/no)") == (
        SERVED_REPLY + "\n\nStill pending: Close issue #108? (yes/no)"
    )
    assert finish_reply(SERVED_REPLY, None) == SERVED_REPLY


# --- the rail ------------------------------------------------------------------------

_USER = "3f7b8a52-2513-4b00-9e00-000000002513"


class _ExplosiveLLM:
    async def complete(self, *a, **k):
        raise AssertionError("LLM boundary touched")

    def __getattr__(self, name):
        raise AssertionError(f"LLM boundary touched: {name}")


@pytest.fixture
def service():
    return IntentService(intent_classifier=IntentClassifier(llm_service=_ExplosiveLLM()))


def _arm(service, sid, question, kind="todo_batch_delete", action="delete_todo"):
    service.workflow_offer_service.set_pending_offer(
        sid,
        {
            "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
            "question": question,
            "pending_action": {
                "kind": kind,
                "action": action,
                "intent": Intent(
                    category=IntentCategory.EXECUTION,
                    action=action,
                    confidence=1.0,
                    original_message="delete the todo call the florist",
                    context={},
                ),
                "summary": "delete 1 item(s)",
            },
            "decline_message": "Okay — I won't delete it. Nothing has been changed.",
        },
        user_id=_USER,
    )


def test_the_line_is_kept_when_the_turn_ends_with_nothing_armed(service):
    note = dropped_confirm_note(delete_confirm_question(TITLE))
    assert service._live_turn_suffix(note, "sid-2513-a", _USER) is note


def test_the_line_is_withheld_when_the_turn_armed_a_new_ask(service):
    """The person asked for the same delete again: the fresh confirm is the reply's
    close. No line, and the new confirm's own question is not removed."""
    sid = "sid-2513-b"
    _arm(service, sid, delete_confirm_question(TITLE))
    note = dropped_confirm_note(delete_confirm_question(TITLE))
    assert service._live_turn_suffix(note, sid, _USER) is None
    # Any other suffix passes through untouched, armed or not.
    assert service._live_turn_suffix("Still pending: x", sid, _USER) == "Still pending: x"


def test_the_soft_offer_rail_applies_the_note(service):
    result = IntentProcessingResult(success=True, message=SERVED_REPLY, intent_data={})
    out = service._apply_soft_offer(
        result,
        "show my todos",
        "sid-2513-c",
        user_id=_USER,
        restate_suffix=dropped_confirm_note(delete_confirm_question(TITLE)),
    )
    assert out.message == SERVED_LIST.rstrip() + '\n\nI haven\'t deleted "call the florist".'


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "question, line",
    [
        (delete_confirm_question(TITLE), 'I haven\'t deleted "call the florist".'),
        (complete_confirm_question(TITLE), 'I haven\'t marked "call the florist" as done.'),
    ],
)
async def test_a_list_turn_after_a_one_item_confirm_ends_with_the_line(
    service, monkeypatch, question, line
):
    """One whole turn through ``process_intent``: the confirm is armed, the next
    message is not an answer, and the reply ends with CXO's line with nothing armed."""
    sid = f"sid-2513-turn-{len(line)}"
    _arm(service, sid, question)
    monkeypatch.setattr(
        service.intent_classifier,
        "classify",
        AsyncMock(
            return_value=Intent(
                category=IntentCategory.QUERY,
                action="list_reminders_query",
                confidence=1.0,
                original_message="show my todos",
                context={"original_message": "show my todos"},
            )
        ),
    )
    result = await service.process_intent(message="show my todos", session_id=sid, user_id=_USER)
    assert result.message.endswith("\n\n" + line), result.message
    assert "?" not in result.message.rsplit("\n\n", 1)[-1]
    assert service.workflow_offer_service._pending_offers.get(sid) is None
