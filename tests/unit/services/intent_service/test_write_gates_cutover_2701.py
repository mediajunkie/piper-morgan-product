"""Issue 2701: on a cutover account the write asks give the cutover line too, and
create checks the connection before it drafts.

CXO 12-17 (the issue's ruling): on a cutover account each write ask at the gate gives
the cutover line word for word, with no verb tail; create keeps "Nothing was added." and
the to-do hint after it; a stale account that is not a cutover keeps today's sentences.
Arch 12-17: one predicate, ``is_cutover``, shared by the mapping, the availability gate's
line and the close/reopen gate's line, so gate 1 (before any question) and gate 2 (after
the yes) agree because they share it. Create: a connection KNOWN to need reconnecting is
answered before the draft; a check that breaks and a never-connected account still draft.

LAYER: the real router gate, the real close/reopen line and the real create handler with
the credential resolver replaced. No GitHub call, no model call.
"""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from services.domain.models import Intent
from services.integrations.github.github_integration_router import GitHubIntegrationRouter
from services.integrations.github.read_failed import (
    GitHubReadFailed,
    from_degradation,
    is_cutover,
)
from services.intent.intent_service import IntentService
from services.intent_service.handlers.github_reconnect import known_reconnect_reply
from services.intent_service.write_confirm_words import ISSUE_NOT_WORKING_TODO_HINT
from services.mcp.consumer.connector import DegradationReason, DegradationResponse
from services.mcp.consumer.github_adapter import (
    CLOSE_VERB,
    GITHUB_CLOSE_STALE_REPLY,
    GITHUB_CUTOVER_STALE_REPLY,
    GITHUB_REOPEN_STALE_REPLY,
    REOPEN_VERB,
    close_reopen_degrade_line,
)
from services.mcp.consumer.github_app_grant import REASON_CUTOVER
from services.shared_types import IntentCategory

GATE = "services.intent_service.collaboration_gate"
ROUTER = "services.integrations.github.github_integration_router.GitHubIntegrationRouter"
RESOLVER = "services.integrations.github.repo_resolver.get_user_default_repo"
RESOLVE = "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter.resolve_credential"
DRAFT_ASK = "help me write a ticket about the login timeout on mobile"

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


# --- the one predicate ----------------------------------------------------------------


def test_is_cutover_is_a_stale_grant_with_the_cutover_detail_and_nothing_else():
    assert is_cutover(_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER))
    assert not is_cutover(_degrade(DegradationReason.STALE_TOKEN, None))
    assert not is_cutover(_degrade(DegradationReason.STALE_TOKEN, "http_401"))
    assert not is_cutover(_degrade(DegradationReason.UNREACHABLE, REASON_CUTOVER))
    assert not is_cutover(_degrade(DegradationReason.CONNECT_REQUIRED, REASON_CUTOVER))
    assert not is_cutover(object())


def test_the_predicate_reads_a_failed_read_as_it_reads_its_degrade():
    for reason, detail in (
        (DegradationReason.STALE_TOKEN, REASON_CUTOVER),
        (DegradationReason.STALE_TOKEN, None),
        (DegradationReason.UNREACHABLE, REASON_CUTOVER),
    ):
        degrade = _degrade(reason, detail)
        assert is_cutover(from_degradation(degrade)) is is_cutover(degrade)


# --- gate 2, the handlers' availability gate ------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("action, verb", WRITE_GATES)
async def test_a_write_ask_on_a_cutover_account_gets_the_cutover_line(intent_service, action, verb):
    failure = await _gate_failure(_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER))
    result = intent_service._github_gate_failed(failure, action, verb)
    assert result.success is False
    if action == "create_issue":
        assert result.message == f"{GITHUB_CUTOVER_STALE_REPLY} {ISSUE_NOT_WORKING_TODO_HINT}"
    else:
        assert result.message == GITHUB_CUTOVER_STALE_REPLY
    assert "and I can" not in result.message


# --- gate 1, the close/reopen gate before any question ---------------------------------


@pytest.mark.parametrize("verb", [CLOSE_VERB, REOPEN_VERB])
def test_the_close_reopen_gate_gives_a_cutover_account_the_cutover_line(verb):
    line = close_reopen_degrade_line(_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER), verb)
    assert line == GITHUB_CUTOVER_STALE_REPLY


@pytest.mark.parametrize(
    "verb, constant",
    [(CLOSE_VERB, GITHUB_CLOSE_STALE_REPLY), (REOPEN_VERB, GITHUB_REOPEN_STALE_REPLY)],
)
@pytest.mark.parametrize("detail", [None, "http_401", "refresh_rejected"])
def test_the_close_reopen_gate_keeps_its_constant_on_a_stale_account(verb, constant, detail):
    assert close_reopen_degrade_line(_degrade(DegradationReason.STALE_TOKEN, detail), verb) == (
        constant
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "verb, action, tail",
    [
        (CLOSE_VERB, "close_issue", "close that issue"),
        (REOPEN_VERB, "reopen_issue", "reopen that issue"),
    ],
)
@pytest.mark.parametrize("detail", [REASON_CUTOVER, None, "http_401"])
async def test_gate_1_and_gate_2_say_the_same_line(intent_service, verb, action, tail, detail):
    """Arch 12-17: they agree because they share one predicate."""
    degrade = _degrade(DegradationReason.STALE_TOKEN, detail)
    gate_1 = close_reopen_degrade_line(degrade, verb)
    gate_2 = intent_service._github_gate_failed(await _gate_failure(degrade), action, tail)
    assert gate_1 == gate_2.message


# --- create: the connection is answered before the draft -------------------------------


def _draft_intent():
    return Intent(
        original_message=DRAFT_ASK,
        category=IntentCategory.EXECUTION,
        action="create_ticket",
        confidence=0.95,
        context={},
    )


async def _draft_turn(resolved):
    """One draft-shaped create ask; ``resolved`` is what the credential resolver does."""
    service = IntentService()
    user_id = str(uuid4())
    with (
        patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})),
        patch(RESOLVE, new=resolved),
        patch(f"{ROUTER}.initialize", new=AsyncMock()) as router_built,
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.create_issue", new=AsyncMock()) as write,
        patch(RESOLVER, new=AsyncMock(return_value="acme/widgets")),
    ):
        result = await service._handle_create_issue(
            _draft_intent(), "wf-1", "sess-2701", user_id=user_id
        )
    write.assert_not_awaited()
    # Arch 12-17: the draft step builds no router (a router per ask opens a session).
    router_built.assert_not_awaited()
    resolved.assert_awaited()
    service.draft_user_id = user_id
    return service, result


def _no_draft_armed(service, result):
    assert result.requires_clarification is False
    assert not (result.intent_data or {}).get("drafted_issue_pending")
    assert not (result.intent_data or {}).get("collaboration_gate")
    offers = service.workflow_offer_service
    assert offers.peek_pending_offer("sess-2701", user_id=service.draft_user_id) is None


@pytest.mark.asyncio
async def test_a_draft_ask_on_a_cutover_account_gets_the_gate_line_and_no_draft():
    service, result = await _draft_turn(
        AsyncMock(return_value=_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER))
    )
    assert result.success is False
    assert result.message == f"{GITHUB_CUTOVER_STALE_REPLY} {ISSUE_NOT_WORKING_TODO_HINT}"
    assert "login timeout" not in result.message
    _no_draft_armed(service, result)


@pytest.mark.asyncio
@pytest.mark.parametrize("detail", [None, "http_401"])
async def test_a_draft_ask_on_a_stale_account_gets_the_gate_line_and_no_draft(detail):
    service, result = await _draft_turn(
        AsyncMock(return_value=_degrade(DegradationReason.STALE_TOKEN, detail))
    )
    assert result.success is False
    assert result.message == (
        "Your GitHub connection isn't working anymore. Reconnect it in Settings → "
        f"Integrations, and I can create that issue. {ISSUE_NOT_WORKING_TODO_HINT}"
    )
    _no_draft_armed(service, result)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "resolved",
    [
        AsyncMock(return_value=object()),  # a credential: connected
        AsyncMock(return_value=_degrade(DegradationReason.CONNECT_REQUIRED)),
        AsyncMock(return_value=_degrade(DegradationReason.UNREACHABLE, "store_failed")),
        AsyncMock(return_value=_degrade(DegradationReason.MISCONFIGURED, "grant_missing")),
        AsyncMock(side_effect=RuntimeError("the check itself broke")),
    ],
    ids=["connected", "never-connected", "unreachable", "misconfigured", "check-broke"],
)
async def test_every_other_state_still_drafts(resolved):
    resolved.reset_mock()
    service, result = await _draft_turn(resolved)
    assert result.success is True
    assert result.intent_data.get("drafted_issue_pending") is True
    offers = service.workflow_offer_service
    assert offers.peek_pending_offer("sess-2701", user_id=service.draft_user_id) is not None
    assert result.requires_clarification is True
    assert result.clarification_type == "collaboration_draft"
    assert "login timeout on mobile" in result.message


# --- the helper ------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("detail", [REASON_CUTOVER, None, "http_401"])
@pytest.mark.parametrize(
    "action, verb", [("create_issue", "create that issue"), ("update_issue", "update that issue")]
)
async def test_the_helpers_reply_is_the_gates_reply(intent_service, action, verb, detail):
    degrade = _degrade(DegradationReason.STALE_TOKEN, detail)
    with patch(RESOLVE, new=AsyncMock(return_value=degrade)):
        reply = await known_reconnect_reply(intent_service, "u-1", action, verb)
    gate = intent_service._github_gate_failed(await _gate_failure(degrade), action, verb)
    assert reply.message == gate.message
    assert reply.success is False and reply.intent_data == gate.intent_data


@pytest.mark.asyncio
async def test_the_helper_answers_nothing_without_a_principal(intent_service):
    with patch(RESOLVE, new=AsyncMock()) as resolved:
        assert await known_reconnect_reply(intent_service, None, "create_issue", "x") is None
    resolved.assert_not_awaited()


def test_the_gate_line_is_never_empty():
    """Arch 12-17: the cutover branch falls through to the verb sentence, never ""."""
    failure = GitHubReadFailed("x", DegradationReason.STALE_TOKEN, detail=REASON_CUTOVER)
    with patch.object(GitHubReadFailed, "reconnect_line", return_value=None):
        assert failure.gate_stale_line("create that issue") == (
            "Your GitHub connection isn't working anymore. Reconnect it in Settings → "
            "Integrations, and I can create that issue."
        )
