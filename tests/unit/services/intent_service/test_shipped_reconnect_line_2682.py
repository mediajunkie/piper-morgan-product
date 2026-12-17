"""Issue 2682: "what shipped this week" on a stale GitHub grant gets the reconnect line.

After issue 2681 the six list asks gave the reconnect line when the connection needed
setting up again, and this handler still gave "I couldn't read ... with this account's
GitHub connection, so there's nothing to report yet." with no next step. CXO: the same
connection state gets the same reply on every GitHub ask. No new words: the line is the
one ``GitHubReadFailed.reconnect_line`` already gives.

LAYER: the chat handler ``_handle_shipped_this_week`` with the GitHub router replaced.
No GitHub call, no model call.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.domain.models import Intent
from services.integrations.github.read_failed import GitHubReadFailed
from services.intent.intent_service import IntentService
from services.mcp.consumer.connector import DegradationReason
from services.mcp.consumer.github_adapter import (
    GITHUB_CUTOVER_STALE_REPLY,
    GITHUB_STALE_TOKEN_REPLY,
)
from services.mcp.consumer.github_app_grant import REASON_CUTOVER
from services.shared_types import IntentCategory

ROUTER = "services.integrations.github.github_integration_router.GitHubIntegrationRouter"
GENERIC = (
    "I couldn't read octo/seeded with this account's GitHub connection, "
    "so there's nothing to report yet."
)
NOT_CONNECTED = (
    "GitHub isn't connected yet. Connect it in Settings → Integrations, "
    "and I can show you what shipped."
)


@pytest.fixture
def intent_service():
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            return IntentService()


async def _reply(intent_service, failure):
    intent = Intent(
        category=IntentCategory.QUERY,
        action="shipped_this_week",
        confidence=0.9,
        original_message="what shipped this week?",
    )
    intent.context = {"user_id": "u-1"}
    with patch(ROUTER) as MockRouter:
        router = MagicMock()
        router.initialize = AsyncMock()
        router.is_available = AsyncMock(return_value=True)
        router.get_closed_issues = AsyncMock(side_effect=failure)
        MockRouter.return_value = router
        return await intent_service._handle_shipped_this_week(intent, "wf")


@pytest.mark.asyncio
@pytest.mark.parametrize("detail", [None, "stale_token", "http_401", "refresh_rejected"])
async def test_a_stale_grant_gets_the_stale_line(intent_service, detail):
    result = await _reply(
        intent_service,
        GitHubReadFailed("x", DegradationReason.STALE_TOKEN, repo="octo/seeded", detail=detail),
    )
    assert result.message == GITHUB_STALE_TOKEN_REPLY
    assert result.success is False
    assert result.intent_data["read_failed"]


@pytest.mark.asyncio
async def test_a_cutover_grant_gets_the_cutover_line(intent_service):
    result = await _reply(
        intent_service,
        GitHubReadFailed(
            "x", DegradationReason.STALE_TOKEN, repo="octo/seeded", detail=REASON_CUTOVER
        ),
    )
    assert result.message == GITHUB_CUTOVER_STALE_REPLY
    assert result.success is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason",
    [
        DegradationReason.UNREACHABLE,
        DegradationReason.RESOURCE_NOT_FOUND,
        DegradationReason.MISCONFIGURED,
    ],
)
async def test_a_read_that_failed_for_another_reason_keeps_its_sentence(intent_service, reason):
    result = await _reply(
        intent_service, GitHubReadFailed("x", reason, repo="octo/seeded", detail="no_response")
    )
    assert result.message == GENERIC


@pytest.mark.asyncio
async def test_never_connected_keeps_the_not_connected_line(intent_service):
    result = await _reply(
        intent_service, GitHubReadFailed("x", None, repo=None, detail="no_credential")
    )
    assert result.message == NOT_CONNECTED
