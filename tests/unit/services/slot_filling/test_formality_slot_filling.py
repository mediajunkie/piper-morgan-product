"""
Tests for formality-aware slot-filling messages.

Issue #838: Make SlotFillingManager formality-aware.

Tests cover:
- _slot_message helper with warm/balanced/professional baselines
- _slot_message default (None) returns balanced text
- start_filling passes formality_baseline through to session
- Cancel messages vary by formality
- Complete messages vary by formality
"""

from unittest.mock import AsyncMock

import pytest

from services.shared_types import SlotFillingState
from services.slot_filling.slot_filling_manager import SlotFillingManager, _slot_message
from services.slot_filling.slot_template import MEETING_TEMPLATE


@pytest.fixture
def mock_llm():
    """Mock LLM service."""
    llm = AsyncMock()
    llm.complete = AsyncMock(return_value="{}")
    return llm


@pytest.fixture
def manager(mock_llm):
    """SlotFillingManager with mock LLM."""
    return SlotFillingManager(llm_service=mock_llm)


BASELINES = (None, 0.0, 0.1, 0.33, 0.5, 0.6, 0.67, 0.7, 0.8, 1.0)

# Issue 2906 (CXO 01MB28V6JC): the former "balanced" wording, for everyone.
ONE_WORDING = {
    "session_expired": "I lost track of what we were setting up. Could you start again?",
    # Issue 2927 (CXO): the build word "slot-filling" left this line.
    "session_ended": "That setup has already finished.",
    "cancelled": "No problem, cancelled.",
    "done": "Done!",
}


class TestSlotMessageHelper:
    """Issue 2906: a slot-filling message has one wording; warmth never picks words."""

    @pytest.mark.parametrize("key", sorted(ONE_WORDING))
    @pytest.mark.parametrize("baseline", BASELINES)
    def test_every_baseline_gets_the_one_wording(self, key, baseline):
        assert _slot_message(key, formality_baseline=baseline) == ONE_WORDING[key]

    def test_the_table_holds_exactly_these_messages(self):
        from services.slot_filling.slot_filling_manager import _SLOT_MESSAGES

        assert _SLOT_MESSAGES == ONE_WORDING


class TestFormalityPassthrough:
    """Tests that formality_baseline is stored on session and flows through."""

    @pytest.mark.asyncio
    async def test_start_filling_stores_formality_on_session(self, manager, mock_llm):
        """start_filling stores formality_baseline on the session."""
        mock_llm.complete.return_value = "{}"
        await manager.start_filling(
            user_id="user1",
            session_id="sess1",
            template=MEETING_TEMPLATE,
            initial_message="Schedule a meeting",
            formality_baseline=0.8,
        )

        session = manager.get_session("sess1")
        assert session is not None
        assert session.formality_baseline == 0.8

    @pytest.mark.asyncio
    async def test_start_filling_default_formality_is_none(self, manager, mock_llm):
        """start_filling without formality_baseline defaults to None."""
        mock_llm.complete.return_value = "{}"
        await manager.start_filling(
            user_id="user1",
            session_id="sess1",
            template=MEETING_TEMPLATE,
            initial_message="Schedule a meeting",
        )

        session = manager.get_session("sess1")
        assert session is not None
        assert session.formality_baseline is None


class TestCancelFormality:
    """Issue 2906: the cancel message is the same at every warmth."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("baseline", [None, 0.1, 0.5, 0.8])
    @pytest.mark.parametrize("words", ["Never mind", "cancel"])
    async def test_cancel_message_is_the_same_at_every_baseline(
        self, manager, mock_llm, baseline, words
    ):
        mock_llm.complete.return_value = "{}"
        await manager.start_filling(
            user_id="user1",
            session_id="sess1",
            template=MEETING_TEMPLATE,
            initial_message="Schedule a meeting",
            formality_baseline=baseline,
        )

        response = await manager.handle_turn("user1", "sess1", words)
        assert response.is_cancelled
        assert response.message == "No problem, cancelled."
