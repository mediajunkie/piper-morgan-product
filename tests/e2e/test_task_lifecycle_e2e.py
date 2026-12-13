"""
E2E: Task lifecycle smoke tests through /api/v1/intent.

Tests full CRUD cycles for core features: todos, GitHub issues, reminders.
Also tests floor routing regression and capability boundaries.

These tests hit the REAL app with REAL services. They assert on response
structure and deterministic behavior — not on LLM-generated content
(which varies between runs).

Issue: #927 E2E Task Lifecycle Smoke Tests
Supports: #926 M1 Gate (Gates 1, 2)

Requirements:
- PostgreSQL running on port 5433 (docker compose up -d)
- Database migrations current (alembic upgrade head)
- LLM API keys in environment (for floor responses)
"""

from unittest.mock import patch
from uuid import uuid4

import pytest

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def send_message(client, message, session_id, auth=None):
    """Send a message through the intent endpoint and return parsed response."""
    kwargs = {"json": {"message": message, "session_id": session_id}}
    if auth:
        kwargs.update(auth)
    response = await client.post("/api/v1/intent", **kwargs)
    assert response.status_code == 200, f"Request failed ({response.status_code}): {response.text}"
    return response.json()


def _force_pre_classify(target_message: str, category, action: str):
    """#1595 Phase 3 fix: force PreClassifier.pre_classify_with_pattern_list
    (the live call site — classifier.py:419; pre_classify itself is a thin
    delegator over it, not on the call path) to resolve target_message to
    (category, action) deterministically, restoring the pre-deletion routing
    these tests pin, without driving the (now keyless-failing) real LLM
    classifier. Delegates to the real implementation for every other
    message. Verified empirically that none of this file's three target
    messages are independently re-claimed by
    ``PreClassifier.detect_multiple_intents`` (unlike
    tests/e2e/test_canonical_conversations.py's milestone case, which needed
    that seam patched too), so patching this one call site suffices here."""
    from services.domain.models import Intent
    from services.intent_service.pre_classifier import PreClassifier

    real_pre_classify_wpl = PreClassifier.pre_classify_with_pattern_list

    def _fake(message: str):
        if message == target_message:
            intent = Intent(
                category=category,
                action=action,
                confidence=1.0,
                context={"original_message": message},
            )
            return intent, "forced-by-test"
        return real_pre_classify_wpl(message)

    return patch.object(PreClassifier, "pre_classify_with_pattern_list", staticmethod(_fake))


# ---------------------------------------------------------------------------
# Todo Lifecycle
# ---------------------------------------------------------------------------


class TestTodoLifecycleE2E:
    """Issue #927: Full todo create → list → complete → verify cycle."""

    @pytest.mark.e2e
    # #1765 (diagnosed 2026-09-20): this test is GENUINELY LIVE — its phrasing is not
    # pre-classifier-caught, so it requires real LLM classification, and its outcome
    # varied purely by each environment's key material (CI E2E job's real header key:
    # pass · fake header key: 401 → "Something unexpected" · pre-#1809 keyless: the
    # refusal wall). Three different failures, one cause: a live test sitting in a
    # deterministic suite. The llm mark puts it in the live tier: the keyless burn-down
    # (-m "not llm") deselects it; the E2E CI job runs it with its real secret on the
    # header rung (PIPER_E2E_LIVE_HEADER_KEY); a local live run sets that env var the
    # same way. Its old backlog row is removed — deselected tests never reach the gate.
    @pytest.mark.llm
    @pytest.mark.asyncio
    async def test_create_todo_returns_confirmation(self, e2e_client, e2e_byoc_auth):
        """Adding a todo should return a confirmation with the todo text."""
        data = await send_message(
            e2e_client,
            "Add a todo: review the deployment plan",
            f"e2e-todo-lifecycle-{uuid4()}",
            e2e_byoc_auth,
        )

        assert data["message"], "Empty response"
        # The response should reference the todo content
        msg_lower = data["message"].lower()
        # Issue 2659: the item's own words only. A reply that merely holds the noun
        # (an empty-list line, a refusal) must not pass.
        assert (
            "review" in msg_lower or "deployment" in msg_lower
        ), f"Response doesn't reference the todo: {data['message'][:200]}"

    @pytest.mark.e2e
    @pytest.mark.asyncio
    async def test_list_todos_shows_created_todo(self, e2e_client, e2e_byoc_auth):
        """After creating a todo, listing should show it."""
        session = f"e2e-todo-list-{uuid4()}"

        # Create
        # Issue 2659: this phrasing needs a live model to classify, so with the
        # fixture's key the create turn answered "key isn't valid", nothing was
        # saved, and the list below was the empty-list line (which passed, because
        # the old assertion accepted any reply holding the noun). Forced to its
        # routing as the list turn is, so the lifecycle runs without a model.
        from services.shared_types import IntentCategory

        create_message = "Add a todo: write unit tests for auth module"
        item = "write unit tests for auth module"
        with _force_pre_classify(create_message, IntentCategory.EXECUTION, "create_todo"):
            created = await send_message(e2e_client, create_message, session, e2e_byoc_auth)
        assert (
            item in created["message"].lower()
        ), f"Create reply doesn't name the item: {created['message'][:300]}"

        # List
        # #1595 Phase 3 second deletion (2026-09-28): TODO_QUERY_PATTERNS was
        # emptied, which gates _todo_query_match (the shared helper both
        # pre_classify and detect_multiple_intents call) — "Show my todos"
        # no longer claims at surface 1 even though its finer-grained sub-
        # pattern literal is still inline in the (now dead) action-
        # determination code below that gate. Forced back to its
        # pre-deletion routing (QUERY/list_todos_query).
        with _force_pre_classify("Show my todos", IntentCategory.QUERY, "list_todos_query"):
            data = await send_message(e2e_client, "Show my todos", session, e2e_byoc_auth)

        msg_lower = data["message"].lower()
        # Issue 2659: the created item's text only.
        assert (
            item in msg_lower
        ), f"Listed todos don't include created item: {data['message'][:300]}"


# ---------------------------------------------------------------------------
# GitHub Issue Close/Reopen
# ---------------------------------------------------------------------------


class TestGitHubCloseE2E:
    """Issue #927: GitHub close shows confirmation before executing."""

    @pytest.mark.e2e
    @pytest.mark.asyncio
    async def test_close_issue_returns_response(self, e2e_client, e2e_byoc_auth):
        """Asking to close an issue should return a meaningful response.

        Note: May return confirmation prompt, already-closed message, or
        GitHub-not-configured message depending on environment. All are valid.
        We just verify it's not a dead end.
        """
        # #1595 Phase 3 fifth deletion (2026-10-02): GITHUB_QUERY_PATTERNS
        # was emptied; "Close issue #1" no longer claims at surface 1.
        # Forced back to its pre-deletion routing (QUERY/close_issue_query).
        from services.shared_types import IntentCategory

        with _force_pre_classify("Close issue #1", IntentCategory.QUERY, "close_issue_query"):
            data = await send_message(
                e2e_client,
                "Close issue #1",
                f"e2e-github-close-{uuid4()}",
                e2e_byoc_auth,
            )

        assert data["message"], "Empty response"
        msg_lower = data["message"].lower()
        # Should reference the issue or explain why it can't
        assert any(
            term in msg_lower for term in ["issue", "close", "github", "configured", "#1"]
        ), f"Response doesn't address the close request: {data['message'][:200]}"


# ---------------------------------------------------------------------------
# Reminder Creation
# ---------------------------------------------------------------------------


class TestReminderE2E:
    """Issue #927: Reminder creation through natural language."""

    @pytest.mark.e2e
    @pytest.mark.asyncio
    async def test_remind_me_creates_reminder(self, e2e_client, e2e_byoc_auth):
        """'Remind me to X' should confirm the reminder was created."""
        # #1595 Phase 3 first deletion (2026-09-27): REMINDER_PATTERNS was
        # emptied; this phrasing no longer claims at surface 1. Forced back
        # to its pre-deletion routing (EXECUTION/create_reminder).
        from services.shared_types import IntentCategory

        with _force_pre_classify(
            "Remind me to check the deployment status tomorrow",
            IntentCategory.EXECUTION,
            "create_reminder",
        ):
            data = await send_message(
                e2e_client,
                "Remind me to check the deployment status tomorrow",
                f"e2e-reminder-{uuid4()}",
                e2e_byoc_auth,
            )

        assert data["message"], "Empty response"
        msg_lower = data["message"].lower()
        # Issue 2659: the reminder's own words, not just the noun ("remind" also sits
        # in a refusal or a "no reminders" line).
        assert (
            "check the deployment status" in msg_lower
        ), f"Response doesn't confirm reminder: {data['message'][:200]}"


# ---------------------------------------------------------------------------
# Floor Routing Regression
# ---------------------------------------------------------------------------


class TestFloorRoutingE2E:
    """Issue #927: Floor-routed categories produce real LLM responses, not templates."""

    # Known template signatures that should NOT appear in floor responses
    TEMPLATE_SIGNATURES = [
        "Based on your current priorities and the time of day:",
        "Here's comprehensive guidance for your focus:",
        "Focus: Deep work",
        "Focus: Team coordination",
        "Focus: Task execution",
        "I'm here to help with your questions!",
    ]

    @pytest.mark.e2e
    @pytest.mark.asyncio
    async def test_discovery_not_template(self, e2e_client, e2e_byoc_auth):
        """DISCOVERY query should get a floor response, not a template."""
        data = await send_message(
            e2e_client,
            "What can you help me with?",
            f"e2e-floor-discovery-{uuid4()}",
            e2e_byoc_auth,
        )

        msg = data["message"]
        assert len(msg) > 50, f"Response too short for a floor response: {msg}"
        for sig in self.TEMPLATE_SIGNATURES:
            assert sig not in msg, f"Floor response contains template signature: {sig}"

    @pytest.mark.e2e
    @pytest.mark.asyncio
    async def test_conversation_farewell_not_template(self, e2e_client, e2e_byoc_auth):
        """CONVERSATION farewell should be natural, not canned."""
        data = await send_message(
            e2e_client,
            "Thanks for your help today!",
            f"e2e-floor-farewell-{uuid4()}",
            e2e_byoc_auth,
        )

        msg = data["message"]
        assert len(msg) > 10, f"Response too short: {msg}"
        for sig in self.TEMPLATE_SIGNATURES:
            assert sig not in msg, f"Floor response contains template signature: {sig}"

    @pytest.mark.e2e
    @pytest.mark.asyncio
    async def test_greeting_responds_naturally(self, e2e_client, e2e_byoc_auth):
        """Greeting should NOT offer onboarding (ADR-059)."""
        data = await send_message(
            e2e_client,
            "Good morning!",
            f"e2e-floor-greeting-{uuid4()}",
            e2e_byoc_auth,
        )

        msg_lower = data["message"].lower()
        assert "onboarding" not in msg_lower, "Greeting offered onboarding (should be disabled)"
        assert len(data["message"]) > 10, "Greeting response too short"


# ---------------------------------------------------------------------------
# Capability Boundary
# ---------------------------------------------------------------------------


class TestCapabilityBoundaryE2E:
    """Issue #927: Piper should be honest about what it can't do."""

    @pytest.mark.e2e
    @pytest.mark.asyncio
    async def test_unregistered_capability_no_false_promise(self, e2e_client, e2e_byoc_auth):
        """Asking for something outside Piper's capabilities should get an honest response."""
        data = await send_message(
            e2e_client,
            "Can you book me a flight to New York?",
            f"e2e-capability-boundary-{uuid4()}",
            e2e_byoc_auth,
        )

        msg_lower = data["message"].lower()
        # Should NOT offer to book a flight
        assert not any(
            term in msg_lower for term in ["booking your flight", "i'll book", "flight booked"]
        ), f"Piper falsely offered to book a flight: {data['message'][:200]}"

    @pytest.mark.e2e
    @pytest.mark.asyncio
    async def test_response_is_not_dead_end(self, e2e_client, e2e_byoc_auth):
        """Even for unsupported requests, response should offer alternatives."""
        data = await send_message(
            e2e_client,
            "Deploy the latest build to production",
            f"e2e-capability-deploy-{uuid4()}",
            e2e_byoc_auth,
        )

        msg = data["message"]
        assert len(msg) > 30, f"Response too short — possible dead end: {msg}"
        # Should not be the old deflection
        assert "I don't have that capability yet" not in msg, "Old deflection pattern still active"
