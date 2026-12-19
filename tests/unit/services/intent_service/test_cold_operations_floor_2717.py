"""Issue 2717 (Arch 01MA67KCNR): four operations whose first check needs an
intent-context key that nothing writes hand the turn to the general reply.

prioritize, learn_pattern, generate_content and strategic_planning each stopped
at a first check for a key (``prioritization_type``, ``pattern_type``,
``content_type``, ``planning_type``) that the router never writes (its
arguments live under ``inversion_args``), so every turn got a dead-end line.
Each first check now logs one event, ``cold_operation_routed_to_floor``, with
the action name only, and returns ``_handle_unknown_intent(intent, None,
session_id, user_id)``. Nothing is written and no new context is passed.
"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentService
from services.shared_types import IntentCategory

# (handler, action, category, context without the first-check key, old first-check line)
_CASES = [
    (
        "_handle_prioritization",
        "prioritize",
        IntentCategory.STRATEGY,
        {"items": ["Item 1", "Item 2"]},
        "Prioritization type is required. Please specify: issues, features, or tasks.",
    ),
    (
        "_handle_learn_pattern",
        "learn_pattern",
        IntentCategory.LEARNING,
        {"source": "github_issues"},
        "Pattern type is required. Supported: issue_similarity, resolution_patterns, tag_patterns.",
    ),
    (
        "_handle_generate_content",
        "generate_content",
        IntentCategory.SYNTHESIS,
        {},
        "I can draft a status report, a README section or an issue template. "
        "Tell me which one and what it's about, and I'll write it.",
    ),
    (
        "_handle_strategic_planning",
        "strategic_planning",
        IntentCategory.STRATEGY,
        {"goal": "Ship the beta"},
        "Cannot create plan: planning type not specified. "
        "Supported types: sprint, feature_roadmap, issue_resolution",
    ),
]

_TURN_TEXT = "please help me sort out the next two weeks of work"


def _intent(action, category, context):
    return Intent(
        original_message=_TURN_TEXT,
        category=category,
        action=action,
        confidence=0.95,
        context=dict(context),
    )


def _floor_result():
    result = MagicMock(name="floor_result")
    result.message = "general reply"
    return result


@pytest.mark.asyncio
@pytest.mark.parametrize("handler,action,category,context,old_line", _CASES)
async def test_missing_key_hands_turn_to_floor(handler, action, category, context, old_line):
    svc = IntentService()
    sentinel = _floor_result()
    svc._handle_unknown_intent = AsyncMock(return_value=sentinel)
    intent = _intent(action, category, context)

    result = await getattr(svc, handler)(intent, "wf-2717", "sess-2717", "user-2717")

    svc._handle_unknown_intent.assert_awaited_once_with(intent, None, "sess-2717", "user-2717")
    assert result is sentinel
    assert result.message != old_line


@pytest.mark.asyncio
@pytest.mark.parametrize("handler,action,category,context,old_line", _CASES)
async def test_floor_event_carries_action_name_only(handler, action, category, context, old_line):
    svc = IntentService()
    svc.logger = MagicMock()
    svc._handle_unknown_intent = AsyncMock(return_value=_floor_result())
    intent = _intent(action, category, context)

    await getattr(svc, handler)(intent, "wf-2717", "sess-2717", "user-2717")

    events = [
        c for c in svc.logger.info.call_args_list if c.args == ("cold_operation_routed_to_floor",)
    ]
    assert len(events) == 1
    assert events[0].kwargs == {"action": action}
    assert _TURN_TEXT not in repr(events[0])


@pytest.mark.asyncio
@pytest.mark.parametrize("handler,action,category,context,old_line", _CASES)
async def test_registered_entry_threads_session_and_user_to_floor(
    handler, action, category, context, old_line
):
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    entry = get_action_workflows()[action]
    svc = IntentService()
    sentinel = _floor_result()
    svc._handle_unknown_intent = AsyncMock(return_value=sentinel)
    intent = _intent(action, category, context)

    result = await entry.entry_point(
        "sess-rail",
        "user-rail",
        context={"intent_service": svc, "intent": intent, "workflow_id": "w"},
    )

    svc._handle_unknown_intent.assert_awaited_once_with(intent, None, "sess-rail", "user-rail")
    assert result is sentinel
