"""
Tests for STRATEGY category handlers in IntentService.

These tests cover strategic planning handlers that PLAN future actions
(as opposed to ANALYSIS handlers that understand past/present, or SYNTHESIS
handlers that create new content).

Test Coverage:
- _handle_strategic_planning (Phase 4)
  - sprint planning
  - feature roadmap planning
  - issue resolution planning
  - validation and error handling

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

        result = await intent_service._handle_strategic_planning(intent, workflow_id="test_wf")

        # 2717 (Arch 01MA67KCNR): nothing writes planning_type, so a missing type
        # hands the turn to the general reply instead of a dead-end line.
        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, None, None)
        assert result is floor_result

    @pytest.mark.asyncio
    async def test_strategic_planning_missing_goal(self, intent_service):
        """Test validation when goal parameter is missing."""
        intent = Intent(
            original_message="create a sprint plan",
            category=IntentCategory.STRATEGY,
            action="strategic_planning",
            confidence=0.95,
            context={
                "planning_type": "sprint",
                # Missing goal
            },
        )

        result = await intent_service._handle_strategic_planning(intent, workflow_id="test_wf")

        # Should fail validation
        assert result.success is False
        assert result.requires_clarification is True
        assert result.clarification_type == "goal_required"
        assert "goal" in result.message.lower()

    @pytest.mark.asyncio
    async def test_strategic_planning_unknown_planning_type(self, intent_service):
        """Test validation when planning_type is not supported."""
        intent = Intent(
            original_message="create invalid plan",
            category=IntentCategory.STRATEGY,
            action="strategic_planning",
            confidence=0.95,
            context={
                "planning_type": "invalid_type",
                "goal": "Do something",
            },
        )

        result = await intent_service._handle_strategic_planning(intent, workflow_id="test_wf")

        # Should fail validation
        assert result.success is False
        assert result.requires_clarification is True
        assert result.clarification_type == "unsupported_planning_type"
        assert "unsupported" in result.message.lower() or "not supported" in result.message.lower()
        assert (
            "planning type" in result.message.lower() or "planning_type" in result.message.lower()
        )
        # Should list supported types
        assert "sprint" in result.message.lower()

    # =========================================================================
    # SUCCESS TESTS - SPRINT PLANNING
    # =========================================================================

    @pytest.mark.asyncio
    async def test_strategic_planning_sprint_success(self, intent_service):
        """Test successful sprint plan generation."""
        intent = Intent(
            original_message="create a sprint plan for authentication work",
            category=IntentCategory.STRATEGY,
            action="strategic_planning",
            confidence=0.95,
            context={
                "planning_type": "sprint",
                "goal": "Complete OAuth integration and user authentication",
                "timeframe": "2_weeks",
                "context": "Team of 3 developers, includes testing and deployment",
            },
        )

        result = await intent_service._handle_strategic_planning(intent, workflow_id="test_wf")

        # Should succeed
        assert result.success is True
        assert result.requires_clarification is False

        # Should contain plan in intent_data
        assert "plan" in result.intent_data
        plan = result.intent_data["plan"]

        # Verify plan structure
        assert "goal" in plan
        assert plan["goal"] == "Complete OAuth integration and user authentication"
        assert "duration" in plan or "timeframe" in plan
        assert "phases" in plan

        # Verify phases exist and have content
        assert len(plan["phases"]) > 0
        first_phase = plan["phases"][0]
        assert "phase" in first_phase
        assert "name" in first_phase
        assert "tasks" in first_phase
        assert len(first_phase["tasks"]) > 0

        # Verify tasks have structure
        first_task = first_phase["tasks"][0]
        assert "task" in first_task
        assert "priority" in first_task

        # Verify success criteria
        assert "success_criteria" in plan
        assert len(plan["success_criteria"]) > 0

        # Should have recommendations
        assert "recommendations" in result.intent_data
        assert len(result.intent_data["recommendations"]) > 0

        # Verify metadata
        assert result.intent_data["planning_type"] == "sprint"
        assert result.intent_data["goal"] == "Complete OAuth integration and user authentication"
        assert result.intent_data["timeframe"] == "2_weeks"

        # Should mention planning in message
        assert "plan" in result.message.lower() or "sprint" in result.message.lower()

    @pytest.mark.asyncio
    async def test_strategic_planning_sprint_no_placeholder(self, intent_service):
        """Test that sprint plans do not contain placeholder messages."""
        intent = Intent(
            original_message="create sprint plan",
            category=IntentCategory.STRATEGY,
            action="strategic_planning",
            confidence=0.95,
            context={
                "planning_type": "sprint",
                "goal": "Build user dashboard",
                "timeframe": "2_weeks",
            },
        )

        result = await intent_service._handle_strategic_planning(intent, workflow_id="test_wf")

        # If successful, should not contain placeholder messages
        if result.success:
            plan_str = str(result.intent_data.get("plan", ""))
            message = result.message.lower()

            # Should NOT contain these phrases
            assert "implementation in progress" not in message
            assert "implementation in progress" not in plan_str.lower()
            assert "placeholder" not in message
            assert "placeholder" not in plan_str.lower()
            assert "handler is ready" not in message
            assert "handler ready" not in message
            assert "planning ready" not in message

            # Success means requires_clarification should be False
            assert result.requires_clarification is False

    # =========================================================================
    # SUCCESS TESTS - FEATURE ROADMAP
    # =========================================================================

    @pytest.mark.asyncio
    async def test_strategic_planning_feature_roadmap_success(self, intent_service):
        """Test successful feature roadmap generation."""
        intent = Intent(
            original_message="plan a feature rollout",
            category=IntentCategory.STRATEGY,
            action="strategic_planning",
            confidence=0.95,
            context={
                "planning_type": "feature_roadmap",
                "goal": "Build comprehensive analytics dashboard",
                "timeframe": "3_months",
                "context": "Need user research before starting, deploy incrementally",
            },
        )

        result = await intent_service._handle_strategic_planning(intent, workflow_id="test_wf")

        # Should succeed
        assert result.success is True
        assert result.requires_clarification is False

        # Should contain plan
        assert "plan" in result.intent_data
        plan = result.intent_data["plan"]

        # Verify roadmap structure
        assert "goal" in plan
        assert "phases" in plan
        assert len(plan["phases"]) >= 2  # At least 2 phases for feature roadmap

        # Feature roadmaps should have milestones
        assert "milestones" in plan or len(plan["phases"]) > 2

        # Should have recommendations
        assert "recommendations" in result.intent_data
        assert len(result.intent_data["recommendations"]) > 0

        # Verify metadata
        assert result.intent_data["planning_type"] == "feature_roadmap"

    # =========================================================================
    # SUCCESS TESTS - ISSUE RESOLUTION
    # =========================================================================

    @pytest.mark.asyncio
    async def test_strategic_planning_issue_resolution_success(self, intent_service):
        """Test successful issue resolution plan generation."""
        intent = Intent(
            original_message="plan how to resolve database timeout issue",
            category=IntentCategory.STRATEGY,
            action="strategic_planning",
            confidence=0.95,
            context={
                "planning_type": "issue_resolution",
                "goal": "Database queries timing out during peak load",
                "context": "Affects 10% of users, happens 2-3 PM daily, query times >30s",
            },
        )

        result = await intent_service._handle_strategic_planning(intent, workflow_id="test_wf")

        # Should succeed
        assert result.success is True
        assert result.requires_clarification is False

        # Should contain plan
        assert "plan" in result.intent_data
        plan = result.intent_data["plan"]

        # Verify resolution plan structure
        assert "goal" in plan
        assert "phases" in plan
        assert len(plan["phases"]) > 0

        # Issue resolution should have investigation/analysis phases
        phase_names = [p["name"].lower() for p in plan["phases"]]
        # Should contain words related to investigation/analysis/solution
        all_phase_text = " ".join(phase_names)
        assert any(
            word in all_phase_text
            for word in ["investigation", "analysis", "solution", "implement", "verify"]
        )

        # Should have success criteria
        assert "success_criteria" in plan
        assert len(plan["success_criteria"]) > 0

        # Should have recommendations
        assert "recommendations" in result.intent_data

        # Verify metadata
        assert result.intent_data["planning_type"] == "issue_resolution"

    # =========================================================================
    # MULTIPLE PLANNING TYPES TEST
    # =========================================================================

    @pytest.mark.asyncio
    async def test_strategic_planning_all_types(self, intent_service):
        """Test that all planning types work correctly."""
        planning_configs = [
            {
                "planning_type": "sprint",
                "goal": "Complete authentication features",
                "timeframe": "2_weeks",
            },
            {
                "planning_type": "feature_roadmap",
                "goal": "Build analytics dashboard",
                "timeframe": "3_months",
            },
            {
                "planning_type": "issue_resolution",
                "goal": "Fix memory leak in worker process",
                "context": "Causing crashes every 6 hours",
            },
        ]

        for config in planning_configs:
            intent = Intent(
                original_message=f"create {config['planning_type']} plan",
                category=IntentCategory.STRATEGY,
                action="strategic_planning",
                confidence=0.95,
                context=config,
            )

            result = await intent_service._handle_strategic_planning(intent, workflow_id="test_wf")

            # Each type should succeed
            assert result.success is True, f"Failed for {config['planning_type']}"
            assert result.requires_clarification is False

            # Each should have a plan
            assert "plan" in result.intent_data
            assert "phases" in result.intent_data["plan"]
            assert len(result.intent_data["plan"]["phases"]) > 0

            # Each should have recommendations
            assert "recommendations" in result.intent_data
            assert len(result.intent_data["recommendations"]) > 0

            # Verify planning type in metadata
            assert result.intent_data["planning_type"] == config["planning_type"]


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

        result = await intent_service._handle_prioritization(intent, workflow_id="test_wf")

        # 2717 (Arch 01MA67KCNR): nothing writes prioritization_type, so a missing
        # type hands the turn to the general reply instead of a dead-end line.
        intent_service._handle_unknown_intent.assert_awaited_once_with(intent, None, None, None)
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
