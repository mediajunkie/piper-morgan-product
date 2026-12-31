"""Issue 2797 (b): a to-do ask that says its day first ("tomorrow, add a to-do to buy
milk") was read as a reminder by the router. Arch's lever (mail
01MB6NWA9214CSQDNHGM1E620M) is the least-perturbing one, as for analyze_blockers on
2026-10-14: an ADDITIVE example on ``create_todo``, the description unchanged, measured
under rule 7 against CXO's bar (date-first-2797b-bar-cxo-2026-12-31.md) before landing.

These tests hold the shape of the change. What the router then chooses is measured with
real calls, not here. No LLM, no DB.
"""

from __future__ import annotations

from services.intent_service.action_registry import ACTION_DESCRIPTIONS, ACTION_EXAMPLES

CREATE_TODO = ("EXECUTION", "create_todo")
CREATE_REMINDER = ("EXECUTION", "create_reminder")

#: The sentences the measurement is made on. They are held out of the example, so the
#: run measures the change and is not taught its own rows (Arch; CXO's bar file).
HELD_OUT = (
    "tomorrow, add a to-do to buy milk",
    "friday, add a to-do to send the invoice",
    "next tuesday, add a to-do to cancel the trial",
    "by Friday, add a to-do to send the invoice",
    "on Thursday add a to-do to water the fern",
)


def test_the_example_keeps_the_first_phrasing_and_adds_a_day_first_one():
    example = ACTION_EXAMPLES[CREATE_TODO]
    first, sep, second = example.partition(" / ")
    assert first == "Add a todo to review the Q3 roadmap"  # the original, kept
    assert sep and second == "Next week, add a to-do to renew the domain"
    assert second.lower().startswith("next week,")  # the day comes first
    assert "to-do" in second  # and it names the noun


def test_no_measured_sentence_is_in_the_example():
    example = ACTION_EXAMPLES[CREATE_TODO].lower()
    for sentence in HELD_OUT:
        assert sentence.lower() not in example, sentence


def test_the_reminder_example_and_both_descriptions_are_as_they_were():
    assert ACTION_EXAMPLES[CREATE_REMINDER] == "Remind me tomorrow at 9am to follow up with Sam"
    # The fix is an example, never a description sentence.
    for key in (CREATE_TODO, CREATE_REMINDER):
        description = ACTION_DESCRIPTIONS.get(key, "")
        assert "next week" not in description.lower(), description
        assert "renew the domain" not in description.lower(), description
