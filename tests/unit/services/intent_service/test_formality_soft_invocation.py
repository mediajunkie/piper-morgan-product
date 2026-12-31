"""
Issue 2906 (CXO 01MB28V6JC): soft-invocation offers have ONE wording each.

These replaced #838's tier tests. ``SoftInvocationDetector`` and
``WorkflowOfferService`` still accept ``formality_baseline`` and ignore it: every
person gets the former "balanced" wording, and no code path picks reply words by a
person's warmth setting (ADR-080).
"""

from dataclasses import dataclass
from unittest.mock import patch

import pytest

from services.intent_service.soft_invocation import (
    _SOFT_TRIGGER_PATTERNS,
    SoftInvocationDetector,
    WorkflowOffer,
    WorkflowOfferService,
)


@dataclass
class _MockWorkflowEntry:
    description: str = ""


# #923: Mock registry with all workflow types so pattern tests aren't gated
_ALL_WORKFLOW_TYPES = {
    wf_type: _MockWorkflowEntry(description=wf_type)
    for wf_type in [
        "meeting",
        "project_setup",
        "status_check",
        "standup",
        "review",
        "priority_check",
        "reminder",
    ]
}


@pytest.fixture(autouse=True)
def _mock_registry():
    with patch(
        "services.intent_service.workflow_dispatcher.get_registered_workflows",
        return_value=_ALL_WORKFLOW_TYPES,
    ):
        yield


@pytest.fixture
def detector():
    return SoftInvocationDetector()


@pytest.fixture
def offer_service():
    return WorkflowOfferService()


BASELINES = (None, 0.0, 0.1, 0.33, 0.5, 0.6, 0.67, 0.7, 0.8, 1.0)

# (message, workflow_type, offer wording, decline wording): the "balanced" texts
# as they stood on main before 2906, copied as literals.
OFFERS = [
    (
        "I need to get the team together Tuesday",
        "meeting",
        "I could help set up a meeting. Want me to find a time?",
        "No worries, just let me know if you change your mind.",
    ),
    (
        "This project is getting really complicated",
        "project_setup",
        "I could help organize things. Want to set up some structure?",
        "Got it, no worries. I'm here if you need help later.",
    ),
    (
        "I'm worried about the deadline",
        "status_check",
        "Want me to pull up the project status so we can see where things stand?",
        "No problem. Just ask whenever you want an update.",
    ),
    (
        "The team needs better alignment",
        "standup",
        "A standup could help with that. Want me to start one?",
        "Sure thing. Let me know if you change your mind.",
    ),
    (
        "Can someone review this pull request please",
        "review",
        "I could help coordinate a review. Want me to set that up?",
        "No worries, just let me know when you're ready.",
    ),
    (
        "I don't know what to focus on anymore",
        "priority_check",
        "I can help sort out priorities. Want me to take a look at what's on your plate?",
        "Okay, just let me know when you want to dig in.",
    ),
    (
        "I keep forgetting to follow up on that",
        "reminder",
        "I can help you keep track of that. Want me to set a reminder?",
        "No problem. Just mention it again if you need a nudge.",
    ),
]

STARTS = {
    "meeting": "Great! Let me help set that up.",
    "project_setup": "Let's get things organized.",
    "status_check": "Let me pull that up for you.",
    "standup": "Let's do a quick standup.",
    "review": "I'll help coordinate that.",
    "priority_check": "Let me take a look at what you've got going on.",
    "reminder": "Setting that reminder.",
}


class TestOneOfferWording:
    @pytest.mark.parametrize("message, workflow_type, offer, decline", OFFERS)
    @pytest.mark.parametrize("baseline", BASELINES)
    def test_every_baseline_gets_the_one_offer_and_decline(
        self, detector, baseline, message, workflow_type, offer, decline
    ):
        result = detector.detect(message, formality_baseline=baseline)
        assert result.has_offer
        assert result.offer.workflow_type == workflow_type
        assert result.offer.offer_message == offer
        assert result.offer.decline_message == decline

    @pytest.mark.parametrize("message, workflow_type, offer, decline", OFFERS)
    def test_omitted_baseline_gets_the_same(self, detector, message, workflow_type, offer, decline):
        result = detector.detect(message)
        assert (result.offer.offer_message, result.offer.decline_message) == (offer, decline)

    def test_the_table_holds_one_string_per_message(self):
        """Was: three tiers per pattern. Now each entry carries two plain strings."""
        assert len(_SOFT_TRIGGER_PATTERNS) == len(OFFERS)
        by_type = {wf: (o, d) for _m, wf, o, d in OFFERS}
        for _patterns, workflow_type, offer_msg, decline_msg in _SOFT_TRIGGER_PATTERNS:
            assert (offer_msg, decline_msg) == by_type[workflow_type]


class TestOneAcceptanceWording:
    @pytest.mark.parametrize("workflow_type", sorted(STARTS))
    @pytest.mark.parametrize("baseline", BASELINES)
    def test_every_baseline_gets_the_one_start_line(self, offer_service, workflow_type, baseline):
        assert (
            offer_service.format_acceptance(workflow_type, formality_baseline=baseline)
            == STARTS[workflow_type]
        )

    @pytest.mark.parametrize("workflow_type", sorted(STARTS))
    def test_no_baseline_arg_gets_the_same(self, offer_service, workflow_type):
        assert offer_service.format_acceptance(workflow_type) == STARTS[workflow_type]

    @pytest.mark.parametrize("baseline", BASELINES)
    def test_unknown_workflow_gets_one_default(self, offer_service, baseline):
        assert (
            offer_service.format_acceptance("nonexistent", formality_baseline=baseline)
            == "Let me help with that."
        )


class TestFormatDecline:
    def test_decline_returns_the_offers_message_at_any_baseline(self, offer_service):
        offer = WorkflowOffer(
            workflow_type="meeting",
            offer_message="x",
            decline_message="No worries, just let me know if you change your mind.",
            confidence=0.7,
            trigger_pattern="p",
        )
        for baseline in BASELINES:
            assert (
                offer_service.format_decline(offer, formality_baseline=baseline)
                == offer.decline_message
            )


class TestNoCodePathPicksWordsByWarmth:
    """Issue 2906's acceptance: the ``formality_label`` callers are gone."""

    def test_formality_label_has_no_caller_in_services_or_web(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[4]
        own = root / "services" / "personality" / "formality.py"
        callers = []
        for top in ("services", "web", "cli", "scripts"):
            for path in (root / top).rglob("*.py"):
                if path == own:
                    continue
                if "formality_label" in path.read_text(encoding="utf-8", errors="ignore"):
                    callers.append(str(path.relative_to(root)))
        assert callers == []

    def test_the_control_finds_the_definition(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[4]
        text = (root / "services" / "personality" / "formality.py").read_text(encoding="utf-8")
        assert "def formality_label(" in text
