"""Issue 2682, the gate half: an ask stopped at the availability gate on a cutover
account gets the line the list asks give that account.

Served 2026-12-17 (Web, beta): on one account in one minute, "what shipped this week?"
gave "Your GitHub connection isn't working anymore. …" and "show me my open pull
requests" gave the cutover line. The gate (``is_available``) dropped the resolver's
``cutover`` detail, which the read kept since issue 2681, and the gate's helper built
its own sentence. Arch 12-17: one mapping for both. CXO 12-17: a gated read ask on a
cutover account gets the cutover line word for word; a stale account that is not a
cutover keeps the verb-tailed sentence; write gates are unchanged in this unit.

LAYER: the real router ``is_available`` and adapter ``_grant_headers_or_raise`` with the
credential resolver replaced, and the chat helper ``_github_gate_failed`` on what they
raise. No GitHub call, no model call.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.integrations.github.github_integration_router import GitHubIntegrationRouter
from services.integrations.github.read_failed import GitHubReadFailed, from_degradation
from services.intent.intent_service import _GITHUB_WRITE_GATE_ACTIONS, IntentService
from services.mcp.consumer.connector import DegradationReason, DegradationResponse
from services.mcp.consumer.github_adapter import (
    GITHUB_CLOSE_STALE_REPLY,
    GITHUB_CUTOVER_STALE_REPLY,
    GITHUB_REOPEN_STALE_REPLY,
    GitHubMCPSpatialAdapter,
)
from services.mcp.consumer.github_app_grant import REASON_CUTOVER

READ_GATES = [
    ("shipped_this_week", "show you what shipped"),
    ("stale_prs", "list your stale PRs"),
    ("list_prs", "list your pull requests"),
    ("review_issue", "show you that issue's details"),
]
WRITE_GATES = [
    ("close_issue", "close that issue"),
    ("reopen_issue", "reopen that issue"),
    ("comment_issue", "comment on that issue"),
    ("create_issue", "create that issue"),
    ("update_issue", "update that issue"),
]


def _degrade(reason, detail=None):
    return DegradationResponse(reason=reason, user_message="short phrase", detail=detail)


@pytest.fixture
def intent_service():
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            return IntentService()


async def _gate_failure(degradation):
    router = GitHubIntegrationRouter()
    router._user_id = "u-1"
    router.mcp_adapter = MagicMock()
    router.mcp_adapter.resolve_credential = AsyncMock(return_value=degradation)
    with pytest.raises(GitHubReadFailed) as caught:
        await router.is_available()
    return caught.value


async def _read_failure(degradation):
    adapter = GitHubMCPSpatialAdapter.__new__(GitHubMCPSpatialAdapter)
    adapter.resolve_credential = AsyncMock(return_value=degradation)
    with pytest.raises(GitHubReadFailed) as caught:
        await adapter._grant_headers_or_raise("u-1", repo="octo/seeded")
    return caught.value


# --- the one mapping ------------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_gate_keeps_cutover_when_the_resolver_says_cutover():
    failure = await _gate_failure(_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER))
    assert failure.reason is DegradationReason.STALE_TOKEN
    assert failure.detail == REASON_CUTOVER


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason, detail",
    [
        (DegradationReason.STALE_TOKEN, None),
        (DegradationReason.STALE_TOKEN, "http_401"),
        (DegradationReason.UNREACHABLE, None),
        (DegradationReason.UNREACHABLE, REASON_CUTOVER),
        (DegradationReason.MISCONFIGURED, "grant_missing"),
    ],
)
async def test_the_gate_keeps_the_reasons_own_name_otherwise(reason, detail):
    failure = await _gate_failure(_degrade(reason, detail))
    assert failure.reason is reason
    assert failure.detail == reason.value


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason, detail",
    [
        (DegradationReason.STALE_TOKEN, REASON_CUTOVER),
        (DegradationReason.STALE_TOKEN, None),
        (DegradationReason.STALE_TOKEN, "http_401"),
        (DegradationReason.UNREACHABLE, None),
        (DegradationReason.MISCONFIGURED, "grant_missing"),
    ],
)
async def test_the_gate_and_the_read_describe_one_account_the_same_way(reason, detail):
    gate = await _gate_failure(_degrade(reason, detail))
    read = await _read_failure(_degrade(reason, detail))
    assert (gate.reason, gate.detail) == (read.reason, read.detail)
    assert gate.reconnect_line() == read.reconnect_line()


@pytest.mark.asyncio
async def test_not_connected_is_still_false_at_the_gate_and_no_credential_at_the_read():
    router = GitHubIntegrationRouter()
    router._user_id = "u-1"
    router.mcp_adapter = MagicMock()
    router.mcp_adapter.resolve_credential = AsyncMock(
        return_value=_degrade(DegradationReason.CONNECT_REQUIRED)
    )
    assert await router.is_available() is False
    read = await _read_failure(_degrade(DegradationReason.CONNECT_REQUIRED))
    assert read.reason is None and read.detail == "no_credential"


def test_from_degradation_carries_the_repo_only_when_given():
    degrade = _degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER)
    assert from_degradation(degrade).repo is None
    assert from_degradation(degrade, repo="octo/seeded").repo == "octo/seeded"


# --- the gate's line ------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("action, verb", READ_GATES)
async def test_a_gated_read_on_a_cutover_account_gets_the_cutover_line(
    intent_service, action, verb
):
    failure = await _gate_failure(_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER))
    result = intent_service._github_gate_failed(failure, action, verb)
    assert result.message == GITHUB_CUTOVER_STALE_REPLY
    assert result.success is False


@pytest.mark.asyncio
@pytest.mark.parametrize("action, verb", READ_GATES)
@pytest.mark.parametrize("detail", [None, "http_401", "refresh_rejected"])
async def test_a_gated_read_on_a_stale_account_keeps_the_verb_sentence(
    intent_service, action, verb, detail
):
    failure = await _gate_failure(_degrade(DegradationReason.STALE_TOKEN, detail))
    result = intent_service._github_gate_failed(failure, action, verb)
    assert result.message == (
        "Your GitHub connection isn't working anymore. Reconnect it in Settings → "
        f"Integrations, and I can {verb}."
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("action, verb", WRITE_GATES)
@pytest.mark.parametrize("detail", [None, "http_401"])
async def test_a_write_gate_on_a_stale_account_keeps_its_sentence(
    intent_service, action, verb, detail
):
    """Issue 2701 replaced this file's "write gates are unchanged on a cutover account"
    (CXO's 12-17 ruling for 2682 alone): a cutover account's write asks are pinned in
    test_write_gates_cutover_2701.py. What stays pinned here: a stale account that is
    not a cutover keeps the sentence each write gate had."""
    assert action in _GITHUB_WRITE_GATE_ACTIONS
    failure = await _gate_failure(_degrade(DegradationReason.STALE_TOKEN, detail))
    message = intent_service._github_gate_failed(failure, action, verb).message
    expected = {
        "close_issue": GITHUB_CLOSE_STALE_REPLY,
        "reopen_issue": GITHUB_REOPEN_STALE_REPLY,
    }.get(action) or (
        "Your GitHub connection isn't working anymore. Reconnect it in Settings → "
        f"Integrations, and I can {verb}."
    )
    assert message.startswith(expected)
    assert GITHUB_CUTOVER_STALE_REPLY not in message


@pytest.mark.asyncio
@pytest.mark.parametrize("action, verb", READ_GATES)
async def test_a_gate_that_failed_for_another_reason_keeps_its_sentence(
    intent_service, action, verb
):
    failure = await _gate_failure(_degrade(DegradationReason.UNREACHABLE, REASON_CUTOVER))
    message = intent_service._github_gate_failed(failure, action, verb).message
    assert message == (
        f"I couldn't check your GitHub connection just now, so I can't {verb} yet. "
        "Try again in a moment; if it keeps failing, tell us."
    )


@pytest.mark.asyncio
async def test_the_shipped_ask_on_a_cutover_account_gets_the_cutover_line(intent_service):
    """Through the handler: the reply Web read on beta, now the list asks' line."""
    from services.domain.models import Intent
    from services.shared_types import IntentCategory

    intent = Intent(
        category=IntentCategory.QUERY,
        action="shipped_this_week",
        confidence=0.9,
        original_message="what shipped this week?",
    )
    intent.context = {"user_id": "u-1"}
    adapter = MagicMock()
    adapter.resolve_credential = AsyncMock(
        return_value=_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER)
    )
    real = GitHubIntegrationRouter

    def _router(*a, **k):
        router = real.__new__(real)
        router._user_id = "u-1"
        router.mcp_adapter = adapter
        router.initialize = AsyncMock()
        return router

    with patch(
        "services.integrations.github.github_integration_router.GitHubIntegrationRouter",
        side_effect=_router,
    ):
        result = await intent_service._handle_shipped_this_week(intent, "wf")
    assert result.message == GITHUB_CUTOVER_STALE_REPLY
