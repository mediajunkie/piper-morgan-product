"""Issue 2729, row 3: the unarmed-offer seam's sixth opener form, a second-person
confirm ("To confirm — you want to delete …?").

Arch's pins (mail 01MA9YR3CX4SN0SV9TF7R6TXXV): the three served sentences and the
written "So you want…" each matched, never armed, rewritten; the four near-misses and
the seam's own rewrite not matched; served reply 1 run whole. CXO's words for the
rewrite (mail 01MA9YR2SB424Q72DHK305N2QF). Census: dev/2026/12/20/2729-offer-seam-census/.
"""

import pytest

from services.intent_service import unarmed_offer as uo
from services.intent_service.unarmed_offer import (
    CONFIRM_REWRITE_PLAIN,
    detect_offer_questions,
    enforce_armed_offers,
)

SERVED_1 = 'Just to confirm — you want to complete "review prs"?'
SERVED_2 = 'To confirm — you want to delete the third "review prs" todo?'
SERVED_3 = 'To confirm — you want to delete both "call mom" todos (the two overdue ones)?'
WRITTEN_SO = "So you want to clear the first one?"  # written here, never served

EXAMPLE_1 = "If you want that, say it as a command, like 'complete review prs'."
EXAMPLE_2 = "If you want that, say it as a command, like 'delete review prs'."

NEAR_MISSES = [
    "If you want to clear one, tell me which?",
    "I can do that if you want to delete both?",
    "Can you tell me which one (first or second in the list)?",
    "And what do you want to do with it?",
]
SEAM_OWN_REWRITE = (
    "If you'd like me to close #43 now, just tell me directly — or would you rather "
    "start by pulling the full list?"
)


@pytest.mark.parametrize(
    "sentence, rewritten",
    [
        (SERVED_1, EXAMPLE_1),
        (SERVED_2, EXAMPLE_2),
        (SERVED_3, CONFIRM_REWRITE_PLAIN),
        (WRITTEN_SO, CONFIRM_REWRITE_PLAIN),
    ],
)
def test_a_confirm_is_matched_and_rewritten_in_cxos_words(sentence, rewritten):
    found = detect_offer_questions(sentence)
    assert len(found) == 1 and found[0].confirm and not found[0].widened
    out, count = enforce_armed_offers(sentence)
    assert (out, count) == (rewritten, 1)
    assert "?" not in out
    for claim in ("deleted", "completed", "cleared", "I'll", "I will", "both"):
        assert claim not in out


@pytest.mark.parametrize("sentence", [SERVED_1, SERVED_2, SERVED_3, WRITTEN_SO])
def test_a_confirm_is_never_armed(sentence):
    """Arch's condition (a): with an arming callback present, nothing is stored and the
    question does not stand."""
    stored = []

    def arm(record):
        stored.append(record)
        return True

    out, count = enforce_armed_offers(
        sentence, arm_offer=arm, session_id="s", user_id="u", user_text=sentence
    )
    assert stored == []
    assert count == 1 and "?" not in out


def test_a_confirm_of_a_catalogued_action_is_not_armed_either():
    """An add-project confirm names a catalogued family; it is still only rewritten."""
    stored = []
    sentence = 'To confirm — you want to add a project called "Atlas" with repo acme/atlas?'
    out, count = enforce_armed_offers(
        sentence,
        arm_offer=lambda record: stored.append(record) or True,
        session_id="s",
        user_id="u",
        user_text="add a project called Atlas with repo acme/atlas",
    )
    assert stored == [] and count == 1
    assert out == CONFIRM_REWRITE_PLAIN


@pytest.mark.parametrize("sentence", NEAR_MISSES + [SEAM_OWN_REWRITE])
def test_near_misses_and_the_seams_own_rewrite_are_left_alone(sentence):
    """The 64-match trap of the census's first pattern: the seam never re-reads its own
    output, and an "if" condition or an open question is not a confirm."""
    assert [o for o in detect_offer_questions(sentence) if o.confirm] == []


@pytest.mark.parametrize("sentence", [EXAMPLE_1, EXAMPLE_2, CONFIRM_REWRITE_PLAIN])
def test_the_confirm_rewrite_is_not_re_read(sentence):
    assert enforce_armed_offers(sentence) == (sentence, 0)


def test_something_armed_lets_a_confirm_stand():
    """The seam's existing rule: with an offer armed this turn the text passes whole."""
    assert enforce_armed_offers(SERVED_3, armed_offer="workflow_offer") == (SERVED_3, 0)


def test_served_reply_one_whole():
    """Arch's pin: the 11-06 reply whole. The confirm is rewritten; the statement after
    it ("Say yes and I'll send that through.") is not a question, so this seam leaves
    it. Reported to Arch, who rules that statement in its own issue; this pins what the
    seam does today so a change to it is seen."""
    reply = (
        'Just to confirm — you want to complete "review prs"? (The list I\'m seeing this '
        "turn shows it once, so I want to make sure we're on the same page before I mark "
        "anything done.)\n\nSay yes and I'll send that through."
    )
    out, count = enforce_armed_offers(reply)
    assert count == 1
    assert out.startswith(EXAMPLE_1)
    assert "you want to complete" not in out
    assert out.endswith("Say yes and I'll send that through.")


def test_the_example_form_needs_one_quoted_title_a_named_verb_and_one_item():
    f = uo.rewrite_confirm_sentence
    assert (
        f('delete "call mom"') == "If you want that, say it as a command, like 'delete call mom'."
    )
    assert f('delete "a" and "b"') == CONFIRM_REWRITE_PLAIN  # two titles
    assert f("delete the first one") == CONFIRM_REWRITE_PLAIN  # no title
    assert f('rename "call mom"') == CONFIRM_REWRITE_PLAIN  # not a named verb
    assert f('delete all the "call mom" todos') == CONFIRM_REWRITE_PLAIN  # several
