"""Issue 2495: two shrink-only rules for the unarmed-offer seam.

1. **The orphan follow-on** (CXO's closed opener list, mail 01M8SYK0VE; accepted by Arch,
   mail 01M8SYM4VH). Served on beta 12c1e91542 (Web's sample 3, 2026-12-01): the seam
   took a bare offer question out and the next sentence, "If so, what's the target date
   …", stayed, answering a question nobody had asked. When the seam has just removed a
   question, the very next sentence is removed too if it opens with one of a closed
   list of openers.
2. **The stand-in alone** (CXO's words, mail 01M8TCARZG; Arch's ruling, 01M8TCRES3).
   When the seam's whole output is "I haven't changed anything.", one fixed sentence
   follows it: "Tell me again what you'd like done."

Layer: ``enforce_armed_offers`` on reply text. Not a model call, not a served turn.
"""

import pytest

from services.intent_service.unarmed_offer import (
    OFFER_ONLY_STAND_IN,
    ORPHAN_FOLLOW_ON_OPENERS,
    STAND_IN_ALONE_SECOND_SENTENCE,
    enforce_armed_offers,
)

ALONE = "I haven't changed anything. Tell me again what you'd like done."
SERVED = (
    "That'd at least get it into the repo and on the board. Want me to go ahead? If so, "
    "what's the target date or scope for the beta launch, and I'll draft something worth "
    "filing."
)


def test_the_constants_exact_bytes():
    assert STAND_IN_ALONE_SECOND_SENTENCE == "Tell me again what you'd like done."
    assert f"{OFFER_ONLY_STAND_IN} {STAND_IN_ALONE_SECOND_SENTENCE}" == ALONE
    assert ORPHAN_FOLLOW_ON_OPENERS == (
        "If so,",
        "If yes,",
        "If not,",
        "In that case,",
        "If you do,",
        "If that works,",
    )


# ── the orphan follow-on ────────────────────────────────────────────────────────


def test_the_served_text_has_no_orphan():
    out, n = enforce_armed_offers(SERVED)
    assert out == (
        "That'd at least get it into the repo and on the board. I haven't changed anything."
    )
    assert n == 1 and "If so" not in out


@pytest.mark.parametrize("opener", ORPHAN_FOLLOW_ON_OPENERS)
def test_each_opener_is_removed_directly_after_a_removed_question(opener):
    text = f"Here is the plan. Want me to draft the release notes? {opener} tell me the version."
    out, n = enforce_armed_offers(text)
    assert out == "Here is the plan." and n == 1


def test_a_follow_on_after_a_question_that_was_not_removed_is_unchanged():
    text = "Is the launch on Friday? If so, I'd move the review to Thursday."
    assert enforce_armed_offers(text) == (text, 0)


def test_only_the_very_next_sentence_is_looked_at():
    text = "Want me to draft the notes? Otherwise, tell me the version. If so, great."
    out, _ = enforce_armed_offers(text)
    assert out == "Otherwise, tell me the version. If so, great."


def test_the_next_sentence_across_a_line_break_counts_and_later_text_stays():
    text = "Plan below. Want me to draft the notes?\n\nIf so, tell me the version. Then we ship."
    out, _ = enforce_armed_offers(text)
    assert out == "Plan below.\n\nThen we ship."


@pytest.mark.parametrize(
    "follow_on",
    [
        "if so, tell me the version.",  # not at a sentence start as written
        "If so tell me the version.",  # no comma: not on the list
        "Should that work, tell me the version.",
        "So, tell me the version.",
    ],
)
def test_anything_off_the_closed_list_stays(follow_on):
    text = f"Here is the plan. Want me to draft the release notes? {follow_on}"
    out, _ = enforce_armed_offers(text)
    assert out == f"Here is the plan. {follow_on}"


def test_a_rewritten_offer_keeps_its_follow_on():
    """Tiers 1 and 2 rewrite the question into "To do that, say: …"; nothing was
    removed, so the rule does not apply."""
    text = "Want me to add a project called One Job with repo acme/one-job? If so, say the word."
    out, n = enforce_armed_offers(text)
    assert n == 1 and out.startswith("To do that, say:") and out.endswith("If so, say the word.")


def test_an_armed_turn_is_untouched():
    out, n = enforce_armed_offers(SERVED, armed_offer="workflow_offer")
    assert (out, n) == (SERVED, 0)


# ── the stand-in alone ──────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "reply",
    [
        "Want me to draft the release notes?",
        "Want me to go ahead?",
        "Want me to draft the release notes? Should I also tag it?",
        "Want me to draft the release notes?\n\nIf so, tell me the version.",
    ],
)
def test_a_reply_that_was_only_offer_gets_both_sentences(reply):
    out, n = enforce_armed_offers(reply)
    assert out == ALONE and n >= 1


def test_a_reply_with_other_text_left_is_unchanged_by_the_second_sentence():
    out, _ = enforce_armed_offers("Completing todo #1. Want me to go ahead?")
    assert out == "Completing todo #1. I haven't changed anything."
    assert STAND_IN_ALONE_SECOND_SENTENCE not in out
    out, _ = enforce_armed_offers("Here is the plan. Want me to draft the release notes?")
    assert out == "Here is the plan."


def test_a_reply_with_no_offer_is_untouched_even_if_it_is_the_stand_in():
    assert enforce_armed_offers(OFFER_ONLY_STAND_IN) == (OFFER_ONLY_STAND_IN, 0)


def test_the_second_sentence_names_no_action_and_offers_nothing():
    low = STAND_IN_ALONE_SECOND_SENTENCE.lower()
    for word in ("i can", "i'll", "want me", "should i", "create", "issue", "github", "?"):
        assert word not in low, word
