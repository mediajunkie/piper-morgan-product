"""Second floor pass (CXO, mail 01M8J0RPVW; Arch 01M8J1EQB0): the seam's degrade line
and the second offer that used to survive it.

Served on beta (issues 2463 and 2470): "If you'd like me to pull up the details on it,
check for any open PRs, just tell me directly — or look across other repos?". The seam
had rewritten the offer and joined the rest of the model's sentence back on, so a second
offer nothing arms came through, and the line read as garbled.

Layer: ``enforce_armed_offers`` on the model's sentence. Not a model call.
"""

import pytest

from services.intent_service.unarmed_offer import DEGRADE_FORM, enforce_armed_offers


def test_the_degrade_line_is_cxos_words():
    assert DEGRADE_FORM == "If you'd like me to {predicate}, ask me in your next message."


@pytest.mark.parametrize(
    "model_sentence, shown",
    (
        (
            "Want me to pull up the details on it, check for any open PRs, or look across other repos?",
            "If you'd like me to pull up the details on it, check for any open PRs, "
            "ask me in your next message.",
        ),
        (
            "Want me to pull up the details on it, or check across any other repos you have connected?",
            "If you'd like me to pull up the details on it, ask me in your next message.",
        ),
    ),
)
def test_a_second_offer_after_or_is_dropped_with_the_question(model_sentence, shown):
    out, rewrites = enforce_armed_offers(f"One open issue. {model_sentence}")
    assert out == f"One open issue. {shown}"
    assert rewrites == 1
    assert "other repos" not in out and "?" not in out and "—" not in out


def test_a_question_the_model_asked_in_its_own_right_survives():
    """#1901 stands: only a tail that carries on the offer is dropped."""
    out, _ = enforce_armed_offers(
        "Want me to pull up the details on it, or is there something specific you're tracking?"
    )
    assert out == (
        "If you'd like me to pull up the details on it, ask me in your next message "
        "— or is there something specific you're tracking?"
    )


def test_the_seam_only_removes():
    """Arch: it never adds an offer. Every word of the result that is not the fixed
    frame comes from the model's own sentence."""
    source = "Want me to pull up the details on it, or look across other repos?"
    out, _ = enforce_armed_offers(source)
    frame = DEGRADE_FORM.format(predicate="pull up the details on it")
    assert out == frame
