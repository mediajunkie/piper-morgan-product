"""Issue 2776 (Arch 2026-12-22): a reminder ask whose clock time cannot be read was
answered "none" by the router, so the floor model wrote a question nothing received. The
lever is the least-perturbing one: an ADDITIVE ``ACTION_EXAMPLES`` phrase, the description
unchanged. Rule 7's measured run is on the issue. No LLM, no DB.
"""

from __future__ import annotations

from services.intent_service.action_registry import ACTION_EXAMPLES
from services.intent_service.inversion_router import derive_routing_grammar
from services.intent_service.temporal_utils import parse_reminder_time

KEY = ("EXECUTION", "create_reminder")
ORIGINAL = "Remind me tomorrow at 9am to follow up with Sam"
ADDED = "Remind me to send the invoice at 31:75"


def test_the_original_example_is_kept_and_the_bad_time_phrase_is_added():
    assert ACTION_EXAMPLES[KEY] == f"{ORIGINAL} / {ADDED}"


def test_the_added_phrase_carries_a_time_the_parser_cannot_read():
    # The phrase stands for the case only while the handler would ask about its time.
    when, _label = parse_reminder_time(ADDED)
    assert when is None


def test_the_router_catalog_shows_both_phrases_and_the_description_is_unchanged():
    op = next(o for o in derive_routing_grammar().operations if o.name == "create_reminder")
    assert op.example == f"{ORIGINAL} / {ADDED}"
    assert op.description == "Create-reminder"
