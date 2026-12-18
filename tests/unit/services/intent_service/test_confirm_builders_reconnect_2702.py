"""Issue 2702: create and update never ask yes/no on a GitHub connection known to need
reconnecting.

The person's view (CXO, PPM 12-17): "asked to confirm, then told nothing can be saved."
The confirm builders run before the handler, and their only connection check was the
App-not-on-repository check, which lets every degraded credential through. Arch 12-17:
the builders call issue 2701's one helper, ``known_reconnect_reply``, before anything is
armed or bound, and return its reply unarmed. A check that breaks, an unreachable or
misconfigured store and a never-connected account arm as before; the handler's own gate
answers those after "yes".

LAYER: the real builders and the real helper and gate reply, with the credential resolver
and the App check replaced. No GitHub call, no model call.
"""

from unittest.mock import AsyncMock, patch

import pytest

from services.domain.models import Intent
from services.integrations.github.read_failed import from_degradation
from services.intent.intent_service import IntentService
from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed
from services.intent_service.write_confirm_words import (
    ISSUE_NOT_WORKING_TODO_HINT,
    WriteAskRequest,
    create_issue_write_ask,
    update_issue_write_ask,
)
from services.mcp.consumer.connector import DegradationReason, DegradationResponse
from services.mcp.consumer.github_adapter import GITHUB_CUTOVER_STALE_REPLY
from services.mcp.consumer.github_app_grant import REASON_CUTOVER
from services.shared_types import IntentCategory

RESOLVE = "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter.resolve_credential"
APP_CHECK = "services.mcp.consumer.github_adapter.github_app_write_refusal_line"
OWNER = "user-2702"
REPO = "octo/public"


def _degrade(reason, detail=None):
    return DegradationResponse(reason=reason, user_message="short phrase", detail=detail)


@pytest.fixture
def intent_service():
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            return IntentService()


def _intent(message, action, **context):
    return Intent(
        category=IntentCategory.EXECUTION,
        action=action,
        confidence=1.0,
        original_message=message,
        context={"original_message": message, "user_id": OWNER, **context},
    )


def _create():
    message = "create an issue titled Login fails in octo/public"
    return (
        create_issue_write_ask,
        "create_issue",
        "create that issue",
        message,
        _intent(message, "create_issue", title="Login fails", repository=REPO),
    )


def _update():
    message = "retitle issue 7 to New title"
    return (
        update_issue_write_ask,
        "update_issue",
        "update that issue",
        message,
        _intent(message, "update_issue", issue_number=7, title="New title", repository=REPO),
    )


OPS = [_create, _update]
OP_IDS = ["create", "update"]


async def _ask(service, op, resolved):
    """One fully specified ask through its builder. Returns (ask, intent, before, app)."""
    builder, _action, _verb, message, intent = op()
    before = dict(intent.context)
    with (
        patch(RESOLVE, new=resolved),
        patch(APP_CHECK, new=AsyncMock(return_value=None)) as app_check,
    ):
        ask = await builder(
            WriteAskRequest(intent=intent, message=message, intent_service=service, user_id=OWNER)
        )
    return ask, intent, before, app_check


@pytest.mark.asyncio
@pytest.mark.parametrize("op", OPS, ids=OP_IDS)
@pytest.mark.parametrize("detail", [REASON_CUTOVER, None, "http_401"])
async def test_a_known_stale_connection_gets_the_gate_reply_and_no_question(
    intent_service, op, detail
):
    degrade = _degrade(DegradationReason.STALE_TOKEN, detail)
    resolved = AsyncMock(return_value=degrade)
    ask, intent, before, app_check = await _ask(intent_service, op, resolved)

    _builder, action, verb, _message, _intent_unused = op()
    gate = intent_service._github_gate_failed(from_degradation(degrade), action, verb)
    assert ask.reply == gate.message
    assert "(yes/no)" not in ask.reply
    # Nothing armed, nothing bound: the caller has no question to carry.
    assert ask.words is None and ask.armed is False and ask.passthrough is False
    assert intent.context == before
    assert ask.intent_data[NOT_PERFORMED_KEY] == NotPerformed.DEGRADED
    resolved.assert_awaited_once_with(OWNER)
    # The reconnect line comes first; the App check is not reached.
    app_check.assert_not_awaited()


@pytest.mark.asyncio
async def test_the_words_on_a_cutover_account(intent_service):
    resolved = AsyncMock(return_value=_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER))
    create, *_ = await _ask(intent_service, _create, resolved)
    assert create.reply == f"{GITHUB_CUTOVER_STALE_REPLY} {ISSUE_NOT_WORKING_TODO_HINT}"
    resolved.reset_mock()
    update, *_ = await _ask(intent_service, _update, resolved)
    assert update.reply == GITHUB_CUTOVER_STALE_REPLY


@pytest.mark.asyncio
async def test_the_words_on_a_stale_account_that_is_not_a_cutover(intent_service):
    resolved = AsyncMock(return_value=_degrade(DegradationReason.STALE_TOKEN))
    create, *_ = await _ask(intent_service, _create, resolved)
    assert create.reply == (
        "Your GitHub connection isn't working anymore. Reconnect it in Settings → "
        f"Integrations, and I can create that issue. {ISSUE_NOT_WORKING_TODO_HINT}"
    )
    resolved.reset_mock()
    update, *_ = await _ask(intent_service, _update, resolved)
    assert update.reply == (
        "Your GitHub connection isn't working anymore. Reconnect it in Settings → "
        "Integrations, and I can update that issue."
    )


def _other_states():
    return [
        AsyncMock(return_value=object()),  # a credential: connected
        AsyncMock(return_value=_degrade(DegradationReason.CONNECT_REQUIRED)),
        AsyncMock(return_value=_degrade(DegradationReason.UNREACHABLE, "store_failed")),
        AsyncMock(return_value=_degrade(DegradationReason.MISCONFIGURED, "grant_missing")),
        AsyncMock(side_effect=RuntimeError("the check itself broke")),
    ]


STATE_IDS = ["connected", "never-connected", "unreachable", "misconfigured", "check-broke"]


@pytest.mark.asyncio
@pytest.mark.parametrize("op", OPS, ids=OP_IDS)
@pytest.mark.parametrize("state", range(5), ids=STATE_IDS)
async def test_every_other_state_is_asked_the_question_as_before(intent_service, op, state):
    resolved = _other_states()[state]
    ask, intent, before, app_check = await _ask(intent_service, op, resolved)
    assert ask.reply is None and ask.words is not None
    assert "(yes/no)" in ask.words.question and REPO in ask.words.question
    assert intent.context != before  # the shown values are bound for "yes"
    resolved.assert_awaited_once_with(OWNER)
    app_check.assert_awaited_once_with(OWNER, REPO)


@pytest.mark.asyncio
@pytest.mark.parametrize("op", OPS, ids=OP_IDS)
async def test_without_a_service_the_builder_asks_as_before(op):
    """A caller that passes no intent service has no gate reply to give; the handler's
    own gate still answers after "yes"."""
    resolved = AsyncMock(return_value=_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER))
    ask, _intent_unused, _before, _app = await _ask(None, op, resolved)
    assert ask.words is not None
    resolved.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_create_that_names_no_repository_does_not_check_the_connection(intent_service):
    """Nothing would be armed, so nothing is read: the builder returns before the check."""
    message = "create an issue titled Login fails"
    intent = _intent(message, "create_issue", title="Login fails")
    resolved = AsyncMock(return_value=_degrade(DegradationReason.STALE_TOKEN, REASON_CUTOVER))
    with patch(RESOLVE, new=resolved):
        ask = await create_issue_write_ask(
            WriteAskRequest(
                intent=intent, message=message, intent_service=intent_service, user_id=OWNER
            )
        )
    assert ask.words is None and ask.reply is None
    resolved.assert_not_awaited()
