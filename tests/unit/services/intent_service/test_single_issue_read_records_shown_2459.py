"""2459 rule 1, extended (Arch 2026-12-01, mail 01M8SDADMW): the single-issue read
records the issue it showed.

Served on beta, 2026-12-01: after `show me issue 1`, `set the title of 1 to Fix login`
missed three times of three. The single-issue view (`_handle_review_issue_query`) read
the session's last-shown slot and never wrote it, so the router's RECENT ISSUE line
said nothing about issue 1. Rule 1's own test was "a code read hands the person exactly
one issue"; its list of reads named the status gather and the issue listing only.

What is pinned here: the slot after a successful read (from the read's data), the
not-single marker after a failed read, the snapshot's RECENT ISSUE fields, and that the
write gate is unchanged (a shown issue never licenses a write).

Layer: the real handler, recorder, snapshot assembly and write gate; the GitHub read
below the handler is replaced. Not the router's model, not a served turn.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from services.intent_service.issue_write_gate import gate_issue_write
from services.intent_service.shown_issue import last_shown_issue, record_shown_issues
from services.mcp.consumer.connector import DegradationReason
from services.mcp.consumer.github_adapter import GitHubIssueResult
from tests.unit.services.intent_service.test_issue_write_gate_2459 import (  # noqa: F401
    LEDGER,
    NAMED_1,
    SHOWN_REPO,
    USER,
    _intent,
    sid,
    svc,
)

READ = "services.mcp.consumer.github_adapter.GitHubMCPSpatialAdapter.get_issue_connector"
ISSUE_1 = {"number": 1, "title": "Test issue for Piper", "state": "open", "body": ""}


async def _show(svc, sid, result, message="show me issue 1"):
    with patch(READ, new=AsyncMock(return_value=result)):
        return await svc._handle_review_issue_query(
            _intent("review_issue", message), "wf-2459-single", sid
        )


def _slot(sid):
    shown = last_shown_issue(sid, USER)
    return None if shown is None else (shown.repository, shown.number)


@pytest.mark.asyncio
async def test_a_successful_single_read_is_the_last_shown_issue(svc, sid):
    out = await _show(svc, sid, GitHubIssueResult(item=dict(ISSUE_1), resolved_repo=SHOWN_REPO))
    assert out.success and "Issue #1" in out.message
    assert _slot(sid) == (SHOWN_REPO, 1)


@pytest.mark.asyncio
async def test_the_items_own_repository_wins_over_the_reads_scope(svc, sid):
    item = dict(ISSUE_1, html_url="https://github.com/acme/widgets/issues/1")
    await _show(svc, sid, GitHubIssueResult(item=item, resolved_repo=SHOWN_REPO))
    assert _slot(sid) == ("acme/widgets", 1)


@pytest.mark.asyncio
async def test_the_number_comes_from_the_reads_data_not_the_words(svc, sid):
    """The person asked for 1; the read returned 7 (it cannot, but the rule is the
    data's number). And an item with no number records nothing usable."""
    await _show(svc, sid, GitHubIssueResult(item=dict(ISSUE_1, number=7), resolved_repo=SHOWN_REPO))
    assert _slot(sid) == (SHOWN_REPO, 7)
    no_number = {k: v for k, v in ISSUE_1.items() if k != "number"}
    await _show(svc, sid, GitHubIssueResult(item=no_number, resolved_repo=SHOWN_REPO))
    assert _slot(sid) == (None, None)


@pytest.mark.asyncio
async def test_an_item_with_no_repository_is_not_a_single_issue(svc, sid):
    """Arch's check (mail 01M8SDJ9YY): the native read carries no repository in its
    data and gets no fallback, so it records ``(None, n)``. That is the not-single
    marker, never a single issue with no repository; an earlier single is not kept."""
    record_shown_issues(sid, USER, [(SHOWN_REPO, 9)])
    await _show(svc, sid, GitHubIssueResult(item=dict(ISSUE_1), resolved_repo=None))
    assert _slot(sid) == (None, None)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reason", [DegradationReason.RESOURCE_NOT_FOUND, DegradationReason.UNREACHABLE]
)
async def test_a_failed_read_leaves_the_not_single_marker(svc, sid, reason):
    """An earlier single is never reused after a read that showed nothing."""
    record_shown_issues(sid, USER, [(SHOWN_REPO, 9)])
    degraded = SimpleNamespace(reason=reason, user_message="I couldn't reach GitHub.", detail=None)
    out = await _show(svc, sid, GitHubIssueResult(degradation=degraded, resolved_repo=SHOWN_REPO))
    assert out.success is False
    assert _slot(sid) == (None, None)


@pytest.mark.asyncio
async def test_a_request_with_no_number_and_no_referent_leaves_the_slot_alone(svc, sid):
    """The ask for a number is not a read: nothing was shown, nothing is recorded."""
    read = AsyncMock()
    with patch(READ, new=read), patch(LEDGER, new=AsyncMock(return_value=[])):
        await svc._handle_review_issue_query(
            _intent("review_issue", "show me that issue"), "wf", sid
        )
    read.assert_not_awaited()
    assert last_shown_issue(sid, USER) is None


@pytest.mark.asyncio
async def test_the_snapshot_carries_it_as_the_recent_issue(svc, sid, monkeypatch):
    from services.intent_service import collaboration_gate, verified_inference
    from services.intent_service.session_snapshot import serialize_for_prompt
    from services.intent_service.snapshot_assembly import assemble_session_snapshot
    from services.intent_service.soft_invocation import WorkflowOfferService
    from services.process.registry import ProcessRegistry

    async def _load(user_id):
        return {}

    monkeypatch.setattr(collaboration_gate, "_load_preferences", _load)
    monkeypatch.setattr(verified_inference, "get_verified_inference", AsyncMock(return_value=None))
    ProcessRegistry.reset_instance()
    try:
        await _show(svc, sid, GitHubIssueResult(item=dict(ISSUE_1), resolved_repo=SHOWN_REPO))
        stub = SimpleNamespace(workflow_offer_service=WorkflowOfferService())
        with patch(LEDGER, new=AsyncMock(return_value=[])):
            snap = await assemble_session_snapshot(sid, USER, stub)
    finally:
        ProcessRegistry.reset_instance()
    assert (snap.recent_issue_number, snap.recent_issue_repo) == (1, SHOWN_REPO)
    assert (
        "RECENT ISSUE: #1 in pipermorgan/piper-test (bare 'it'/'that issue' likely refers here)"
        in serialize_for_prompt(snap)
    )


@pytest.mark.asyncio
async def test_the_shown_issue_still_licenses_no_write(svc, sid):
    """Rule 2 is unchanged: after the single read, a write with no typed number is
    refused and the verdict names the shown issue for the ask; a typed "#1" is
    accepted because it is typed, not because it was shown."""
    await _show(svc, sid, GitHubIssueResult(item=dict(ISSUE_1), resolved_repo=SHOWN_REPO))
    with patch(LEDGER, new=AsyncMock(return_value=[])):
        it = await gate_issue_write(
            _intent("update_issue", "rename it to Fix login"),
            None,
            has_free_text_field=True,
            field_values=["Fix login"],
            repository=None,
            user_id=USER,
            session_id=sid,
            created_head=svc._issue_referent_from_ledger,
            stamp=False,
        )
        typed = await gate_issue_write(
            _intent("update_issue", "set the title of #1 to Fix login"),
            1,
            has_free_text_field=True,
            field_values=["Fix login"],
            repository=None,
            user_id=USER,
            session_id=sid,
            created_head=svc._issue_referent_from_ledger,
            stamp=False,
        )
    assert it.accepted is False and it.shown == (SHOWN_REPO, 1)
    assert typed.accepted is True and typed.number == 1
