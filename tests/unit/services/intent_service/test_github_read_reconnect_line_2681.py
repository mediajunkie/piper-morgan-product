"""Issue 2681: a GitHub read that fails on a stale grant gets the reconnect line.

Seen on beta (Web, 2026-12-14): on an account whose GitHub connection needed setting up
again, "list my open pull requests" and "show my open issues" gave the reconnect line,
and "list my milestones" gave "I couldn't read <repository> with this account's GitHub
connection, so I can't list its milestones yet." The milestones handler reads through
the router, so a stale grant reached it as a failed read, and the failed-read helper had
one sentence for every failure. CXO: the same connection state gets the same reply and
the same next step on every GitHub ask.

What changes:
- the grant check keeps the ``cutover`` detail when the credential resolver gave it;
- a failed read whose reason is a stale grant gets the line ``github_degrade_reply``
  gives the same state. No new words.

LAYER: the real adapter's ``list_milestones`` and grant check with the credential
resolver replaced, and the chat helper called on what they raise. No GitHub call, no
model call. DENOMINATOR: the six list asks that share the helper; five failure reasons.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from services.integrations.github.read_failed import GitHubReadFailed
from services.intent.intent_service import IntentService
from services.intent_service.not_performed import NOT_PERFORMED_KEY, NotPerformed
from services.mcp.consumer.connector import DegradationReason, DegradationResponse
from services.mcp.consumer.github_adapter import (
    GITHUB_CUTOVER_STALE_REPLY,
    GITHUB_STALE_TOKEN_REPLY,
    GitHubMCPSpatialAdapter,
    github_degrade_reply,
    github_read_failed_way_on,
)
from services.mcp.consumer.github_app_grant import REASON_CUTOVER

UID = "00000000-0000-0000-0000-00000000268a"
ASKS = [
    ("list_prs_query", "pull requests"),
    ("list_issues_query", "issues"),
    ("list_milestones_query", "milestones"),
    ("list_releases_query", "releases"),
    ("list_labels_query", "labels"),
    ("list_branches_query", "branches"),
]


def _adapter(degradation):
    adapter = GitHubMCPSpatialAdapter.__new__(GitHubMCPSpatialAdapter)
    adapter.resolve_credential = AsyncMock(return_value=degradation)
    adapter._call_github_api_list = AsyncMock(return_value=[])
    return adapter


def _stale(detail=None):
    return DegradationResponse(
        reason=DegradationReason.STALE_TOKEN, user_message="short phrase", detail=detail
    )


def _helper(read_failed, action="list_milestones_query", noun="milestones"):
    service = IntentService.__new__(IntentService)
    service.logger = MagicMock()
    return service._github_list_read_failed(read_failed, action, noun)


async def _milestones_failure(degradation):
    with pytest.raises(GitHubReadFailed) as caught:
        await _adapter(degradation).list_milestones("piper-test", "an-org", user_id=UID)
    return caught.value


# --- the grant check keeps what the resolver said ----------------------------------------


@pytest.mark.asyncio
async def test_a_cutover_grant_reaches_the_read_as_cutover():
    failure = await _milestones_failure(_stale(REASON_CUTOVER))
    assert failure.reason is DegradationReason.STALE_TOKEN
    assert failure.detail == REASON_CUTOVER
    assert failure.repo == "an-org/piper-test"


@pytest.mark.asyncio
async def test_a_plainly_stale_grant_keeps_the_reasons_own_name():
    failure = await _milestones_failure(_stale(None))
    assert failure.reason is DegradationReason.STALE_TOKEN
    assert failure.detail == "stale_token"


@pytest.mark.asyncio
async def test_another_failed_credential_is_unchanged():
    failure = await _milestones_failure(
        DegradationResponse(reason=DegradationReason.UNREACHABLE, user_message="x")
    )
    assert failure.reason is DegradationReason.UNREACHABLE
    assert failure.detail == "unreachable"


@pytest.mark.asyncio
async def test_a_cutover_detail_on_another_reason_is_not_carried():
    failure = await _milestones_failure(
        DegradationResponse(
            reason=DegradationReason.UNREACHABLE, user_message="x", detail=REASON_CUTOVER
        )
    )
    assert failure.detail == "unreachable"


@pytest.mark.asyncio
async def test_never_connected_is_still_no_credential():
    failure = await _milestones_failure(
        DegradationResponse(reason=DegradationReason.CONNECT_REQUIRED, user_message="x")
    )
    assert failure.reason is None
    assert failure.detail == "no_credential"


# --- the line -----------------------------------------------------------------------------


def test_a_cutover_read_failure_gets_the_cutover_line():
    failure = GitHubReadFailed("x", DegradationReason.STALE_TOKEN, detail=REASON_CUTOVER)
    assert github_read_failed_way_on(failure) == GITHUB_CUTOVER_STALE_REPLY
    assert failure.reconnect_line() == GITHUB_CUTOVER_STALE_REPLY


@pytest.mark.parametrize("detail", [None, "stale_token", "http_401", "refresh_rejected"])
def test_any_other_stale_read_failure_gets_the_stale_line(detail):
    failure = GitHubReadFailed("x", DegradationReason.STALE_TOKEN, detail=detail)
    assert github_read_failed_way_on(failure) == GITHUB_STALE_TOKEN_REPLY
    assert failure.reconnect_line() == GITHUB_STALE_TOKEN_REPLY


@pytest.mark.parametrize(
    "reason",
    [
        None,
        DegradationReason.UNREACHABLE,
        DegradationReason.RESOURCE_NOT_FOUND,
        DegradationReason.MISCONFIGURED,
        DegradationReason.REPO_UNRESOLVED,
        DegradationReason.CONNECT_REQUIRED,
        DegradationReason.NOT_CONFIGURED,
    ],
)
def test_a_read_that_failed_for_another_reason_has_no_reconnect_line(reason):
    for detail in (None, REASON_CUTOVER, "no_response"):
        failure = GitHubReadFailed("x", reason, detail=detail)
        assert github_read_failed_way_on(failure) is None
        assert failure.reconnect_line() is None


@pytest.mark.parametrize("detail", [None, REASON_CUTOVER])
def test_the_read_line_is_the_line_a_connector_degrade_gets_in_the_same_state(detail):
    """One state, one reply: what the pull request and issue asks already say."""
    read_detail = detail or "stale_token"
    failure = GitHubReadFailed("x", DegradationReason.STALE_TOKEN, detail=read_detail)
    assert github_read_failed_way_on(failure) == github_degrade_reply(_stale(detail))


# --- the chat reply, from the real read ---------------------------------------------------


@pytest.mark.asyncio
async def test_the_milestones_ask_on_a_cutover_grant_gets_the_reconnect_line():
    """The served case. Before: "I couldn't read an-org/piper-test with this account's
    GitHub connection, so I can't list its milestones yet." """
    result = _helper(await _milestones_failure(_stale(REASON_CUTOVER)))
    assert result.message == GITHUB_CUTOVER_STALE_REPLY
    assert "an-org/piper-test" not in result.message
    assert "Reconnect GitHub in Settings, under Integrations" in result.message
    assert result.success is False
    assert result.intent_data[NOT_PERFORMED_KEY] is NotPerformed.DEGRADED
    assert result.intent_data["context"] == {"read_failed": "stale_token", "detail": "cutover"}


@pytest.mark.asyncio
async def test_the_milestones_ask_on_a_plainly_stale_grant_gets_the_stale_line():
    result = _helper(await _milestones_failure(_stale(None)))
    assert result.message == GITHUB_STALE_TOKEN_REPLY


@pytest.mark.parametrize("action, noun", ASKS)
def test_every_list_ask_gets_the_same_reply_for_the_same_state(action, noun):
    cutover = GitHubReadFailed(
        "x", DegradationReason.STALE_TOKEN, repo="o/r", detail=REASON_CUTOVER
    )
    stale = GitHubReadFailed("x", DegradationReason.STALE_TOKEN, repo="o/r", detail="stale_token")
    assert _helper(cutover, action, noun).message == GITHUB_CUTOVER_STALE_REPLY
    assert _helper(stale, action, noun).message == GITHUB_STALE_TOKEN_REPLY


@pytest.mark.parametrize("action, noun", ASKS)
def test_a_read_that_failed_for_another_reason_keeps_its_sentence(action, noun):
    failure = GitHubReadFailed("x", DegradationReason.UNREACHABLE, repo="o/r", detail="no_response")
    assert _helper(failure, action, noun).message == (
        f"I couldn't read o/r with this account's GitHub connection, so I can't list its {noun} yet."
    )


def test_never_connected_and_no_repository_keep_their_lines():
    never = _helper(GitHubReadFailed("x", None, repo="o/r", detail="no_credential"))
    assert never.message.startswith("GitHub isn't connected yet.")
    assert never.intent_data[NOT_PERFORMED_KEY] is NotPerformed.NOT_CONNECTED
    unresolved = _helper(
        GitHubReadFailed("x", DegradationReason.REPO_UNRESOLVED, detail="no_repository")
    )
    assert unresolved.message.startswith("I couldn't tell which repository you mean.")
