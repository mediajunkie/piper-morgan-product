"""Second floor pass (CXO, mail 01M8J0RPVW; Arch 01M8J1EQB0): the seam's degrade line
and the second offer that used to survive it.

Served on beta (issues 2463 and 2470): "If you'd like me to pull up the details on it,
check for any open PRs, just tell me directly — or look across other repos?". The seam
had rewritten the offer and joined the rest of the model's sentence back on, so a second
offer nothing arms came through, and the line read as garbled.

Issue 2476 (Arch, mails 01M8M0M6ZJ and 01M8M0P561, 2026-11-29; CXO 01M8M0KK9Q): tier 3
no longer writes a degrade line at all. It restated the model's predicate as something
Piper would do, and for an action nothing can do (creating a label) that was a false
offer written by code. An offer in no catalogued family is now removed, and the rest of
the reply stands. These tests keep their cases and pin the new outcome.

Layer: ``enforce_armed_offers`` on the model's sentence. Not a model call.
"""

import pytest

from services.intent_service import unarmed_offer
from services.intent_service.unarmed_offer import (
    OFFER_ONLY_STAND_IN,
    STAND_IN_ALONE_SECOND_SENTENCE,
    enforce_armed_offers,
)


def test_the_degrade_line_is_gone():
    assert not hasattr(unarmed_offer, "DEGRADE_FORM")
    assert unarmed_offer.rewrite_offer_sentence("create a label called urgent") == ""


@pytest.mark.parametrize(
    "model_sentence",
    (
        "Want me to pull up the details on it, check for any open PRs, or look across other repos?",
        "Want me to pull up the details on it, or check across any other repos you have connected?",
    ),
)
def test_an_uncatalogued_offer_is_removed_and_the_rest_stands(model_sentence):
    out, rewrites = enforce_armed_offers(f"One open issue. {model_sentence}")
    assert out == "One open issue."
    assert rewrites == 1


def test_a_question_the_model_asked_in_its_own_right_survives():
    """#1901 stands: the offer clause goes, the model's own question stays."""
    out, _ = enforce_armed_offers(
        "Want me to pull up the details on it, or is there something specific you're tracking?"
    )
    assert out == "Is there something specific you're tracking?"


def test_the_seam_only_removes():
    """Arch: it never adds an offer. With other content in the reply, every word of the
    result comes from the model's own reply."""
    source = "One open issue in piper-test. Want me to pull up the details on it, or look across other repos?"
    out, _ = enforce_armed_offers(source)
    assert out == "One open issue in piper-test."
    assert out in source


def test_an_offer_that_was_the_whole_reply_gets_the_fixed_sentence():
    out, rewrites = enforce_armed_offers("Want me to create an urgent label in piper-test?")
    # Issue 2495 (CXO 01M8TCARZG, Arch 01M8TCRES3): the stand-in alone is followed by the
    # second fixed sentence.
    assert out == f"{OFFER_ONLY_STAND_IN} {STAND_IN_ALONE_SECOND_SENTENCE}"
    assert rewrites == 1


# The label replies measured on 2026-11-29 (dev/2026/11/29/2476-measurement, part A):
# the model's offer for an action nothing can do, and the question it asked after.
PREDICATES = (
    'create an "urgent" label in the piper-test repository',
    "set up a milestone for the beta launch",
    "pull up the details on it",
    "file that as an issue in piper-test",
    "add a sprint board for the launch",
)


@pytest.mark.parametrize("predicate", PREDICATES)
@pytest.mark.parametrize(
    "frame",
    (
        "Want me to {p}?",
        "The repository has no labels yet. Want me to {p}?",
        "Want me to {p}? What color would you like for it?",
        "Here is what I see.\n\nWould you like me to {p}?\n\nOne open issue.",
    ),
)
def test_tier_three_output_holds_no_part_of_the_predicate(predicate, frame):
    """Arch's pin: whatever the predicate, nothing of it is written back."""
    out, rewrites = enforce_armed_offers(frame.format(p=predicate))
    assert rewrites >= 1
    assert predicate not in out
    for phrase in ("me to", "like me", "ask me", "I can", "I'll", "next message"):
        assert phrase not in out
    assert out.strip()


def test_a_reply_with_other_content_loses_exactly_the_offer_sentence():
    reply = (
        "The repository has no labels yet. "
        'Want me to create an "urgent" label in the piper-test repository? '
        "Labels are managed on the repository's Labels page."
    )
    out, _ = enforce_armed_offers(reply)
    assert out == (
        "The repository has no labels yet. " "Labels are managed on the repository's Labels page."
    )


def test_paragraphs_keep_their_breaks_when_an_offer_is_removed():
    out, _ = enforce_armed_offers(
        "One open issue.\n\nWant me to tidy the board?\n\nNothing is overdue."
    )
    assert (
        out == "One open issue.\n\n\n\nNothing is overdue."
        or out == "One open issue.\n\nNothing is overdue."
    )


def test_the_stand_in_is_cxos_words():
    assert OFFER_ONLY_STAND_IN == "I haven't changed anything."


def test_the_stand_in_names_nothing_and_invites_no_ask():
    for phrase in ("me to", "I can", "I'll", "ask me", "next message", "{", "}"):
        assert phrase not in OFFER_ONLY_STAND_IN
