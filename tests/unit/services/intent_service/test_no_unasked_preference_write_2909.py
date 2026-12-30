"""Issue 2909: code does not write a person's setting without their act.

Concept: a setting changes only by the person's explicit act; a detected preference
is at most a proposal they accept (decisions.log, 2026-12-29, the 1735 rule).

The chat path runs ``IntentProcessingHooks.on_intent_classified`` on every signed-in
turn. Until this change, a hint the analyzer scored at 0.9 or above was written
straight into ``users.preferences["upm"]`` by ``apply_auto_preferences``, with no
question asked. That method is gone, with the call that reached it.

What these pins hold:
- a turn through the real hook leaves the account's stored preferences exactly as
  they were, for sentences that produce a suggestion and for ones that produce none;
- the same holds when the analyzer is made to return a hint at the old auto-apply
  score, which the chat path's own detectors cannot reach today (they cap at 0.7);
- accepting a suggestion writes its one key and leaves the other keys alone;
- dismissing writes nothing;
- the removed methods are absent, and the hook's source names no store write.

Layer: the real hook, handler, analyzer and preference manager against the real
local Postgres through the real session factory, with one account per test deleted
by exact id. The stored row is read back through a fresh session, not from a return
value. Not covered: the HTTP route (its handler call is one line), and anything
served.
"""

from __future__ import annotations

import copy
import inspect
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import delete

from services.database.models import User
from services.database.session_factory import AsyncSessionFactory
from services.domain.models import Intent
from services.domain.user_preference_manager import UserPreferenceManager
from services.intent_service import intent_hooks
from services.intent_service.intent_hooks import IntentProcessingHooks
from services.intent_service.preference_handler import PreferenceDetectionHandler
from services.personality.conversation_analyzer import ConversationAnalyzer
from services.personality.preference_detection import (
    AUTO_APPLY_THRESHOLD,
    DetectionMethod,
    PreferenceDetectionResult,
    PreferenceDimension,
    PreferenceHint,
)
from services.shared_types import IntentCategory

SEEDED = {"existing_key": "untouched"}


@pytest_asyncio.fixture
async def db_user():
    uid = uuid.uuid4()
    tag = uid.hex[:12]
    async with AsyncSessionFactory.session_scope_fresh() as s:
        s.add(
            User(
                id=uid,
                username=f"unasked-2909-{tag}",
                email=f"unasked-2909-{tag}@test.local",
                is_active=True,
                is_verified=True,
                preferences=copy.deepcopy(SEEDED),
            )
        )
        await s.commit()
    # One setting the person already has, written the way the store writes it (each
    # value is kept as an item with its own fields, not as a bare value).
    await UserPreferenceManager().set_preference(
        key="timezone", value="Europe/Helsinki", user_id=uid, scope="user"
    )
    try:
        yield uid
    finally:
        async with AsyncSessionFactory.session_scope_fresh() as s:
            await s.execute(delete(User).where(User.id == uid))
            await s.commit()


async def _stored(uid) -> dict:
    """The account's whole preferences column, read through a fresh session."""
    async with AsyncSessionFactory.session_scope_fresh() as s:
        row = await s.get(User, uid)
        return copy.deepcopy(row.preferences)


def _intent(message: str) -> Intent:
    return Intent(category=IntentCategory.CONVERSATION, action="chat", original_message=message)


async def _turn(hooks: IntentProcessingHooks, uid, message: str, session_id: str) -> dict:
    return await hooks.on_intent_classified(
        user_id=str(uid), message=message, intent=_intent(message), session_id=session_id
    )


# The first two produce a suggestion on the chat path (0.5 each, Lead's run of
# 2026-12-29); the third produces none; the fourth stacks technical words.
TURNS = [
    "explain more please",
    "thanks so much, I really appreciate it, this is wonderful",
    "I want more detail: what's on my plate today?",
    "Tell me about the algorithm, architecture, database design, code implementation, "
    "and performance optimization framework",
]


@pytest.mark.asyncio
@pytest.mark.parametrize("message", TURNS)
async def test_a_chat_turn_leaves_the_stored_preferences_unchanged(db_user, message):
    """Acceptance row 1, and row 6's pin: whatever the analyzer detects, the store is the same after."""
    before = await _stored(db_user)
    # control: the seeded row is what we read
    assert before["existing_key"] == "untouched" and set(before["upm"]) == {"timezone"}

    result = await _turn(
        IntentProcessingHooks(PreferenceDetectionHandler()), db_user, message, "s-2909"
    )

    assert result["success"] is True
    assert result["preferences"] is not None  # control: detection ran, it did not fail closed
    assert await _stored(db_user) == before
    assert (
        await UserPreferenceManager().get_preference("timezone", user_id=db_user)
        == "Europe/Helsinki"
    )


@pytest.mark.asyncio
async def test_control_one_of_those_turns_does_produce_a_suggestion(db_user):
    """Without this the pin above could pass because nothing was ever detected."""
    result = await _turn(
        IntentProcessingHooks(PreferenceDetectionHandler()),
        db_user,
        "explain more please",
        "s-2909-control",
    )
    assert result["preferences"]["has_suggestions"] is True
    assert [h["dimension"] for h in result["preferences"]["hints"]] == ["technical_depth"]


@pytest.mark.asyncio
async def test_a_hint_at_the_old_auto_apply_score_is_still_not_written(db_user, monkeypatch):
    """The chat path's detectors cap at 0.7, so no real sentence reaches 0.9 today.

    The rule has to hold when one does (a new detector, a changed cap). The analyzer
    is made to return the exact hint the removed method used to write: explicit
    feedback at 0.95, present in ``auto_apply_hints``.
    """
    handler = PreferenceDetectionHandler()
    hint = PreferenceHint(
        id="hint_2909",
        user_id=str(db_user),
        dimension=PreferenceDimension.TECHNICAL,
        current_value="balanced",
        detected_value="detailed",
        confidence_score=0.95,
        detection_method=DetectionMethod.EXPLICIT_FEEDBACK,
        source_text="more detail",
    )
    assert hint.confidence_score >= AUTO_APPLY_THRESHOLD
    assert hint.is_ready_for_auto_apply() is True  # control: this is the old write's input

    def _analyze(user_id, message, current_profile):
        return PreferenceDetectionResult(
            hints=[hint], suggested_hints=[hint], auto_apply_hints=[hint]
        )

    monkeypatch.setattr(handler.analyzer, "analyze_message", _analyze)
    before = await _stored(db_user)

    result = await _turn(IntentProcessingHooks(handler), db_user, "more detail", "s-2909-high")

    assert result["preferences"]["has_suggestions"] is True  # control: the hint came through
    assert await _stored(db_user) == before
    assert (
        await UserPreferenceManager().get_preference("personality_technical_depth", user_id=db_user)
        is None
    )


@pytest.mark.asyncio
async def test_accepting_a_suggestion_writes_its_one_key_and_nothing_else(db_user):
    """Acceptance row 2, first half: the person's accept is what stores the setting."""
    handler = PreferenceDetectionHandler()
    result = await _turn(
        IntentProcessingHooks(handler), db_user, "explain more please", "s-2909-accept"
    )
    hint_id = result["preferences"]["hints"][0]["id"]
    before = await _stored(db_user)
    assert set(before["upm"]) == {"timezone"}  # nothing written by the turn itself

    confirmed = await handler.confirm_preference(
        user_id=str(db_user), session_id="s-2909-accept", hint_id=hint_id, accepted=True
    )

    assert confirmed["success"] is True
    assert confirmed["action"] == "accepted"
    after = await _stored(db_user)
    assert after["existing_key"] == "untouched"
    assert set(after["upm"]) == {"timezone", "personality_technical_depth"}
    assert after["upm"]["timezone"] == before["upm"]["timezone"]
    # A fresh manager is a restart: it reads what the accept stored.
    assert (
        await UserPreferenceManager().get_preference("personality_technical_depth", user_id=db_user)
        is not None
    )


@pytest.mark.asyncio
async def test_dismissing_a_suggestion_writes_nothing(db_user):
    """Acceptance row 2, second half, and row 6's second pin."""
    handler = PreferenceDetectionHandler()
    result = await _turn(
        IntentProcessingHooks(handler), db_user, "explain more please", "s-2909-dismiss"
    )
    hint_id = result["preferences"]["hints"][0]["id"]
    before = await _stored(db_user)

    dismissed = await handler.confirm_preference(
        user_id=str(db_user), session_id="s-2909-dismiss", hint_id=hint_id, accepted=False
    )

    assert dismissed == {"success": True, "action": "rejected", "hint_id": hint_id}
    assert await _stored(db_user) == before
    assert set(before["upm"]) == {"timezone"}


REMOVED_FROM_THE_HANDLER = (
    "apply_auto_preferences",
    "handle_message_analysis",
    "handle_response_analysis",
    "suggest_preferences",
    "_generate_suggestion_explanation",
)
REMOVED_FROM_THE_ANALYZER = ("analyze_response", "analyze_feedback")


@pytest.mark.parametrize("name", REMOVED_FROM_THE_HANDLER)
def test_the_handler_no_longer_has(name):
    assert not hasattr(PreferenceDetectionHandler, name)


@pytest.mark.parametrize("name", REMOVED_FROM_THE_ANALYZER)
def test_the_analyzer_no_longer_has(name):
    assert not hasattr(ConversationAnalyzer, name)


def test_control_the_handler_and_analyzer_keep_what_the_chat_path_uses():
    assert callable(PreferenceDetectionHandler.confirm_preference)
    assert callable(PreferenceDetectionHandler._store_hints_in_session)
    assert callable(ConversationAnalyzer.analyze_message)


def test_the_hook_names_no_store_write():
    """The hook may keep a suggestion for the session. It may not call a store write."""
    source = inspect.getsource(intent_hooks)
    assert "_store_hints_in_session" in source  # control: this is the hook's source
    for write in ("set_preference", "apply_preference_pattern", "apply_auto_preferences"):
        assert write not in source, write
