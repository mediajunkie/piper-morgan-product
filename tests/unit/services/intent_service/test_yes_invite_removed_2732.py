"""Issue 2732: after the seam, a reply with nothing armed holds no sentence that
invites a yes (CXO's ruling, mail 01MAA0CZ3C96SSQET9EJM8BM4P; Arch's mechanism and pin
list, mails 01MAA0MX5C4BSPTAH811ETMYKW and 01MAA1GZK36MKCFNZWWS50589V).

LAYER: ``unarmed_offer.enforce_armed_offers``, the seam's one entry point, on reply
text. No model, no route. Census: dev/2026/12/20/2732-yes-invite-census/.
"""

import pytest

from services.intent_service import unarmed_offer as uo
from services.intent_service.unarmed_offer import (
    CONFIRM_REWRITE_PLAIN,
    enforce_armed_offers,
    is_yes_invite,
)

EXAMPLE = "If you want that, say it as a command, like 'complete review prs'."
NOTE = (
    "(The list I'm seeing this turn shows it once, so I want to make sure we're on the "
    "same page before I mark anything done.)"
)
SERVED_REPLY_1 = (
    f'Just to confirm — you want to complete "review prs"? {NOTE}'
    "\n\nSay yes and I'll send that through."
)
# The unlink confirm's own second sentence, written by code in a handler reply
# (destructive_confirm.py). The seam never sees that reply; passed here on purpose.
UNLINK_QUESTION = (
    "Unlink pipermorgan/piper-test from Launch? The repository itself isn't touched, "
    "and you can link it again later."
)
UNLINK_INVITE = "Say yes to confirm, or say 'never mind' and I'll leave it linked."
# Served 2026-11-07, after the seam's own rewrite of an unarmed offer.
AFTER_REWRITE = [
    (
        "What I can do: actually pull the repo. If you'd like me to go look at the open "
        "issues right now, just tell me directly.",
        "Just say the word and I'll fetch what's actually there.",
    ),
    (
        "What I can do is actually go look at it. If you'd like me to pull the current "
        "state of piper-test-repo, just tell me directly.",
        "Just say the word and I'll run a fresh check.",
    ),
]
# Model-written, 2026-11-28 local runs: the phrase mid-sentence, outside the family.
NEAR_MISSES = [
    "If you just want a placeholder filed now, say the word and I'll go with a minimal "
    'title like "Login bug" and we can flesh it out after.',
    "If you want me to look at all connected repositories, just say the word.",
    "I can run a search across your repos if you'd like — just say the word and I'll "
    "pull up what's there.",
    "If you say yes later, I'll pick it up from there.",
    "Or just say yes and I'll walk you through it now.",
]


def test_served_reply_one_whole_has_no_yes_invite_left():
    out, count = enforce_armed_offers(SERVED_REPLY_1)
    assert out == f"{EXAMPLE} {NOTE}"
    assert count == 2  # the confirm rewritten, the invite removed
    assert "say yes" not in out.lower()


@pytest.mark.parametrize("before, invite", AFTER_REWRITE)
def test_a_say_the_word_statement_goes_with_no_replacement_words(before, invite):
    out, count = enforce_armed_offers(f"{before} {invite}")
    assert (out, count) == (before, 1)


def test_the_unlink_sentence_stays_when_armed_and_goes_when_nothing_is():
    reply = f"{UNLINK_QUESTION} {UNLINK_INVITE}"
    assert enforce_armed_offers(reply, armed_offer="workflow_offer") == (reply, 0)
    out, count = enforce_armed_offers(reply)
    assert (out, count) == (UNLINK_QUESTION, 1)


def test_the_seams_own_armed_form_keeps_its_say_yes():
    """An add-project offer the seam ARMS this turn: the house form's "Say yes, or tell
    me otherwise." is a true invite and stands."""
    stored = []
    offer = "Want me to add 'One Job' with the Design-in-Product/one-job repo to your projects now?"
    out, count = enforce_armed_offers(
        "I found the repo. " + offer,
        arm_offer=lambda record: stored.append(record) or True,
        session_id="s",
        user_id="u",
        user_text="add One Job with repo Design-in-Product/one-job",
    )
    assert len(stored) == 1 and count == 0
    armed_form = uo.ARMED_QUESTION_FORM.format(
        command="add project One Job with repo Design-in-Product/one-job"
    )
    assert out == "I found the repo. " + armed_form
    assert is_yes_invite("Say yes, or tell me otherwise.")  # in the family, kept by the arm


@pytest.mark.parametrize("sentence", NEAR_MISSES)
def test_a_near_miss_is_kept(sentence):
    assert not is_yes_invite(sentence)
    assert enforce_armed_offers(f"Here is where things stand. {sentence}") == (
        f"Here is where things stand. {sentence}",
        0,
    )


def test_a_reply_that_was_only_the_invite_becomes_cxos_plain_sentence_alone():
    assert enforce_armed_offers("Say yes and I'll do it.") == (CONFIRM_REWRITE_PLAIN, 1)
    assert enforce_armed_offers("**Just say the word!**") == (CONFIRM_REWRITE_PLAIN, 1)


def test_a_confirm_then_only_an_invite_leaves_the_rewrite_alone():
    """CXO's word check: nothing is added after the rewrite."""
    out, count = enforce_armed_offers(
        'To confirm — you want to delete "call mom"? Say yes and I\'ll do it.'
    )
    assert out == "If you want that, say it as a command, like 'delete call mom'."
    assert count == 2


def test_a_bare_unarmed_invite_with_no_question_is_removed_and_the_rest_stands():
    out, count = enforce_armed_offers("Two todos are overdue. Reply yes and I'll clear both.")
    assert (out, count) == ("Two todos are overdue.", 1)


def test_a_paragraph_break_before_the_invite_leaves_no_trailing_blank_lines():
    out, _ = enforce_armed_offers("Here it is.\n\nSay the word and I'll go on.")
    assert out == "Here it is."


def test_an_invite_between_two_sentences_leaves_one_separator():
    out, count = enforce_armed_offers("First thing. So, just say yes. Last thing.")
    assert (out, count) == ("First thing. Last thing.", 1)


@pytest.mark.parametrize(
    "sentence, expected",
    [
        ("Say yes and I'll send that through.", True),
        ("Just say yes.", True),
        ("And say the word!", True),
        ("So, reply yes and I'll go.", True),
        ("Say yes?", False),  # a question, not a statement
        ("Say yesterday's plan again.", False),  # "yes" is not the whole word
        ("Say the wording you want.", False),
        ("You can say yes at any time.", False),  # not sentence-initial
        ("Reply yes or no.", True),
        ("", False),
    ],
)
def test_the_family(sentence, expected):
    assert is_yes_invite(sentence) is expected


def test_no_new_pattern_and_the_family_is_three_openers():
    """The seam's binder count is unchanged: the family is plain string tests."""
    assert uo.YES_INVITE_OPENERS == ("say yes", "reply yes", "say the word")
    assert uo._YES_INVITE_LEADS == ("and", "so")
