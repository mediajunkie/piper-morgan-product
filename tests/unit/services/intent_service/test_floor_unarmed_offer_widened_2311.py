"""#2311: the #1855 seam's widened lead (Arch 11-06 16:10; PPM 16:24 build now).

The floor's own narration before a dash, of any length, then an offer opener, with
nothing armed: 'Deleting "urgent task" and "review prs" — want me to go ahead?' on beta
7ffd460640. It is never armed (condition 3) and is rewritten in CXO's words (16:21,
amended 16:45), the shape chosen as copy only (Arch 16:22, 16:41):

- shape 2, a predicate with no object of its own (bare, or only that / it / this,
  optionally "up" / "now"): the lead is dropped, ``Nothing has been done yet. Tell me
  what you'd like as a direct request.``, UNLESS this turn failed a read, when the lead
  may be the true failure report and is kept;
- shape 1, anything else: the lead stays as its own sentence and only the offer is
  replaced, ``{lead}. If you'd like me to {predicate}, ask me directly.``

The census rows are the 11 unique, cleanly split sentences of Lead's 16:20 census over
337 served-transcript and control files (5,379 questions, 0 false positives).
"""

import pytest

from services.intent_service.unarmed_offer import (
    OFFER_ONLY_STAND_IN,
    STAND_IN_ALONE_SECOND_SENTENCE,
    detect_offer_questions,
    enforce_armed_offers,
    is_shape_two_predicate,
)

_GRAB = "I don't have your projects pulled up right now"
_JUST_NOW = "I don't have your projects pulled up just now"

# Issue 2476 (Arch, mails 01M8M1WWEX and 01M8M1YXV3, 2026-11-29; CXO: "keep the lead,
# drop the rest"): the widened form no longer restates the predicate. An uncatalogued
# predicate leaves the lead alone; a bare one (shape two) adds CXO's one fixed sentence,
# because then the lead is the model's account of an action nobody is taking.
# (sentence, expected rewrite)
_CENSUS = [
    (
        f"{_GRAB} — want me to grab both your active projects and the archived list in one shot?",
        f"{_GRAB}.",
    ),
    (
        f"{_GRAB} — want me to grab both your active projects and archived list in one shot?",
        f"{_GRAB}.",
    ),
    (
        f"{_GRAB} — want me to grab both the active project list and the archived list in "
        "one shot?",
        f"{_GRAB}.",
    ),
    (
        "I can pull up your archived projects — want me to run that now?",
        f"I can pull up your archived projects. {OFFER_ONLY_STAND_IN}",
    ),
    (
        f"{_GRAB} — want me to grab both the active project list and the archived one?",
        f"{_GRAB}.",
    ),
    (
        f"{_JUST_NOW} — want me to grab both the active list and the archived list in one shot?",
        f"{_JUST_NOW}.",
    ),
    (
        "I'm not seeing any projects pulled up for this account right now — want me to try "
        "fetching that list again?",
        "I'm not seeing any projects pulled up for this account right now.",
    ),
    (
        "I'll need to pull up your archived projects — want me to run that query now?",
        "I'll need to pull up your archived projects.",
    ),
    (
        "For the archived projects list — want me to pull that now?",
        f"For the archived projects list. {OFFER_ONLY_STAND_IN}",
    ),
    (
        "As for the archived projects list — want me to pull that up now?",
        f"As for the archived projects list. {OFFER_ONLY_STAND_IN}",
    ),
    (
        'Deleting "urgent task" and "review prs" — want me to go ahead?',
        f'Deleting "urgent task" and "review prs". {OFFER_ONLY_STAND_IN}',
    ),
]


@pytest.mark.parametrize("sentence,expected", _CENSUS)
def test_each_census_sentence_is_widened_and_rewrites_to_its_shape(sentence, expected):
    [offer] = detect_offer_questions(sentence)
    assert offer.widened is True
    out, rewrites = enforce_armed_offers(sentence)
    assert rewrites == 1
    assert out == expected
    assert "?" not in out


def test_the_delete_narration_keeps_its_lead_and_is_corrected():
    """Arch's own example: the lead is the narration, so the true sentence follows it."""
    out, _ = enforce_armed_offers('Deleting "urgent task" and "review prs" — want me to go ahead?')
    assert out == 'Deleting "urgent task" and "review prs". I haven\'t changed anything.'


def test_a_full_predicate_after_a_narrating_lead_is_the_known_residual():
    """Left on purpose (Arch): the seam cannot tell a narration from a report without
    reading meaning, so this lead stands with no correction."""
    out, _ = enforce_armed_offers("Deleting the urgent task — want me to delete the urgent task?")
    assert out == "Deleting the urgent task."


@pytest.mark.parametrize("sentence,_expected", _CENSUS)
def test_no_widened_output_holds_any_part_of_the_predicate(sentence, _expected):
    [offer] = detect_offer_questions(sentence)
    out, _ = enforce_armed_offers(sentence)
    assert offer.predicate not in out
    for phrase in ("me to", "ask me", "If you'd like", "directly"):
        assert phrase not in out


def test_a_widened_offer_with_a_catalogued_predicate_keeps_the_lead_and_the_command_text():
    out, _ = enforce_armed_offers("You have no projects yet — want me to add that project for you?")
    assert out.startswith("You have no projects yet. To do that, say: add project")


@pytest.mark.parametrize(
    "predicate",
    [
        "go ahead",
        "Go ahead",
        "go on",
        "go for it",
        "proceed",
        "do it",
        "do that",
        "do this",
        "run that",
        "run that now",
        "run it now",
        "pull it up",
        "pull that up now",
        "fetch it",
        "grab that",
        "try that",
    ],
)
def test_shape_two_predicates(predicate):
    assert is_shape_two_predicate(predicate)


@pytest.mark.parametrize(
    "predicate",
    ["run that query now", "check again", "try again", "grab both your active projects"],
)
def test_shape_one_predicates(predicate):
    assert not is_shape_two_predicate(predicate)


# CXO 16:45: when this turn failed a read, the lead is never dropped. Since issue 2476
# the lead is kept on every turn, so a failed read and any other read give one result.
@pytest.mark.parametrize("read_failed", [True, False])
@pytest.mark.parametrize(
    "sentence,expected",
    [
        (
            "I wasn't able to pull up your reminders just now — want me to try again?",
            "I wasn't able to pull up your reminders just now.",
        ),
        (
            "I couldn't pull up that list just now — want me to check again?",
            "I couldn't pull up that list just now.",
        ),
        (
            "I couldn't pull that up just now — want me to run that now?",
            "I couldn't pull that up just now. I haven't changed anything.",
        ),
    ],
)
def test_a_lead_is_always_kept(sentence, expected, read_failed):
    assert enforce_armed_offers(sentence, read_failed=read_failed) == (expected, 1)


def test_which_two_should_i_delete_is_unchanged():
    """No offer opener: ADR-083's to fix (#2310), not this seam's."""
    sentence = 'Which two should I delete — "urgent task" and "review prs"?'
    assert detect_offer_questions(sentence) == []
    assert enforce_armed_offers(sentence) == (sentence, 0)


def test_the_short_lead_keeps_its_present_rewrite():
    """The 1-3 word lead (#2080) is not the widened form; its rewrite is unchanged."""
    [offer] = detect_offer_questions("Got it — want me to go ahead?")
    assert offer.widened is False
    out, _ = enforce_armed_offers("Got it — want me to go ahead?")
    # Issue 2476 (2026-11-29): tier 3 no longer restates the predicate. A bare one gets
    # the sentence this file's own ruling wrote for the widened form.
    # Issue 2495 (CXO 01M8TCARZG, Arch 01M8TCRES3): the stand-in alone is followed by the
    # second fixed sentence.
    assert out == f"{OFFER_ONLY_STAND_IN} {STAND_IN_ALONE_SECOND_SENTENCE}"


def test_a_spaced_hyphen_is_a_dash():
    [offer] = detect_offer_questions("I set up the follow-up list - want me to add the rest?")
    assert offer.widened is True
    assert offer.lead == "I set up the follow-up list"


def test_a_widened_offer_is_never_armed():
    """Condition 3: the widened form arms nothing, even an add-project offer the
    narrow form's tier 1 could bind (the #1855 layer-2 PM fixture's offer)."""
    armed = []
    text = (
        "I found the repo you mentioned a moment ago — want me to add 'One Job' with the "
        "Design-in-Product/one-job repo to your projects now?"
    )
    out, rewrites = enforce_armed_offers(
        text,
        arm_offer=lambda record: armed.append(record) or True,
        user_text="add One Job with repo Design-in-Product/one-job",
    )
    assert armed == []
    assert rewrites == 1
    # Issue 2476: a catalogued predicate gets the lead and then the same tier-1 text the
    # narrow form writes (a command to say, never an armed yes/no).
    assert out == (
        "I found the repo you mentioned a moment ago. To do that, say: add project One Job "
        "with repo Design-in-Product/one-job."
    )


def test_something_already_armed_passes_through():
    text = 'Deleting "urgent task" — want me to go ahead?'
    assert enforce_armed_offers(text, armed_offer="workflow_offer") == (text, 0)


# Arch 11-06 17:52: a period inside a closing quote ends the sentence, so the offer
# after it is sentence-initial (PA's served reply on 34efff2af8, quoted exactly).
_NARRATED_COMPLETE = 'Completing todo #1 — "review prs." Want me to go ahead?'


def test_a_period_inside_a_closing_quote_ends_the_sentence():
    [offer] = detect_offer_questions(_NARRATED_COMPLETE)
    assert offer.sentence == "Want me to go ahead?"
    assert offer.widened is False


def test_the_narrated_complete_ask_is_rewritten():
    out, rewrites = enforce_armed_offers(_NARRATED_COMPLETE)
    assert rewrites == 1
    assert out == 'Completing todo #1 — "review prs." ' + OFFER_ONLY_STAND_IN
    assert "?" not in out


@pytest.mark.parametrize("closer", ['"', "”", "'", "’"])
def test_each_closing_quote_ends_a_sentence(closer):
    text = f"I saw {closer}x.{closer} Want me to add it?".replace(
        f"{closer}x.{closer}", f"{closer}x.{closer}"
    )
    [offer] = detect_offer_questions(text)
    assert offer.sentence == "Want me to add it?"


def test_a_quote_mid_word_does_not_split():
    # Until issue 2513 (2026-12-04) "ok want me to add it?" was outside the family, so
    # this read ``== []``. The short lead with no punctuation is in the family now
    # (Arch, mail 01M90VD6KC). What this test is about is unchanged and now visible:
    # the apostrophe in "It's" ends no sentence, so the one sentence found starts after
    # the closing quote, not after "It'".
    [offer] = detect_offer_questions('It\'s "fine." ok want me to add it?')
    assert offer.sentence == "ok want me to add it?"
    assert detect_offer_questions("It's fine, so add it.") == []
