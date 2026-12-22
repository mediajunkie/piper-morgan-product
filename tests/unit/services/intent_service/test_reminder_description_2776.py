"""Issue 2776: the catalog line for ``create_reminder`` says when it applies.

The router's catalog and the floor's capability list read one description per
operation, derived from the rail entry. ``create_reminder``'s was the bare
"Create-reminder", and "remind me to review the beta notes at 25:99" was routed to no
operation 6 of 6 (measured 2026-12-22), so the conversation model asked for the time
and nothing was armed to receive the answer. An added example alone did not move it
(same day, 0 of 6).

This file pins the words and what they claim. Whether the router then reads the
message as ``create_reminder`` is the measured run's subject, not this file's.
Layer: the registry and the derived grammar. No model is called.
"""

from services.intent_service.inversion_router import derive_routing_grammar
from services.intent_service.temporal_utils import parse_reminder_time
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.workflow_entries import register_default_workflows

# CXO, verbatim (mail 01MAF7MBECYQXS76N2NJ4CV64V). A drifted word is a bug.
WORDS = (
    "Set a reminder for a task at a time: 'remind me to send the invoice at 3pm', "
    "'remind me tomorrow to call Sam'. If the time is missing, has already passed or "
    "can't be read, it is still a reminder, and Piper asks for the time."
)


def _operation():
    register_default_workflows()
    ops = {op.name: op for op in derive_routing_grammar().operations}
    return ops["create_reminder"]


def test_the_catalog_line_is_cxos_words_with_the_marker_stripped():
    assert _operation().description == WORDS


def test_the_example_is_unchanged_and_carries_no_unreadable_time():
    """Arch: the description alone. The example that failed its run is not here, and
    the description does not teach a bad time."""
    example = _operation().example
    assert example == "Remind me tomorrow at 9am to follow up with Sam"
    assert parse_reminder_time(example)[0] is not None
    for bad in ("13pm", "25:99", "31:75"):
        assert bad not in WORDS and bad not in example


def test_the_words_avoid_notation_and_internal_vocabulary():
    """CXO: the floor may paraphrase this line to a person."""
    lowered = WORDS.lower()
    assert "this operation" not in lowered
    assert " x " not in lowered and " t " not in lowered
    assert "not for" not in lowered


def test_every_alias_of_the_entry_reads_the_same_line():
    entries = get_action_workflows()
    assert entries["set_reminder"] is entries["create_reminder"]
    assert entries["add_reminder"] is entries["create_reminder"]
