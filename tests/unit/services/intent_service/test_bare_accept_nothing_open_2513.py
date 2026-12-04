"""Issue 2513 (Arch's ruling and CXO's words, 2026-12-04): a bare "yes" with nothing
armed gets a line from code that says nothing was done, and never the floor.

Found locally on OpenAI, 3 of 3 (``dev/2026/12/04/2505-classifier-measurement/
report-2513-pending-confirm-then-yes.md``): a todo confirm was shown; ``show my todos``
dropped it (a non-answer turn drops a confirm; Arch ruled against re-arming); ``yes``
then met no offer, went to the floor, and the floor replied "I've marked ... as done"
while the todo was still pending.

Layer: the confirm seam's accept vocabulary on strings; the gate method
``IntentService._bare_accept_nothing_open`` on stub Intents (no model, no database, no
floor); and a source pin that the gate sits before the floor call. The three-turn
sequence end to end is the local read named above, re-run after this lands, and Web's
served read.
"""

from __future__ import annotations

import inspect
from unittest.mock import MagicMock

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingResult, IntentService
from services.intent_service.soft_invocation import is_bare_accept
from services.shared_types import IntentCategory
from services.ui_messages.keyless_pleasantry import (
    BARE_ACCEPT_NOTHING_OPEN,
    BARE_DECLINE_NOTHING_OPEN,
)

BARE = ["yes", "Yes.", "yes!", "yep", "y", "sure", "ok", "okay", "go ahead", "do it", "yes please"]
NOT_BARE = [
    "yes, and show my todos",
    "yes?",
    "yes mark the vendor call done",
    "show my todos",
    "ok so what's due today",
    "thanks",
    "",
    "   ",
]


def _intent(message, category=IntentCategory.CONVERSATION, action="acknowledgment", context=None):
    return Intent(
        category=category,
        action=action,
        original_message=message,
        confidence=0.9,
        context=dict(context or {}),
    )


@pytest.fixture
def service():
    svc = IntentService.__new__(IntentService)
    svc.logger = MagicMock()
    return svc


def test_the_words_are_cxos():
    # Her second wording (mail 01M90TGC4N): it must also fit "ok" after an ordinary answer.
    assert BARE_ACCEPT_NOTHING_OPEN == (
        "Nothing is waiting on an answer from you, so I haven't changed anything. "
        "If there's something you'd like me to do, just tell me."
    )
    for claim in ("marked", "done.", "deleted", "created", "added"):
        assert claim not in BARE_ACCEPT_NOTHING_OPEN


class TestGate:
    @pytest.mark.parametrize("text", BARE)
    def test_a_bare_affirmative_with_nothing_armed_gets_the_constant(self, service, text):
        assert is_bare_accept(text)  # the confirm seam's own set
        out = service._bare_accept_nothing_open(_intent(text))
        assert isinstance(out, IntentProcessingResult)
        assert out.success is True and out.requires_clarification is False
        assert out.message == BARE_ACCEPT_NOTHING_OPEN
        assert out.intent_data["bare_accept_nothing_open"] is True

    @pytest.mark.parametrize("action", ["clarification_needed", "acknowledgment", "general_chat"])
    def test_the_routes_seen_in_the_2513_read(self, service, action):
        """``yes`` was classified CONVERSATION/clarification_needed twice and
        CONVERSATION/acknowledgment once in the three samples."""
        out = service._bare_accept_nothing_open(_intent("yes", action=action))
        assert out is not None and out.message == BARE_ACCEPT_NOTHING_OPEN

    def test_unknown_category_too(self, service):
        out = service._bare_accept_nothing_open(_intent("yes", IntentCategory.UNKNOWN, "unknown"))
        assert out is not None and out.message == BARE_ACCEPT_NOTHING_OPEN

    @pytest.mark.parametrize("rail", ["WorkflowOffer", "LastOffer"])
    def test_a_yes_to_a_live_armed_offer_is_left_to_its_seam(self, service, rail):
        out = service._bare_accept_nothing_open(_intent("yes", context={"armed_offer_rail": rail}))
        assert out is None

    @pytest.mark.parametrize("text", NOT_BARE)
    def test_a_turn_that_is_not_a_bare_affirmative_is_unchanged(self, service, text):
        assert not is_bare_accept(text)
        assert service._bare_accept_nothing_open(_intent(text)) is None

    def test_other_categories_are_untouched(self, service):
        assert (
            service._bare_accept_nothing_open(
                _intent("yes", IntentCategory.EXECUTION, "complete_todo")
            )
            is None
        )

    def test_the_message_falls_back_to_context(self, service):
        i = _intent("", context={"original_message": "yes"})
        i.original_message = ""
        assert service._bare_accept_nothing_open(i) is not None

    def test_a_bare_decline_keeps_its_own_line(self, service):
        """#2004's ruling stands: a bare "no" with nothing open is "Okay."."""
        assert service._bare_accept_nothing_open(_intent("no")) is None
        out = service._bare_decline_nothing_open(_intent("no"))
        assert out is not None and out.message == BARE_DECLINE_NOTHING_OPEN


def test_the_gate_sits_before_the_floor_call_and_beside_the_decline_gate():
    import services.intent.intent_service as mod

    src = inspect.getsource(mod)
    decline = src.index("self._bare_decline_nothing_open(intent)")
    accept = src.index("self._bare_accept_nothing_open(intent)")
    floor = src.index("await self._handle_floor_with_context(", accept)
    assert decline < accept < floor
    # inside the floor-routing branch, as the decline gate is
    assert src.rindex("if self._should_route_to_floor(intent):", 0, accept) > 0
    between = src[decline:accept]
    assert "await self._handle_floor_with_context(" not in between
