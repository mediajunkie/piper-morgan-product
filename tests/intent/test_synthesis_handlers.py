"""
Tests for SYNTHESIS category handlers in IntentService.

These tests cover content generation and summarization handlers that CREATE new artifacts
(as opposed to ANALYSIS handlers that read/analyze existing data).

Test Coverage:
- _handle_generate_content: since 2717 and 2580 group D (2026-12-19) it hands the
  turn to the general reply. The status-report, README-section and issue-template
  generators were retired with their tests.

Created: 2025-10-11 (Phase 3 & 3B - GREAT-4D)
Updated: 2025-10-11 (Phase 3B - Added summarization tests)
Updated: 2026-08-16 (#1624 — the Phase-3B `_handle_summarize` tests were DELETED
along with the handler itself: dormant/off-path since #1158 (summaries always
floor), so they were exercising dead code. Live summarize coverage:
tests/unit/services/intent_service/test_summary_fetch_augment_1187.py (the
issue/commit floor path) + test_summarize_document_rail_1624.py (the
uploaded-document rail path).)
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingResult, IntentService
from services.shared_types import IntentCategory


@pytest.fixture
def mock_orchestration_engine():
    """Mock orchestration engine for testing."""
    from unittest.mock import Mock

    mock_engine = Mock()
    mock_engine.create_workflow_from_intent = AsyncMock()

    # Mock workflow
    mock_workflow = Mock()
    mock_workflow.id = "test-workflow-synthesis"
    mock_engine.create_workflow_from_intent.return_value = mock_workflow

    return mock_engine


@pytest.fixture
def intent_service(mock_orchestration_engine):
    """Create IntentService instance for testing."""
    return IntentService()


class TestSynthesisHandlers:
    """Test suite for SYNTHESIS category handlers."""

    # =========================================================================
    # HANDLER EXISTENCE AND VALIDATION TESTS
    # =========================================================================

    def test_generate_content_handler_exists(self, intent_service):
        """Test that _handle_generate_content handler exists and is callable."""
        assert hasattr(intent_service, "_handle_generate_content")
        assert callable(intent_service._handle_generate_content)

    @pytest.mark.asyncio
    async def test_generate_content_missing_content_type(self, intent_service):
        """Test validation when content_type parameter is missing."""
        intent = Intent(
            original_message="generate content",
            category=IntentCategory.SYNTHESIS,
            action="generate_content",
            confidence=0.95,
            context={
                # Missing content_type
            },
        )

        floor_result = MagicMock(name="floor_result")
        intent_service._handle_unknown_intent = AsyncMock(return_value=floor_result)

        result = await intent_service._handle_generate_content(
            intent, workflow_id="test_wf", session_id="s-1"
        )

        # 2717 (Arch 01MA67KCNR): nothing writes content_type, so a missing type
        # hands the turn to the general reply instead of the #2139 line.
        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, "s-1", None)
        assert result is floor_result

    @pytest.mark.asyncio
    async def test_generate_content_floors_even_with_every_key_present(self, intent_service):
        """2580 group D: the in-request generators are retired, so the handler hands
        the turn to the general reply whatever the context carries."""
        intent = Intent(
            original_message="write a status report for acme/widgets",
            category=IntentCategory.SYNTHESIS,
            action="generate_content",
            confidence=0.95,
            context={
                "content_type": "status_report",
                "repository": "acme/widgets",
                "data_type": "repository_metrics",
            },
        )

        floor_result = MagicMock(name="floor_result")
        intent_service._handle_unknown_intent = AsyncMock(return_value=floor_result)

        result = await intent_service._handle_generate_content(
            intent, workflow_id="test_wf", session_id="s-1", user_id="u-1"
        )

        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, "s-1", "u-1")
        assert result is floor_result
