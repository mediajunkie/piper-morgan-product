"""
Tests for LEARNING category handlers in IntentService.

These tests cover pattern learning handlers that LEARN from historical data
to identify patterns, recognize similarities, and improve future decisions.

Test Coverage:
- _handle_learn_pattern: since 2717 and 2580 group D (2026-12-19) a hand-off to the
  general reply. The pattern read and its validation were retired with their tests
  (missing_source, unknown_type, issue_similarity_success, with_examples,
  no_data_graceful).

Created: 2025-10-11 (Phase 5 - GAP-1 FINAL HANDLER)
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingResult, IntentService
from services.shared_types import IntentCategory


@pytest.fixture
def mock_orchestration_engine():
    """Mock orchestration engine for testing."""
    mock_engine = Mock()
    mock_engine.create_workflow_from_intent = AsyncMock()

    # Mock workflow
    mock_workflow = Mock()
    mock_workflow.id = "test-workflow-learning"
    mock_engine.create_workflow_from_intent.return_value = mock_workflow

    return mock_engine


@pytest.fixture
def intent_service(mock_orchestration_engine):
    """Create IntentService instance for testing."""
    return IntentService()


class TestHandleLearnPattern:
    """Test suite for LEARNING category - pattern learning handler."""

    # =========================================================================
    # HANDLER EXISTENCE AND VALIDATION TESTS
    # =========================================================================

    def test_learn_pattern_handler_exists(self, intent_service):
        """Test that _handle_learn_pattern handler exists and is callable."""
        assert hasattr(intent_service, "_handle_learn_pattern")
        assert callable(intent_service._handle_learn_pattern)

    @pytest.mark.asyncio
    async def test_learn_pattern_not_placeholder(self, intent_service):
        """Test that handler is NOT a placeholder (no requires_clarification=True)."""
        intent = Intent(
            original_message="learn from authentication issues",
            category=IntentCategory.LEARNING,
            action="learn_pattern",
            confidence=0.95,
            context={
                "pattern_type": "issue_similarity",
                "source": "github_issues",
                "query": "authentication",
            },
        )

        result = await intent_service._handle_learn_pattern(
            intent, workflow_id="test_wf", session_id="s-1"
        )

        # Should NOT have requires_clarification=True (placeholder indicator)
        assert result.requires_clarification is not True, "Handler should not be a placeholder"

    @pytest.mark.asyncio
    async def test_learn_pattern_missing_type(self, intent_service):
        """Test validation when pattern_type parameter is missing."""
        intent = Intent(
            original_message="learn from issues",
            category=IntentCategory.LEARNING,
            action="learn_pattern",
            confidence=0.95,
            context={
                "source": "github_issues",
                # Missing pattern_type
            },
        )

        floor_result = MagicMock(name="floor_result")
        intent_service._handle_unknown_intent = AsyncMock(return_value=floor_result)

        result = await intent_service._handle_learn_pattern(
            intent, workflow_id="test_wf", session_id="s-1"
        )

        # 2717 (Arch 01MA67KCNR): nothing writes pattern_type, so a missing type
        # hands the turn to the general reply instead of a dead-end line.
        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, "s-1", None)
        assert result is floor_result

    @pytest.mark.asyncio
    async def test_learn_pattern_floors_even_with_every_key_present(self, intent_service):
        """2580 group D: the pattern read is retired, so the handler hands the turn
        to the general reply whatever the context carries."""
        intent = Intent(
            original_message="learn from authentication issues",
            category=IntentCategory.LEARNING,
            action="learn_pattern",
            confidence=0.95,
            context={
                "pattern_type": "issue_similarity",
                "source": "github_issues",
                "query": "authentication",
                "min_occurrences": 2,
            },
        )

        floor_result = MagicMock(name="floor_result")
        intent_service._handle_unknown_intent = AsyncMock(return_value=floor_result)

        result = await intent_service._handle_learn_pattern(
            intent, workflow_id="test_wf", session_id="s-1", user_id="u-1"
        )

        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, "s-1", "u-1")
        assert result is floor_result
