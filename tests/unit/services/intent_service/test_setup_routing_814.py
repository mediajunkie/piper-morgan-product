"""
Tests for Issue #814: Explicit setup requests should trigger interactive onboarding.

Verifies:
- "Help me set up a project" with 0 projects → starts interactive onboarding
- "Help me set up a project" with N>0 projects → state-aware response (Option C)
- "Help me get started" routes to GUIDANCE, not DISCOVERY
- Integration setup includes continuity language (Option B)
- Formality-aware response variants
- Greeting-triggered onboarding still works (regression)
"""

import re
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.intent_service.canonical_handlers import CanonicalHandlers
from services.shared_types import IntentCategory as IntentCategoryEnum


@pytest.fixture
def canonical_handlers():
    """Fixture to create CanonicalHandlers instance."""
    return CanonicalHandlers()


def _make_intent(message: str):
    """Create an Intent-like object for testing."""
    from services.domain.models import Intent

    return Intent(
        category=IntentCategoryEnum.GUIDANCE,
        action="get_contextual_guidance",
        confidence=1.0,
        context={"original_message": message},
        original_message=message,
    )


class TestProjectSetupZeroProjects:
    """Issue #814: When user has 0 projects, explicit setup triggers onboarding."""

    @pytest.mark.asyncio
    async def test_zero_projects_returns_guidance(self, canonical_handlers):
        """ADR-059: With 0 projects, returns static guidance (onboarding on ice)."""
        intent = _make_intent("help me set up a project")

        mock_user_context = MagicMock()
        mock_user_context.projects = []

        with patch(
            "services.intent_service.canonical_handlers.user_context_service.get_user_context",
            new_callable=AsyncMock,
            return_value=mock_user_context,
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        # ADR-059: Returns static guidance instead of launching onboarding
        assert result["intent"]["action"] == "provide_setup_guidance"

    @pytest.mark.asyncio
    async def test_no_user_id_falls_back_to_static(self, canonical_handlers):
        """Without user_id, falls back to static guidance."""
        intent = _make_intent("help me set up a project")

        result = await canonical_handlers._handle_project_setup_request(
            intent, "sess-1", user_id=None
        )

        assert result["intent"]["action"] == "provide_setup_guidance"
        assert "Settings" in result["message"] or "settings" in result["message"].lower()

    @pytest.mark.asyncio
    async def test_onboarding_failure_falls_back_to_static(self, canonical_handlers):
        """If onboarding start fails, falls back to static guidance."""
        intent = _make_intent("help me set up a project")

        mock_user_context = MagicMock()
        mock_user_context.projects = []

        with (
            patch(
                "services.intent_service.canonical_handlers.user_context_service.get_user_context",
                new_callable=AsyncMock,
                return_value=mock_user_context,
            ),
            patch(
                "services.conversation.conversation_handler._get_onboarding_components",
                side_effect=Exception("Onboarding unavailable"),
            ),
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        assert result["intent"]["action"] == "provide_setup_guidance"
        assert "onboarding_session" not in result


class TestProjectSetupExistingProjects:
    """Issue #814: When user has N>0 projects, return state-aware response (Option C)."""

    @pytest.mark.asyncio
    async def test_existing_projects_shows_count(self, canonical_handlers):
        """With existing projects, response acknowledges project count."""
        intent = _make_intent("set up my projects")

        mock_user_context = MagicMock()
        mock_user_context.projects = ["Alpha", "Beta", "Gamma"]

        with patch(
            "services.intent_service.canonical_handlers.user_context_service.get_user_context",
            new_callable=AsyncMock,
            return_value=mock_user_context,
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        assert "3 projects" in result["message"]
        assert result["intent"]["context"]["project_count"] == 3

    @pytest.mark.asyncio
    async def test_existing_projects_lists_names(self, canonical_handlers):
        """Response includes project names."""
        intent = _make_intent("set up my projects")

        mock_user_context = MagicMock()
        mock_user_context.projects = ["Alpha", "Beta"]

        with patch(
            "services.intent_service.canonical_handlers.user_context_service.get_user_context",
            new_callable=AsyncMock,
            return_value=mock_user_context,
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        assert "Alpha" in result["message"]
        assert "Beta" in result["message"]

    @pytest.mark.asyncio
    async def test_existing_projects_offers_add_or_review(self, canonical_handlers):
        """Response offers to add more or review existing."""
        intent = _make_intent("set up my projects")

        mock_user_context = MagicMock()
        mock_user_context.projects = ["Alpha"]

        with patch(
            "services.intent_service.canonical_handlers.user_context_service.get_user_context",
            new_callable=AsyncMock,
            return_value=mock_user_context,
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        msg = result["message"].lower()
        assert "add" in msg or "another" in msg
        assert "review" in msg or "existing" in msg
        # #2024: one yes/no question, armed verbatim (CXO copy).
        # #2035: armed on the #846 store ("write_offer"), not the #852 hint.
        assert result["write_offer"]["question"] == "Want to add another?"
        assert "offer_hint" not in result
        assert result["message"].rstrip().endswith("Want to add another?")

    @pytest.mark.asyncio
    async def test_existing_projects_does_not_start_onboarding(self, canonical_handlers):
        """N>0 projects should NOT trigger onboarding."""
        intent = _make_intent("set up my projects")

        mock_user_context = MagicMock()
        mock_user_context.projects = ["Alpha", "Beta"]

        with patch(
            "services.intent_service.canonical_handlers.user_context_service.get_user_context",
            new_callable=AsyncMock,
            return_value=mock_user_context,
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        assert "onboarding_session" not in result
        assert result["intent"]["action"] == "provide_setup_guidance"

    @pytest.mark.asyncio
    async def test_long_project_list_is_rendered_in_full(self, canonical_handlers):
        """#1762 inverted this from ``assert "... and 2 more" in message``.

        The intro states ``project_count``; the list must match it. The render
        is the only per-turn record reaching next-turn context
        (``build_recent_history``, #1122), so the 6th and 7th PIPER.md
        projects were ones the assistant believed it had never been told
        about. GatherOutcome §5b.
        """
        intent = _make_intent("set up my projects")

        mock_user_context = MagicMock()
        mock_user_context.projects = [f"Project-{i}" for i in range(7)]

        with patch(
            "services.intent_service.canonical_handlers.user_context_service.get_user_context",
            new_callable=AsyncMock,
            return_value=mock_user_context,
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        for i in range(7):
            assert f"Project-{i}" in result["message"]
        assert "more" not in result["message"]


class TestProjectSetupFormality:
    """Issue #814 + #838: Formality-aware responses."""

    @pytest.mark.asyncio
    async def test_high_default_warmth_keeps_the_one_wording_2906(self, canonical_handlers):
        """Was: warm formality uses casual language. 2906 deleted that variant."""
        intent = _make_intent("set up my projects")

        mock_user_context = MagicMock()
        mock_user_context.projects = ["Alpha"]

        with (
            patch(
                "services.intent_service.canonical_handlers.user_context_service.get_user_context",
                new_callable=AsyncMock,
                return_value=mock_user_context,
            ),
            patch(
                "services.personality.formality.DEFAULT_WARMTH",
                0.8,
            ),
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        # Issue 2906: one wording for everyone; the patched default warmth changes nothing.
        assert "You have 1 project in your portfolio" in result["message"]
        assert "You've already got" not in result["message"]
        assert "You currently have" not in result["message"]

    @pytest.mark.asyncio
    async def test_low_default_warmth_keeps_the_one_wording_2906(self, canonical_handlers):
        """Was: professional formality uses formal language. 2906 deleted that variant."""
        intent = _make_intent("set up my projects")

        mock_user_context = MagicMock()
        mock_user_context.projects = ["Alpha"]

        with (
            patch(
                "services.intent_service.canonical_handlers.user_context_service.get_user_context",
                new_callable=AsyncMock,
                return_value=mock_user_context,
            ),
            patch(
                "services.personality.formality.DEFAULT_WARMTH",
                0.2,
            ),
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        # Issue 2906: one wording for everyone; the patched default warmth changes nothing.
        assert "You have 1 project in your portfolio" in result["message"]
        assert "You've already got" not in result["message"]
        assert "You currently have" not in result["message"]

    @pytest.mark.asyncio
    async def test_balanced_formality_uses_neutral_language(self, canonical_handlers):
        """Balanced formality uses neutral language."""
        intent = _make_intent("set up my projects")

        mock_user_context = MagicMock()
        mock_user_context.projects = ["Alpha"]

        with (
            patch(
                "services.intent_service.canonical_handlers.user_context_service.get_user_context",
                new_callable=AsyncMock,
                return_value=mock_user_context,
            ),
            patch(
                "services.personality.formality.DEFAULT_WARMTH",
                0.5,
            ),
        ):
            result = await canonical_handlers._handle_project_setup_request(
                intent, "sess-1", "user-1"
            )

        assert "You have" in result["message"]
        assert "in your portfolio" in result["message"]


class TestPatternCollisionFix:
    """Issue #814: Fix 'help me get started' routing collision."""

    def test_help_me_get_started_not_in_discovery_patterns(self):
        """'help me get started' should not be in DISCOVERY_PATTERNS."""
        from services.intent_service.pre_classifier import PreClassifier

        for pattern in PreClassifier.DISCOVERY_PATTERNS:
            assert "help me get started" not in pattern

    @pytest.mark.asyncio
    async def test_help_me_set_up_my_portfolio_matches_guidance_patterns(self, monkeypatch):
        """'help me set up my portfolio' used to match GUIDANCE_PATTERNS via
        the surviving \\bset up.*portfolio\\b literal.

        #1595 Phase 3, eighth deletion (2026-10-02): the original fixture
        here ('help me get started', matching \\bget started\\b) was
        tombstoned — 18 of GUIDANCE_PATTERNS' 21 literals were deleted,
        \\bget started\\b among them (the gate's own frozen N=5 surface-2
        probe showed the LLM classifier still landing that phrase's row,
        'how do I get started?', in the GUIDANCE category 10/10 samples, so
        the pattern was never load-bearing for it — see
        scripts/inversion_phase3_deleted_patterns.json's GUIDANCE_PATTERNS
        entry). The fixture moved to one of the 3 literals that SURVIVED
        that deletion.

        #1595 Phase 3, rule-10-licensed FULL deletion (2026-10-09): those 3
        survivors (including \\bset up.*portfolio\\b, which this phrase
        matched) are now tombstoned too — GUIDANCE_PATTERNS is `[]`. This
        test's actual job — proving an onboarding-setup phrasing still
        reaches get_contextual_guidance, not just that one specific literal
        — is unchanged; converted to the decline+inversion-routes idiom
        (stubbed router, no LLM): surface 1 declines, the Inversion router
        routes to get_contextual_guidance under the live read_canonical
        set."""
        from services.intent_service.pre_classifier import PreClassifier
        from services.shared_types import IntentCategory
        from tests.unit.services.intent_service._inversion_pin_helper import (
            assert_inversion_routes,
        )

        test_message = "help me set up my portfolio"
        intent = PreClassifier.pre_classify(test_message)
        assert intent is None or intent.category != IntentCategory.GUIDANCE, (
            f"GUIDANCE_PATTERNS is deleted — surface 1 should not claim "
            f"{test_message!r} as GUIDANCE (got {intent!r})"
        )
        await assert_inversion_routes(
            monkeypatch,
            test_message,
            live_categories="read_canonical",
            expected_action="get_contextual_guidance",
        )

    def test_what_can_you_do_still_routes_to_discovery(self):
        """Regression: a capability/help query still routes to DISCOVERY.

        #1595 Phase 3, ninth deletion (2026-10-03): the original fixture
        here ('what can you do', matching \\bwhat can you do\\b) was
        tombstoned — 19 of DISCOVERY_PATTERNS' 20 literals were deleted
        (confirmed: 0 of the 19 were unexercised by any claimed corpus row,
        and the LLM classifier reaches get_capabilities on every one of
        those rows anyway since get_capabilities is a LIVE op the router
        actually dispatches — see
        scripts/inversion_phase3_deleted_patterns.json's DISCOVERY_PATTERNS
        entry). This test's actual job — proving DISCOVERY_PATTERNS still
        fires on a capability/help phrasing — is unchanged; the fixture
        moves to the 1 literal that SURVIVED the deletion
        (\\bneed\\s*help\\b, load-bearing: the router declines with
        CLARIFY@0.6 and a frozen probe shows the LLM classifier missing
        get_capabilities 0/10 samples, so surface 1 is still the only live
        path for it)."""
        from services.intent_service.pre_classifier import PreClassifier

        test_message = "I need help understanding something"
        matches_discovery = any(
            re.search(p, test_message, re.IGNORECASE) for p in PreClassifier.DISCOVERY_PATTERNS
        )
        assert matches_discovery


class TestIntegrationSetupContinuity:
    """Issue #814: Integration setup response includes continuity language (Option B)."""

    @pytest.mark.asyncio
    async def test_integration_guidance_has_continuity(self, canonical_handlers):
        """Integration setup guidance includes connection-testing offer.
        (#1547: async + canonical status service.)"""
        from unittest.mock import AsyncMock, patch

        with patch(
            "services.integrations.integration_status_service." "IntegrationStatusService.get_all",
            new=AsyncMock(return_value={}),
        ):
            result = await canonical_handlers._format_integration_setup_guidance(
                user_id="test-user"
            )
        assert "test the connection" in result["message"].lower()


# #1886: TestGreetingOnboardingRegression (single test,
# test_greeting_offers_onboarding_for_zero_projects) deleted — it existed
# only to exercise ConversationHandler._check_portfolio_onboarding calling
# PortfolioOnboardingHandler.offer_onboarding, and both were Rule-0 deleted
# (zero production callers; _check_portfolio_onboarding's own only call site
# was already commented out under ADR-059). See #1886 session log.
