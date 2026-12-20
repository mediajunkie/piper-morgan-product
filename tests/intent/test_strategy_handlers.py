"""
Tests for STRATEGY category handlers in IntentService.

These tests cover strategic planning handlers that PLAN future actions
(as opposed to ANALYSIS handlers that understand past/present, or SYNTHESIS
handlers that create new content).

Test Coverage:
- _handle_strategic_planning and _handle_prioritization: since 2717 and 2580 group D
  (2026-12-19) each hands the turn to the general reply. The plan building, the
  scoring and their validation were retired with their tests.

Created: 2025-10-11 (Phase 4 - CORE-CRAFT-GAP)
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
    mock_workflow.id = "test-workflow-strategy"
    mock_engine.create_workflow_from_intent.return_value = mock_workflow

    return mock_engine


@pytest.fixture
def intent_service(mock_orchestration_engine):
    """Create IntentService instance for testing."""
    return IntentService()


class TestHandleStrategicPlanning:
    """Test suite for STRATEGY category - strategic planning handler."""

    # =========================================================================
    # HANDLER EXISTENCE AND VALIDATION TESTS
    # =========================================================================

    def test_strategic_planning_handler_exists(self, intent_service):
        """Test that _handle_strategic_planning handler exists and is callable."""
        assert hasattr(intent_service, "_handle_strategic_planning")
        assert callable(intent_service._handle_strategic_planning)

    @pytest.mark.asyncio
    async def test_strategic_planning_missing_planning_type(self, intent_service):
        """Test validation when planning_type parameter is missing."""
        intent = Intent(
            original_message="create a plan",
            category=IntentCategory.STRATEGY,
            action="strategic_planning",
            confidence=0.95,
            context={
                "goal": "Complete authentication features",
                # Missing planning_type
            },
        )

        floor_result = MagicMock(name="floor_result")
        intent_service._handle_unknown_intent = AsyncMock(return_value=floor_result)

        result = await intent_service._handle_strategic_planning(
            intent, workflow_id="test_wf", session_id="s-1"
        )

        # 2717 (Arch 01MA67KCNR): nothing writes planning_type, so a missing type
        # hands the turn to the general reply instead of a dead-end line.
        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, "s-1", None)
        assert result is floor_result

    @pytest.mark.asyncio
    async def test_strategic_planning_floors_even_with_every_key_present(self, intent_service):
        """2580 group D: the in-request plan building is retired, so the handler hands
        the turn to the general reply whatever the context carries."""
        intent = Intent(
            original_message="plan the next sprint",
            category=IntentCategory.STRATEGY,
            action="strategic_planning",
            confidence=0.95,
            context={
                "planning_type": "sprint",
                "goal": "Ship the onboarding flow",
                "timeframe": "2 weeks",
            },
        )

        floor_result = MagicMock(name="floor_result")
        intent_service._handle_unknown_intent = AsyncMock(return_value=floor_result)

        result = await intent_service._handle_strategic_planning(
            intent, workflow_id="test_wf", session_id="s-1", user_id="u-1"
        )

        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, "s-1", "u-1")
        assert result is floor_result


class TestHandlePrioritization:
    """Test suite for STRATEGY category - prioritization handler."""

    # =========================================================================
    # HANDLER EXISTENCE AND VALIDATION TESTS
    # =========================================================================

    def test_prioritization_handler_exists(self, intent_service):
        """Test that _handle_prioritization handler exists and is callable."""
        assert hasattr(intent_service, "_handle_prioritization")
        assert callable(intent_service._handle_prioritization)

    @pytest.mark.asyncio
    async def test_prioritization_missing_type(self, intent_service):
        """Test validation when prioritization_type parameter is missing."""
        intent = Intent(
            original_message="prioritize these items",
            category=IntentCategory.STRATEGY,
            action="prioritization",
            confidence=0.95,
            context={
                "items": ["Item 1", "Item 2"],
                # Missing prioritization_type
            },
        )

        floor_result = MagicMock(name="floor_result")
        intent_service._handle_unknown_intent = AsyncMock(return_value=floor_result)

        result = await intent_service._handle_prioritization(
            intent, workflow_id="test_wf", session_id="s-1"
        )

        # 2717 (Arch 01MA67KCNR): nothing writes prioritization_type, so a missing
        # type hands the turn to the general reply instead of a dead-end line.
        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, "s-1", None)
        assert result is floor_result

    @pytest.mark.asyncio
    async def test_prioritization_floors_even_with_every_key_present(self, intent_service):
        """2580 group D: the in-request scoring is retired, so the handler hands the
        turn to the general reply whatever the context carries."""
        intent = Intent(
            original_message="prioritize these issues",
            category=IntentCategory.STRATEGY,
            action="prioritization",
            confidence=0.95,
            context={
                "prioritization_type": "issues",
                "items": [{"title": "Fix login", "impact": 8, "urgency": 9, "effort": 3}],
            },
        )

        floor_result = MagicMock(name="floor_result")
        intent_service._handle_unknown_intent = AsyncMock(return_value=floor_result)

        result = await intent_service._handle_prioritization(
            intent, workflow_id="test_wf", session_id="s-1", user_id="u-1"
        )

        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, "s-1", "u-1")
        assert result is floor_result
