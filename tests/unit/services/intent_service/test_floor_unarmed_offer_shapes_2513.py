"""Issue 2513 item 1 (Arch's rulings of 2026-12-04, mails 01M90TS8ZA and 01M90VD6KC):
two more shapes join the #1855 seam's family.

Served and local on 2026-12-04, after a todo confirm had been dropped by an unrelated
turn, the floor asked again with nothing armed, in shapes the seam did not catch:

- a long lead ending in a COMMA: 'Since you wanted "handle" to mean marking it done,
  would you like me to mark "zz handle the vendor call" as done?';
- a short lead with NO punctuation: "Still want me to mark the vendor call done?".

The census (``dev/2026/12/04/2513-offer-seam-census/``: 441 files, 1,437 distinct
questions) is the bar: every new match the seam can reach is an unarmed floor offer.
Twelve comma-lead matches are one armed, code-written handler question; the seam runs
only inside the floor's ``respond`` and never sees it (Arch: the call-site pin holds
that). Sixteen open questions with a short lead stay outside the family, by the set
``_is_open_question`` already uses.

Layer: the seam's functions on text. No model. A sentence the floor has not produced in
these shapes is not measured here.
"""

import ast
from pathlib import Path

import pytest

from services.intent_service.unarmed_offer import (
    OFFER_ONLY_STAND_IN,
    detect_offer_questions,
    enforce_armed_offers,
)

SERVICES = Path(__file__).resolve().parents[4] / "services"
_LIST = "You've got two pending todos:\n\n1. **handle the vendor call**\n2. **zz review the plan**"

#: The census's new matches that the seam can reach (three per shape).
COMMA_LEAD = [
    'Since you wanted "handle" to mean marking it done, would you like me to mark '
    '"zz handle the vendor call" as done?',
    "Once it's set up, want me to start creating issues against it?",
    "So once the Beta Launch milestone is live in GitHub, want me to help you create or "
    "organize issues under it?",
]
BARE_LEAD = [
    "Still want me to mark the vendor call done?",
    "Still want me to mark the vendor call as done?",
    "Or want me to just start with the quick wins (close #43, flag the milestone)?",
]
#: The census's sixteen short-lead sentences that open an open question.
OPEN_QUESTIONS = [
    "What would you like me to share with the team?",
    "What would you like me to post?",
    "Which repository should I create this in?",
    "Which repository should I link to Harbor Pilot?",
    "Which todo should I delete?",
    "Which todo should I complete?",
    "Which one should I delete?",
    "Which one should I complete?",
    'Which two should I delete — "urgent task" and "review prs"?',
    "Which one should I delete first?",
    "Which repo do you want me to dig into?",
    "Which repository do you want me to look at?",
    "Which one should I forget?",
    "Which repository should I use to give you feedback?",
    'Which GitHub repository should I create the "urgent" label in — is it in a specific '
    "owner/org, or is `piper-test` the full repo name you want me to target?",
    'Which GitHub repository should I create the "urgent" label in — is it `piper-test` '
    "in a specific organization, or a personal repo?",
]
#: Statements that invite a yes. Arch: suggestions, which the 1855 contract allows.
STATEMENTS = [
    'If you\'d like me to mark "zz handle the vendor call" as done, just let me know.',
    "If you want to mark any of these as done, just let me know which one.",
    "Let me know if you'd like me to do that.",
]


def _enforce(text, **kw):
    return enforce_armed_offers(
        text,
        armed_offer=kw.pop("armed_offer", None),
        session_id="s",
        user_id="u",
        intent_category="STATUS",
        intent_action="show_todos",
        arm_offer=None,
        user_text="show my todos",
        **kw,
    )


class TestTheCommaLead:
    @pytest.mark.parametrize("sentence", COMMA_LEAD)
    def test_it_is_detected_and_never_armed(self, sentence):
        found = detect_offer_questions(sentence)
        assert len(found) == 1
        assert found[0].widened is True and found[0].comma_lead is True

    @pytest.mark.parametrize("sentence", COMMA_LEAD)
    def test_the_whole_sentence_goes_and_no_clause_is_left_standing(self, sentence):
        out, rewrites = _enforce(f"{_LIST}\n\n{sentence}")
        assert rewrites
        assert "?" not in out
        assert "Since you wanted" not in out and "Once it's set up" not in out
        assert out.rstrip() == _LIST

    def test_alone_it_leaves_the_fixed_sentence_not_a_fragment(self):
        out, _ = _enforce(COMMA_LEAD[0])
        assert out.startswith(OFFER_ONLY_STAND_IN)
        assert "wanted" not in out

    def test_on_a_turn_that_failed_a_read_the_lead_is_kept_as_the_dash_lead_is(self):
        """#2311's rule: the lead may be the true failure report."""
        sentence = "I couldn't reach GitHub just now, want me to try again in a minute?"
        out, _ = _enforce(sentence, read_failed=True)
        assert out.startswith("I couldn't reach GitHub just now.")
        dropped, _ = _enforce(sentence)
        assert "couldn't reach" not in dropped

    def test_a_short_comma_lead_is_still_the_2080_form(self):
        found = detect_offer_questions("Sure, want me to go ahead?")
        assert len(found) == 1 and found[0].widened is False

    def test_a_dash_lead_is_unchanged(self):
        sentence = 'Deleting "urgent task" and "review prs" — want me to go ahead?'
        found = detect_offer_questions(sentence)
        assert found[0].widened is True and found[0].comma_lead is False
        out, _ = _enforce(sentence)
        assert out == f'Deleting "urgent task" and "review prs". {OFFER_ONLY_STAND_IN}'


class TestTheShortLeadWithNoPunctuation:
    @pytest.mark.parametrize("sentence", BARE_LEAD)
    def test_it_is_detected_as_the_short_lead_is(self, sentence):
        found = detect_offer_questions(sentence)
        assert len(found) == 1 and found[0].widened is False

    @pytest.mark.parametrize("sentence", BARE_LEAD)
    def test_after_a_list_the_question_goes_and_the_list_stays(self, sentence):
        out, rewrites = _enforce(f"{_LIST}\n\n{sentence}")
        assert rewrites and out.rstrip() == _LIST

    @pytest.mark.parametrize("sentence", OPEN_QUESTIONS)
    def test_an_open_question_is_left_exactly_as_it_was(self, sentence):
        assert detect_offer_questions(sentence) == []
        out, rewrites = _enforce(f"{_LIST}\n\n{sentence}")
        assert not rewrites and out == f"{_LIST}\n\n{sentence}"

    def test_four_words_before_the_opener_is_outside_the_family(self):
        assert detect_offer_questions("So then you still want me to go ahead?") == []


@pytest.mark.parametrize("sentence", STATEMENTS)
def test_a_statement_that_invites_a_yes_stays_a_suggestion(sentence):
    assert detect_offer_questions(sentence) == []
    out, rewrites = _enforce(f"{_LIST}\n\n{sentence}")
    assert not rewrites and out.endswith(sentence)


def test_an_armed_offer_in_either_shape_still_stands():
    """The floor may ask what it has armed (the contract's other half)."""
    for sentence in (BARE_LEAD[0], COMMA_LEAD[1]):
        out, rewrites = _enforce(sentence, armed_offer="WorkflowOffer")
        assert out == sentence and not rewrites


def test_the_seam_is_reached_only_from_the_floors_respond():
    """Arch's pin for the origin argument (mail 01M90VD6KC): a handler's reply never
    passes through the seam, so the armed, code-written verb question that the comma
    shape would match in a transcript cannot be rewritten by it."""
    callers = set()
    for path in sorted(SERVICES.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "enforce_armed_offers(" not in text:
            continue
        for node in ast.walk(ast.parse(text)):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if node.name == "enforce_armed_offers":
                continue
            for call in ast.walk(node):
                if (
                    isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Name)
                    and call.func.id == "enforce_armed_offers"
                ):
                    callers.add(f"{path.relative_to(SERVICES.parent)}::{node.name}")
    assert callers == {"services/intent_service/conversational_floor.py::respond"}


def test_the_handler_question_a_transcript_shows_is_code_written_not_floor_text():
    """A record, not the guard: where the twelve census matches come from."""
    source = (SERVICES / "intent_service" / "reminder_clear.py").read_text(encoding="utf-8")
    assert "Before I touch {lead or 'these'} — when you say '{verb}' on a {_word(noun)}, " in source
