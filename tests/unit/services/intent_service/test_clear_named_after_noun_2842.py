"""Issue 2842: a clear that names a to-do after the noun was asked about the whole list.

Served on beta b08a72ade0 (Web's read, 2026-12-25): ``clear my to-do mend the glimmer``
answered ``That would cover 34 to-dos:`` and asked the clear question about every open
to-do. Nothing was written (Web answered never mind).

Cause: ``reminder_clear._is_bulk_shape`` read only the words between the clear verb and
the noun ("my" is in its closed set) and never what follows the noun, and the name
reader takes a quoted title or ``the <title> to-do``. A title after the noun was read
as "all of them". The third word order of the class issues 2745 and 2787 fixed.

The fix is issue 2787's refusal on the other side of the noun: the ask means the whole
set only when it also ends at the noun, give or take a closed set of closing phrases.
Anything else after the noun gets "which?" (issue 2768's words) with the pick armed.
Nothing is captured from the person's words.

Layer: the detector directly, and whole turns through the real
``IntentService.process_intent`` and the real clear flow, with the 2735 stand-ins (an
in-memory to-do store that records writes, a fixed classifier emission). No model call;
not a served chat.
"""

import pytest

from services.intent_service.clear_todos import NO_TARGETS_OPENING
from services.intent_service.reminder_clear import _ends_at_the_noun, detect_clear_family_ask
from tests.unit.services.intent_service import test_clear_plural_named_2787 as p
from tests.unit.services.intent_service import test_overdue_copy_clear_2735 as h

GLIMMER = ["call mom"] * 2 + [
    "review prs",
    "mend the glimmer",
    "mend the glimmer due Dec 28",
    "order the banner",
]


@pytest.mark.parametrize(
    "message",
    [
        "clear my to-do mend the glimmer",  # the served turn
        "clear my to-do, mend the glimmer",
        "clear my todo mend the glimmer",
        "clear my to-dos mend the glimmer",
        "clear my to-do list mend the glimmer",
        "clear my to-dos from yesterday",  # a filter is not "all of them" either
        "clear my to-dos for the launch",
        "clear my reminder call the dentist",
        "clear my to-dos please mend the glimmer",
        "clear my to-dos for",  # half a closing phrase is not one
    ],
)
def test_words_after_the_noun_outside_the_closed_set_are_not_a_bulk_ask(message):
    ask = detect_clear_family_ask(message)
    assert ask is not None
    assert ask.bulk_shape is False
    assert ask.named_target is None  # nothing is captured from the message


@pytest.mark.parametrize(
    "message",
    [
        "clear my to-dos",
        "clear my to-dos.",
        "Can you clear my to-dos?",
        "clear my to-dos please",  # CXO: a polite ask still means all of them
        "clear my to-dos, please.",
        "clear all my todos now",
        "clear my to-dos for me",
        "clear my to-dos all of them",
        "clear my todos for me please",
        "clear my to-do list",
        "clear my to-do list please",
        "clear my reminders",
    ],
)
def test_a_bulk_ask_that_ends_at_the_noun_is_still_bulk(message):
    ask = detect_clear_family_ask(message)
    assert ask is not None
    assert ask.bulk_shape is True


def test_the_name_form_the_reader_takes_is_unchanged():
    ask = detect_clear_family_ask("clear the mend the glimmer to-do")
    assert ask.named_target == "mend the glimmer"
    assert ask.bulk_shape is False


@pytest.mark.parametrize(
    "after, ends",
    [
        ("", True),
        (" please", True),
        (", please!", True),
        (" list", True),
        (" for me now please", True),
        (" all of them", True),
        (" all", False),
        (" of them", False),
        (" list list", False),
        (" please list", False),
        (" mend", False),
    ],
)
def test_the_closing_phrases_are_a_closed_set_that_refuses_by_default(after, ends):
    assert _ends_at_the_noun(after) is ends


@pytest.mark.asyncio
async def test_the_served_turn_is_asked_which_and_never_offered_the_whole_list(monkeypatch):
    state = p._store(monkeypatch, GLIMMER)
    service = h._service()
    out = await h._turn(service, state, "clear my to-do mend the glimmer")
    assert out.message.startswith(NO_TARGETS_OPENING)
    assert "That would cover" not in out.message
    assert "Before I touch these" not in out.message
    assert out.message.endswith(p.WHICH)
    assert h._armed(service, state)["pending_action"]["kind"] == "delete_todo_pick_question"
    assert (out.intent_data or {}).get("clear_not_bulk_shape") is True
    assert p._wrote_nothing(state)


@pytest.mark.asyncio
async def test_answering_the_pick_with_the_name_binds_that_to_do_and_no_other(monkeypatch):
    state = p._store(monkeypatch, GLIMMER)
    service = h._service()
    await h._turn(service, state, "clear my to-do mend the glimmer")
    out = await h._turn(service, state, "mend the glimmer")
    assert out.message.startswith('You want to clear the to-do "mend the glimmer". ')
    assert out.message.endswith(p.VERB_QUESTION_TAIL)
    bound = p._bound_ids(service, state)
    assert len(bound) == 1
    assert {t.text for t in state["todos"] if str(t.id) in {str(b) for b in bound}} == {
        "mend the glimmer"
    }
    assert p._wrote_nothing(state)


@pytest.mark.asyncio
async def test_a_polite_bulk_ask_still_gets_the_whole_list_question(monkeypatch):
    """The whole-list question stays for a real bulk ask (HOST's and CXO's condition)."""
    state = p._store(monkeypatch, GLIMMER)
    service = h._service()
    out = await h._turn(service, state, "clear my to-dos please")
    assert out.message.startswith("That would cover 6 to-dos:")
    assert out.message.endswith(p.VERB_QUESTION_TAIL)
    assert len(p._bound_ids(service, state)) == 6
    assert p._wrote_nothing(state)
