"""Issue 2478 (Arch, mail 01M8J5Z9V0): the setup detector matched a substring.

Served on beta: "can you set up a milestone for the beta launch in piper-test?" got the
getting-started checklist. The router chose guidance, and then ``_detect_setup_request``
found "piper" inside "piper-test" and chose the checklist. A setup noun now counts only
when it stands as a word of its own.

Layer: the detector, called directly. Which wordings the router sends to guidance is the
catalog description's matter (the same issue's router change).
"""

import pytest

from services.domain.models import Intent
from services.intent_service.canonical_handlers import CanonicalHandlers
from services.shared_types import IntentCategory


def _topic(message: str):
    handler = CanonicalHandlers.__new__(CanonicalHandlers)
    intent = Intent(
        category=IntentCategory.GUIDANCE,
        action="get_contextual_guidance",
        confidence=0.9,
        original_message=message,
        context={"original_message": message},
    )
    return handler._detect_setup_request(intent)


@pytest.mark.parametrize(
    "message",
    (
        "can you set up a milestone for the beta launch in piper-test?",
        "set up a label called urgent in pipermorgan/piper-test",
        "configure the build for owner/piper",
        "set up a check for the subsystem",
        "set up a note in piper.md",
        "configure my ecosystem dashboard",
    ),
)
def test_a_name_that_only_contains_a_setup_noun_is_not_a_setup_request(message):
    assert _topic(message) is None


@pytest.mark.parametrize(
    "message, topic",
    (
        ("help me set up piper", "general"),
        ("How do I set up Piper?", "general"),
        ("set up everything.", "general"),
        ("help me configure the system", "general"),
        ("I want to set up my projects", "projects"),
        ("set up my portfolio", "projects"),
        ("how do I connect GitHub?", "integrations"),
        ("help me set up github", "integrations"),
        ("connect my calendar.", "integrations"),
        ("set up the Slack integration", "integrations"),
    ),
)
def test_a_real_setup_request_is_still_detected(message, topic):
    assert _topic(message) == topic


def test_a_sprint_board_names_no_setup_target():
    """The wording Arch asked to have read: no setup noun, so no checklist."""
    assert _topic("set up a sprint board for the beta launch") is None
