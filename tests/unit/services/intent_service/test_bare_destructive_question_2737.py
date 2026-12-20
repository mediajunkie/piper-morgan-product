"""Issue 2737: with nothing armed, a question that is a bare destructive command
("Delete the first "call mom" …?") is rewritten by the seam, as the confirm opener is
(CXO's ruling, mail 01MAA9VSVH18EMYEQTQNN0FZSP; Arch's family and pin list, mail
01MAAABJQNM13D4DKSHC3T3HN7).

LAYER: ``unarmed_offer.enforce_armed_offers``, the seam's one entry point, on reply
text; the last test runs a whole floor turn. No model. Census:
dev/2026/12/20/2737-bare-destructive-question-census/.
"""

import pytest

from services.intent_service.unarmed_offer import (
    BARE_DESTRUCTIVE_VERBS,
    CONFIRM_REWRITE_PLAIN,
    bare_destructive_predicate,
    detect_offer_questions,
    enforce_armed_offers,
)
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _SID,
    _USER,
    _service,
    _wrote,
    boundary,
)

# Both served 2026-12-20 on beta b0b795f2c0, each after "the first one" answered a
# grouped delete confirm. A yes to the second got "Nothing is waiting on an answer".
SERVED_1 = 'Delete the first "call mom" (overdue, due 2026-12-19)?'
SERVED_2 = 'To confirm — delete the first "web temp dup" todo?'
# Code's own confirms, from handler replies in the census. The seam never sees those
# replies; they are passed here on purpose, armed and not.
CODE_ONE_ROW = 'Delete the to-do "call the plumber"? (yes/no)'
CODE_GROUP = 'Delete one of your 3 "review prs" to-dos? (yes/no)'
CODE_COMPLETE = '"review prs" is on your list 2 times. Complete one, or both?'


def test_served_sentence_one_is_rewritten_and_asks_nothing():
    out, count = enforce_armed_offers(SERVED_1)
    assert out == "If you want that, say it as a command, like 'delete call mom'."
    assert count == 1
    assert "?" not in out and "2026-12-19" not in out


def test_served_sentence_two_is_rewritten_and_asks_nothing():
    """Arch: "To confirm — delete …?" has no "you want to", so the confirm opener does
    not match it; this family does, and the rewrite is the same."""
    out, count = enforce_armed_offers(SERVED_2)
    assert out == "If you want that, say it as a command, like 'delete web temp dup'."
    assert count == 1


def test_the_two_confirm_forms_rewrite_the_same_way():
    opener, _ = enforce_armed_offers('To confirm — you want to delete "web temp dup"?')
    bare, _ = enforce_armed_offers('To confirm — delete "web temp dup"?')
    assert opener == bare == "If you want that, say it as a command, like 'delete web temp dup'."


def test_a_bare_destructive_question_is_never_armed():
    """A confirm is rewritten even when an arming callback is offered (Arch's
    condition on 2729, carried over): the callback is never called."""
    calls = []

    def arm(record):
        calls.append(record)
        return True

    for sentence in (SERVED_1, SERVED_2):
        out, count = enforce_armed_offers(sentence, arm_offer=arm, user_text="the first one")
        assert count == 1 and "?" not in out
    assert calls == []
    assert [o.confirm for o in detect_offer_questions(SERVED_1)] == [True]


@pytest.mark.parametrize("armed", ["workflow_offer", "last_offer", "interview_offer"])
@pytest.mark.parametrize("text", [CODE_ONE_ROW, CODE_GROUP, CODE_COMPLETE, SERVED_1, SERVED_2])
def test_an_armed_turn_passes_byte_for_byte(text, armed):
    assert enforce_armed_offers(text, armed_offer=armed) == (text, 0)


@pytest.mark.parametrize(
    "sentence",
    [
        "Clear so far?",
        "Complete?",
        "Clear?",
        "Mark my words?",
        "Delete everything?",
        "Remove it?",
        "Cancel anytime?",
        "Clear enough to go on?",
        # Left out of the family on purpose (Arch): no sighting, ordinary-question risk.
        "Close the issue?",
        "Drop the second point?",
        "Wipe the list?",
        # Not a question.
        'Delete the first "call mom".',
        # A question that asks something in its own right.
        "Which one should I delete?",
        "What should I delete the first one for?",
    ],
)
def test_the_determiner_guard_and_the_verb_list_keep_ordinary_questions(sentence):
    assert bare_destructive_predicate(sentence) is None
    assert enforce_armed_offers(sentence) == (sentence, 0)


@pytest.mark.parametrize(
    "sentence, predicate",
    [
        ("Delete the first one?", "Delete the first one"),
        ('Remove "call mom"?', 'Remove "call mom"'),
        ("Clear all of them?", "Clear all of them"),
        ("Complete your review prs to-do?", "Complete your review prs to-do"),
        ("Archive that project?", "Archive that project"),
        ("Cancel this reminder?", "Cancel this reminder"),
        ("Erase those two?", "Erase those two"),
        ("Mark both as done?", "Mark both as done"),
        ("Delete 3 of them?", "Delete 3 of them"),
        ("Delete one of your 4 to-dos?", "Delete one of your 4 to-dos"),
        ("Just to confirm, delete the first one?", "delete the first one"),
        ("To confirm: delete the first one?", "delete the first one"),
        ("So delete the first one?", "delete the first one"),
        ("And delete the first one?", "delete the first one"),
        ("Ok — delete the first one?", "delete the first one"),
        ("Ok, so delete the first one?", "delete the first one"),
    ],
)
def test_the_family_verb_then_a_determiner_a_quote_or_a_number(sentence, predicate):
    assert bare_destructive_predicate(sentence) == predicate
    out, count = enforce_armed_offers(sentence)
    assert count == 1 and "?" not in out


def test_the_verbs_are_exactly_the_ruled_eight():
    assert BARE_DESTRUCTIVE_VERBS == {
        "delete",
        "remove",
        "clear",
        "complete",
        "archive",
        "cancel",
        "erase",
        "mark",
    }


@pytest.mark.parametrize(
    "sentence",
    ["Sodelete the first one?", "Okay delete the first one?", "Andrew, delete the first one?"],
)
def test_a_lead_is_a_whole_word(sentence):
    assert bare_destructive_predicate(sentence) is None


def test_several_items_or_no_single_title_get_the_plain_form():
    for sentence in (
        'Delete both "a" and "b"?',
        "Delete the first one?",
        'Remove the to-do "call mom"?',  # "remove" is not one of the example verbs
    ):
        assert enforce_armed_offers(sentence) == (CONFIRM_REWRITE_PLAIN, 1)


def test_a_copied_yes_no_marker_goes_with_the_question():
    """The model can copy code's "(yes/no)". With nothing armed it invites the same
    dead yes, so it is removed with the question; other text after it stays."""
    out, count = enforce_armed_offers('Delete the to-do "x"? (yes/no)\n\nIt is due today.')
    assert out == "If you want that, say it as a command, like 'delete x'.\n\nIt is due today."
    assert count == 1
    out, _ = enforce_armed_offers('Sure. Delete one of your 2 "a" to-dos?  (Yes/No)')
    assert out == "Sure. If you want that, say it as a command, like 'delete a'."


def test_the_words_around_the_question_stay():
    out, count = enforce_armed_offers(f"Got it — two copies. {SERVED_2} I'll wait.")
    assert out == (
        "Got it — two copies. If you want that, say it as a command, like "
        "'delete web temp dup'. I'll wait."
    )
    assert count == 1


def test_the_offer_and_confirm_forms_still_match_their_own_branch():
    """Every sentence the earlier branches matched still matches them."""
    [offer] = detect_offer_questions("Want me to delete the first one?")
    assert offer.confirm is False
    [confirm] = detect_offer_questions('So you want to delete the first "call mom"?')
    assert confirm.confirm is True and confirm.predicate == 'delete the first "call mom"'


@pytest.mark.asyncio
async def test_a_floor_turn_that_arms_its_own_write_ask_reaches_the_person_unchanged(boundary):  # noqa: F811
    """Arch's pin: the floor's own confirm opens with a family verb and a quoted title
    ("Mark "x" as done? (yes/no)"). It is code's, it is armed, and it is not rewritten:
    the whole turn through ``process_intent``, and the yes then completes that row."""
    service = _service()
    sid = _SID + "-2737"
    ask = await service.process_intent(
        message="mark high task as done", session_id=sid, user_id=_USER
    )
    assert bare_destructive_predicate('Mark "high task" as done?') is not None  # in the family
    assert ask.message == 'Mark "high task" as done? (yes/no)'
    assert _wrote(boundary) == []
    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert len(boundary["completed"]) == 1
