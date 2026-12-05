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
    not_deleted_those_line,
    not_marked_done_line,
    not_marked_those_done_line,
    note_from_ask,
    without_closing_question,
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
    assert not_deleted_those_line(3) == "I haven't deleted those 3."
    assert not_marked_those_done_line(3) == "I haven't marked those 3 as done."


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
    note = note_from_ask(ask)
    assert note == line
    assert isinstance(note, DroppedConfirmNote) and note.titles == (TITLE,)
    # The same through the offer record, whatever arm site made it.
    assert dropped_confirm_note({"question": ask, "pending_action": {"kind": "x"}}) == line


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
    assert note_from_ask(ask) is None
    assert (
        dropped_confirm_note({"question": ask, "pending_action": {"kind": "consent_check"}}) is None
    )
    assert dropped_confirm_note(None) is None


def test_a_title_with_quotes_and_a_question_mark_round_trips():
    title = 'ask "why now?" at standup'
    assert note_from_ask(delete_confirm_question(title)).titles == (title,)


# --- the closing question (Arch's ruling 01M91FJH1C, after the second served read) ----

SERVED_LIST_2 = (
    "Here's what you've got pending:\n\n1. send the invites\n2. book the venue\n"
    "3. order flyers\n4. call the printer\n5. call the florist\n\n"
)
#: Beta 9d06e0f654, Web 01M91FD8WC: the question names no title.
SERVED_REPLY_2 = SERVED_LIST_2 + "Still want to delete that last one?"


def test_the_first_served_question_goes_and_the_list_stays():
    out = without_closing_question(SERVED_REPLY)
    assert out == SERVED_LIST.rstrip()
    assert "Still want to delete" not in out and "5. call the florist" in out


def test_the_second_served_question_names_no_title_and_goes_too():
    """The form that reached beta removed a closing question only when it contained the
    title, and the model then asked about "that last one"."""
    assert without_closing_question(SERVED_REPLY_2) == SERVED_LIST_2.rstrip()
    note = note_from_ask(delete_confirm_question(TITLE))
    assert finish_reply(SERVED_REPLY_2, note) == (
        SERVED_LIST_2.rstrip() + '\n\nI haven\'t deleted "call the florist".'
    )


def test_any_closing_question_on_that_turn_goes_whatever_it_asks():
    """Nothing reads what the question says. An unrelated closing offer on the one turn
    that dropped a confirm goes too; Arch accepted that cost."""
    for question in (
        'Still want to delete "book the venue"?',
        "Want to tackle the first one?",
        "**Anything else?**",
    ):
        assert without_closing_question(SERVED_LIST + question) == SERVED_LIST.rstrip()


SERVED_LIST_3 = (
    "Here are your open todos:\n\n1. send the invites\n2. book the venue\n3. order flyers\n"
    "4. call the printer\n5. zz handle the vendor call\n\n"
)
#: Beta f832e61f51, Web 01M91V2GCR: the question sits in a bracketed last paragraph.
SERVED_REPLY_3 = SERVED_LIST_3 + (
    "(I see 5 here — the earlier view showed 7, so it looks like a couple may have shifted "
    'since then. Want me to go ahead and delete "zz handle the vendor call" as we discussed?)'
)


def test_a_bracketed_last_paragraph_that_ends_in_a_question_goes_whole():
    """Arch and CXO (issue 2521): the aside around a re-offer goes with it. This one also
    held a claim the model made up ("the earlier view showed 7 ... shifted")."""
    assert without_closing_question(SERVED_REPLY_3) == SERVED_LIST_3.rstrip()
    note = note_from_ask(delete_confirm_question("zz handle the vendor call"))
    assert finish_reply(SERVED_REPLY_3, note) == (
        SERVED_LIST_3.rstrip() + '\n\nI haven\'t deleted "zz handle the vendor call".'
    )
    # In emphasis, and with trailing blank lines.
    assert without_closing_question(SERVED_LIST + "*(Still want it deleted?)*\n\n") == (
        SERVED_LIST.rstrip()
    )


def test_a_bracketed_last_paragraph_that_ends_in_a_statement_stays():
    reply = SERVED_LIST + "(That is everything open right now.)"
    assert without_closing_question(reply) == reply
    # A question earlier in a bracketed paragraph that ends in a statement stays too.
    reply = SERVED_LIST + "(Did the count change? It shows five now.)"
    assert without_closing_question(reply) == reply


def test_only_the_last_paragraph_is_ever_removed():
    reply = "(Want the short version?)\n\n" + SERVED_LIST.rstrip()
    assert without_closing_question(reply) == reply


def test_a_reply_with_no_closing_question_is_unchanged():
    reply = SERVED_LIST.rstrip()
    assert without_closing_question(reply) == reply
    assert without_closing_question("All done. Nothing else is open.") == (
        "All done. Nothing else is open."
    )


def test_a_question_that_is_not_the_closing_sentence_stays():
    reply = 'Did you mean "call the florist"? Here is the list:\n\n1. call the florist'
    assert without_closing_question(reply) == reply


def test_a_reply_that_is_only_the_question_is_replaced_by_the_line():
    """CXO (01M919A6WA): a question followed by "I haven't deleted ..." is two sentences
    that disagree on the page. The line stands alone."""
    reply = 'Still want to delete "call the florist"?'
    assert without_closing_question(reply) == ""
    assert finish_reply(reply, note_from_ask(delete_confirm_question(TITLE))) == (
        'I haven\'t deleted "call the florist".'
    )


def test_finish_reply_whole():
    note = note_from_ask(delete_confirm_question(TITLE))
    assert finish_reply(SERVED_REPLY, note) == (
        SERVED_LIST.rstrip() + '\n\nI haven\'t deleted "call the florist".'
    )
    # CXO's wider scope: the line is said even when no question was removed.
    assert finish_reply(SERVED_LIST.rstrip(), note_from_ask(complete_confirm_question(TITLE))) == (
        SERVED_LIST.rstrip() + '\n\nI haven\'t marked "call the florist" as done.'
    )


def test_exactly_one_blank_line_sits_between_the_reply_and_the_line():
    """Served on beta 92a075f889 (Web 01M91KNJ4P): "5. call the florist\\n\\n\\n\\nI haven't
    deleted ...". A reply that already ended in blank lines kept them."""
    note = note_from_ask(delete_confirm_question(TITLE))
    want = SERVED_LIST.rstrip() + '\n\nI haven\'t deleted "call the florist".'
    for reply in (
        SERVED_LIST,  # ends "\n\n", no question
        SERVED_LIST + "\n\n",
        SERVED_LIST.rstrip() + "  \n",
        SERVED_REPLY + "\n\n",  # a question, then blank lines
    ):
        assert finish_reply(reply, note) == want, repr(reply[-30:])


def test_an_ordinary_suffix_removes_nothing():
    """On a turn that dropped nothing, nothing is removed (Arch's third pin): the
    restated-ask suffix is a plain string and the reply is only appended to."""
    assert finish_reply(SERVED_REPLY, "Still pending: Close issue #108? (yes/no)") == (
        SERVED_REPLY + "\n\nStill pending: Close issue #108? (yes/no)"
    )
    assert finish_reply(SERVED_REPLY, None) == SERVED_REPLY


# --- a dropped batch confirm (CXO's plural) ------------------------------------------


def _batch_offer(kind, key, texts, question="Complete 3 todos: a, b, c? (yes/no)"):
    return {
        "question": question,
        "pending_action": {
            "kind": kind,
            "intent": Intent(
                category=IntentCategory.EXECUTION,
                action="x",
                confidence=1.0,
                original_message="m",
                context={key: list(texts)},
            ),
        },
    }


def test_a_dropped_batch_confirm_says_the_count_it_was_going_to_change():
    from services.intent_service.todo_handlers import (
        BATCH_COMPLETE_LEFT_KEY,
        BATCH_COMPLETE_TEXTS_KEY,
        BATCH_DELETE_TEXTS_KEY,
    )

    three = ["send the invites", "book the venue", TITLE]
    note = dropped_confirm_note(_batch_offer("todo_batch_delete", BATCH_DELETE_TEXTS_KEY, three))
    assert note == "I haven't deleted those 3." and note.titles == tuple(three)
    note = dropped_confirm_note(
        _batch_offer("todo_batch_complete", BATCH_COMPLETE_TEXTS_KEY, three)
    )
    assert note == "I haven't marked those 3 as done."
    # A carve-out ("everything except the plan") counts what it was going to change:
    # the left-out items ride a different key and are not counted.
    offer = _batch_offer("todo_batch_complete", BATCH_COMPLETE_TEXTS_KEY, three[:2])
    offer["pending_action"]["intent"].context[BATCH_COMPLETE_LEFT_KEY] = ["the plan"]
    assert dropped_confirm_note(offer) == "I haven't marked those 2 as done."


def test_a_batch_kind_holding_one_item_says_its_title():
    from services.intent_service.todo_handlers import BATCH_DELETE_TEXTS_KEY

    offer = _batch_offer(
        "todo_batch_delete", BATCH_DELETE_TEXTS_KEY, [TITLE], delete_confirm_question(TITLE)
    )
    assert dropped_confirm_note(offer) == 'I haven\'t deleted "call the florist".'


def test_a_batch_note_removes_the_closing_question_too():
    from services.intent_service.todo_handlers import BATCH_DELETE_TEXTS_KEY

    note = dropped_confirm_note(
        _batch_offer("todo_batch_delete", BATCH_DELETE_TEXTS_KEY, ["book the venue", TITLE])
    )
    reply = SERVED_LIST + 'Still want to delete "book the venue" and the other one?'
    assert finish_reply(reply, note) == SERVED_LIST.rstrip() + "\n\nI haven't deleted those 2."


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
    note = note_from_ask(delete_confirm_question(TITLE))
    assert service._live_turn_suffix(note, "sid-2513-a", _USER) is note


def test_the_line_is_withheld_when_the_turn_armed_a_new_ask(service):
    """The person asked for the same delete again: the fresh confirm is the reply's
    close. No line, and the new confirm's own question is not removed."""
    sid = "sid-2513-b"
    _arm(service, sid, delete_confirm_question(TITLE))
    note = note_from_ask(delete_confirm_question(TITLE))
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
        restate_suffix=note_from_ask(delete_confirm_question(TITLE)),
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
