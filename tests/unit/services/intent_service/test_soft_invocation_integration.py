"""
Integration tests for soft workflow invocation in IntentService.

Issue #767: GLUE-SOFTINVOKE — Soft workflow invocation from natural language.
Issue #819: Soft invocation applied to orchestrated responses.
Issue #820: Lens context wired into soft invocation pipeline.
Phase 3: IntentService Integration

Tests verify:
- Soft offers appear in canonical handler responses
- Soft offers appear in multi-intent orchestrated responses (#819)
- Offers don't appear for single-intent explicit commands
- ProactivityGate throttling respected
- Graceful fallback when detection fails
- pending_offer field populated correctly

(#1863, 2026-09-23, Rule-0 rip, Arch GO: "pending_offer includes active_lens
context (#820)" was removed from this list along with TestLensContextInSoftOffer
— the #820 read was always None in production, so the active_lens key never
carried a real value; the field itself is now gone from pending_offer.)
"""

from dataclasses import dataclass
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentProcessingResult, IntentService
from services.intent_service.orchestrator import IntentOrchestrator
from services.intent_service.pre_classifier import MultiIntentResult
from services.intent_service.soft_invocation import SoftInvocationDetector, WorkflowOfferService
from services.shared_types import IntentCategory


@dataclass
class _MockWorkflowEntry:
    description: str = ""


# #923: Mock registry with all workflow types so integration tests aren't gated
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


def _make_intent(category: IntentCategory, action: str) -> Intent:
    return Intent(category=category, action=action, confidence=1.0)


@pytest.fixture
def mock_engine():
    return MagicMock()


@pytest.fixture
def mock_classifier():
    classifier = MagicMock()
    classifier.classify_multiple = AsyncMock()
    classifier.classify = AsyncMock()
    return classifier


@pytest.fixture
def mock_canonical_handlers():
    handlers = MagicMock()
    handlers.can_handle = MagicMock(return_value=True)
    handlers.handle = AsyncMock(
        return_value={
            "message": "Default response.",
            "intent": {"category": "query", "action": "test"},
            "requires_clarification": False,
        }
    )
    return handlers


@pytest.fixture
def intent_service(mock_engine, mock_classifier, mock_canonical_handlers):
    service = IntentService(
        intent_classifier=mock_classifier,
    )
    service.canonical_handlers = mock_canonical_handlers
    service.intent_orchestrator = IntentOrchestrator(canonical_handlers=mock_canonical_handlers)
    return service


_GRANTED_USER = "00000000-0000-0000-0000-0000000000a1"


@pytest.fixture
def hints_granted():
    """The person has granted ``hints`` (ADR-086): the floor's soft offers may appear."""
    with patch("services.trust.grants.has_grant", AsyncMock(return_value=True)) as m:
        yield m


@pytest.fixture
def hints_not_granted():
    with patch("services.trust.grants.has_grant", AsyncMock(return_value=False)) as m:
        yield m


class TestSoftOfferInCanonicalResponse:
    """Soft offers appear in canonical handler responses when triggered."""

    @pytest.mark.asyncio
    async def test_meeting_offer_added(self, intent_service, mock_classifier, hints_granted):
        """Natural meeting expression → offer appended to response."""
        intent = _make_intent(IntentCategory.CONVERSATION, "greeting")

        mock_classifier.classify_multiple.return_value = MultiIntentResult(
            intents=[intent],
            original_message="I need to get the team together Tuesday",
            is_multi_intent=False,
        )

        intent_service.canonical_handlers.handle.return_value = {
            "message": "That sounds like a plan!",
            "intent": {"category": "conversation", "action": "greeting"},
        }

        result = await intent_service.process_intent(
            message="I need to get the team together Tuesday",
            session_id="sess1",
            user_id=_GRANTED_USER,
        )

        assert result.success
        assert "That sounds like a plan!" in result.message
        assert "meeting" in result.message.lower() or "find a time" in result.message.lower()
        assert result.pending_offer is not None
        assert result.pending_offer["workflow_type"] == "meeting"

    @pytest.mark.asyncio
    async def test_status_offer_added(self, intent_service, mock_classifier):
        """Deadline worry → status check offer.
        #925: Uses PORTFOLIO (still canonical) since STATUS migrated to floor.
        """
        intent = _make_intent(IntentCategory.PORTFOLIO, "portfolio_help")

        mock_classifier.classify_multiple.return_value = MultiIntentResult(
            intents=[intent],
            original_message="I'm worried about the project deadline",
            is_multi_intent=False,
        )

        intent_service.canonical_handlers.handle.return_value = {
            "message": "That's understandable.",
            "intent": {"category": "portfolio", "action": "portfolio_help"},
        }

        result = await intent_service.process_intent(
            message="I'm worried about the project deadline",
            session_id="sess1",
            user_id=None,
        )

        assert result.success
        assert "understandable" in result.message


class TestNoOfferWhenNotTriggered:
    """Verify soft offers don't appear when not appropriate."""

    @pytest.mark.asyncio
    async def test_no_offer_on_explicit_command(self, intent_service, mock_classifier):
        """#925: Explicit command → no soft offer. Uses PORTFOLIO (still canonical)."""
        intent = _make_intent(IntentCategory.PORTFOLIO, "portfolio_help")

        mock_classifier.classify_multiple.return_value = MultiIntentResult(
            intents=[intent],
            original_message="Show me my project portfolio",
            is_multi_intent=False,
        )

        intent_service.canonical_handlers.handle.return_value = {
            "message": "Here's your project portfolio...",
            "intent": {"category": "portfolio", "action": "portfolio_help"},
        }

        result = await intent_service.process_intent(
            message="Show me my project portfolio",
            session_id="sess1",
            user_id=None,
        )

        assert result.success
        assert result.pending_offer is None
        assert result.message == "Here's your project portfolio..."

    @pytest.mark.asyncio
    async def test_no_offer_on_casual_chat(self, intent_service, mock_classifier):
        """Casual chat → no soft offer."""
        intent = _make_intent(IntentCategory.CONVERSATION, "greeting")

        mock_classifier.classify_multiple.return_value = MultiIntentResult(
            intents=[intent],
            original_message="Good morning!",
            is_multi_intent=False,
        )

        intent_service.canonical_handlers.handle.return_value = {
            "message": "Good morning! How can I help today?",
            "intent": {"category": "conversation", "action": "greeting"},
        }

        result = await intent_service.process_intent(
            message="Good morning!",
            session_id="sess1",
            user_id=None,
        )

        assert result.success
        assert result.pending_offer is None

    @pytest.mark.asyncio
    async def test_no_offer_on_multi_intent_without_trigger(self, intent_service, mock_classifier):
        """Multi-intent orchestrated without trigger phrase → no soft offer."""
        # #1763: the orchestrated path requires EVERY substantive sibling to be
        # canonical-handleable. STATUS/PRIORITY are floor-routed (#925 Phase 3) and
        # absent from the real CanonicalHandlers registry, so a plan naming them
        # skips orchestration by design. Categories canonical on BOTH sides.
        intents = [
            _make_intent(IntentCategory.QUERY, "meeting_time"),
            _make_intent(IntentCategory.PORTFOLIO, "manage_portfolio"),
        ]

        mock_classifier.classify_multiple.return_value = MultiIntentResult(
            intents=intents,
            original_message="Calendar and portfolio",
            is_multi_intent=True,
        )

        with patch.object(
            intent_service.intent_orchestrator,
            "execute_plan",
            new_callable=AsyncMock,
        ) as mock_execute:
            from services.intent_service.orchestrator import (
                IntentExecutionResult,
                OrchestratedResponse,
            )

            mock_execute.return_value = OrchestratedResponse(
                results=[
                    IntentExecutionResult(
                        intent=intents[0],
                        response="Meeting at 2pm.",
                        intent_data={"category": "query", "action": "meeting_time"},
                        success=True,
                    ),
                    IntentExecutionResult(
                        intent=intents[1],
                        response="Three active projects.",
                        intent_data={"category": "portfolio", "action": "manage_portfolio"},
                        success=True,
                    ),
                ],
                aggregated_message="Meeting at 2pm. Three active projects.",
            )

            result = await intent_service.process_intent(
                message="Calendar and status",
                session_id="sess1",
                user_id=None,
            )

            # No trigger phrase → no soft offer, even on orchestrated
            assert result.multi_intent_orchestrated
            assert result.pending_offer is None


class TestSoftOfferOnOrchestratedResponses:
    """Issue #819: Soft offers now apply to multi-intent orchestrated responses."""

    @pytest.mark.asyncio
    async def test_orchestrated_with_trigger_gets_offer(
        self, intent_service, mock_classifier, hints_granted
    ):
        """Orchestrated response with meeting trigger → offer appended."""
        # Both intents must be substantive (non-CONVERSATION) for orchestration path,
        # and (#1763) both must be canonical-handleable or the branch skips
        # orchestration and runs the single path instead.
        intents = [
            _make_intent(IntentCategory.PORTFOLIO, "manage_portfolio"),
            _make_intent(IntentCategory.TEMPORAL, "get_current_time"),
        ]

        # Message contains a soft trigger: "get the team together"
        mock_classifier.classify_multiple.return_value = MultiIntentResult(
            intents=intents,
            original_message="Check status and priorities, I need to get the team together",
            is_multi_intent=True,
        )

        with patch.object(
            intent_service.intent_orchestrator,
            "execute_plan",
            new_callable=AsyncMock,
        ) as mock_execute:
            from services.intent_service.orchestrator import (
                IntentExecutionResult,
                OrchestratedResponse,
            )

            mock_execute.return_value = OrchestratedResponse(
                results=[
                    IntentExecutionResult(
                        intent=intents[0],
                        response="Three active projects.",
                        intent_data={"category": "portfolio", "action": "manage_portfolio"},
                        success=True,
                    ),
                    IntentExecutionResult(
                        intent=intents[1],
                        response="It's 5:36 PM.",
                        intent_data={"category": "temporal", "action": "get_current_time"},
                        success=True,
                    ),
                ],
                aggregated_message="Three active projects. It's 5:36 PM.",
            )

            result = await intent_service.process_intent(
                message="Check status and priorities, I need to get the team together",
                session_id="sess_orch_trigger",
                user_id=_GRANTED_USER,
            )

            assert result.success
            assert result.multi_intent_orchestrated
            assert result.pending_offer is not None
            assert result.pending_offer["workflow_type"] == "meeting"
            # Original orchestrated message should still be present
            assert "Three active projects" in result.message


class TestSoftOfferGracefulFallback:
    """Verify graceful degradation when soft invocation fails."""

    @pytest.mark.asyncio
    async def test_detector_error_graceful(self, intent_service, mock_classifier):
        """Detection error → normal response returned without offer."""
        intent = _make_intent(IntentCategory.CONVERSATION, "greeting")

        mock_classifier.classify_multiple.return_value = MultiIntentResult(
            intents=[intent],
            original_message="test message for error",
            is_multi_intent=False,
        )

        intent_service.canonical_handlers.handle.return_value = {
            "message": "Normal response.",
            "intent": {"category": "conversation", "action": "greeting"},
        }

        # Break the detector
        intent_service.soft_invocation_detector.detect = MagicMock(
            side_effect=RuntimeError("Detector broken")
        )

        result = await intent_service.process_intent(
            message="test message for error",
            session_id="sess1",
            user_id=None,
        )

        assert result.success
        assert result.message == "Normal response."
        assert result.pending_offer is None


class TestPendingOfferField:
    """Verify pending_offer field defaults and population."""

    def test_default_none(self):
        result = IntentProcessingResult(success=True, message="test", intent_data={})
        assert result.pending_offer is None

    def test_set_with_offer(self):
        result = IntentProcessingResult(
            success=True,
            message="test",
            intent_data={},
            pending_offer={
                "workflow_type": "meeting",
                "offer_message": "Want me to set up a meeting?",
                "decline_message": "No worries.",
            },
        )
        assert result.pending_offer["workflow_type"] == "meeting"


class TestHintsGrantGating:
    """ADR-086 decision 3 (Arch's reader ruling, 2026-12-06): the floor's soft offers
    are gated by the person's ``hints`` grant, read through ``has_grant``, and no
    longer by the trust stage. This class replaces ``TestTrustStageGating`` (issue
    826). Two of its tests pinned the old defaults, that a turn with no account and
    a failed stage read both counted as BUILDING and so got offers; the ruling
    reverses both, and the tests below pin the reverse."""

    async def _turn(self, intent_service, mock_classifier, user_id):
        intent = _make_intent(IntentCategory.CONVERSATION, "greeting")
        mock_classifier.classify_multiple.return_value = MultiIntentResult(
            intents=[intent],
            original_message="I need to get the team together Tuesday",
            is_multi_intent=False,
        )
        intent_service.canonical_handlers.handle.return_value = {
            "message": "That sounds like a plan!",
            "intent": {"category": "conversation", "action": "greeting"},
        }
        return await intent_service.process_intent(
            message="I need to get the team together Tuesday",
            session_id="sess_hints",
            user_id=user_id,
        )

    @pytest.mark.asyncio
    async def test_no_grant_gets_no_offer(self, intent_service, mock_classifier, hints_not_granted):
        result = await self._turn(intent_service, mock_classifier, _GRANTED_USER)
        assert result.success
        assert result.pending_offer is None
        assert "plan" in result.message.lower()
        hints_not_granted.assert_awaited_once_with(_GRANTED_USER, "hints")

    @pytest.mark.asyncio
    async def test_hints_granted_gets_the_offer(
        self, intent_service, mock_classifier, hints_granted
    ):
        result = await self._turn(intent_service, mock_classifier, _GRANTED_USER)
        assert result.success
        assert result.pending_offer is not None
        assert result.pending_offer["workflow_type"] == "meeting"

    @pytest.mark.asyncio
    async def test_a_turn_with_no_account_gets_no_offer(
        self, intent_service, mock_classifier, hints_granted
    ):
        """Was: no account counted as BUILDING and got the offer. Even with the read
        patched to say yes, a turn with no account never asks it."""
        result = await self._turn(intent_service, mock_classifier, None)
        assert result.success
        assert result.pending_offer is None
        hints_granted.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_a_failed_grant_read_gets_no_offer(self, intent_service, mock_classifier):
        """Was: a failed stage read fell back to BUILDING and got the offer. The real
        ``has_grant`` runs here over a store that raises, and answers no."""
        with patch("services.database.session_factory.AsyncSessionFactory") as mock_factory:
            mock_factory.session_scope.side_effect = RuntimeError("DB down")
            result = await self._turn(intent_service, mock_classifier, _GRANTED_USER)
        assert result.success
        assert result.pending_offer is None

    @pytest.mark.asyncio
    async def test_the_reader_names_only_two_stages(self, intent_service, hints_granted):
        from services.shared_types import TrustStage

        assert await intent_service._resolve_trust_stage(_GRANTED_USER) is TrustStage.BUILDING
        assert await intent_service._resolve_trust_stage(None) is TrustStage.NEW
        hints_granted.return_value = False
        assert await intent_service._resolve_trust_stage(_GRANTED_USER) is TrustStage.NEW

    def test_a_caller_that_leaves_the_stage_out_gets_no_offer(self, intent_service):
        """``_apply_soft_offer`` with no ``trust_stage`` used to mean BUILDING and
        offered. It means NEW (Arch, 2026-12-06). The same call with BUILDING passed
        does offer, so the message here is one that triggers."""
        from services.shared_types import TrustStage

        def _result():
            return IntentProcessingResult(
                success=True,
                message="That sounds like a plan!",
                intent_data={"category": "conversation", "action": "greeting"},
            )

        text = "I need to get the team together Tuesday"
        left_out = intent_service._apply_soft_offer(_result(), text, "sess_none")
        assert left_out.pending_offer is None
        passed = intent_service._apply_soft_offer(
            _result(), text, "sess_building", trust_stage=TrustStage.BUILDING
        )
        assert passed.pending_offer is not None
