"""Issue 2802, the whole road through ``process_intent``: the three turns a person
types, with the router's reading of the first pinned (no model call) and the storage
seam, the person's zone and the clock replaced.

Served on beta ``79ea92b537`` (Web, mail 01MAK4B84CKQSYMSDMVA4C1H6P): these three
chats gave these replies. The pins in ``test_reminder_time_before_consent_2802.py``
call the builder, the time turn and the confirm workflow directly; these go through
the chat entry point, so the offer seam between the turns is the real one.
"""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import pytest

from services.intent_service import temporal_utils
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _USER,
    _service,
    boundary,
)

PACIFIC = "America/Los_Angeles"
WEDNESDAY = datetime(2026, 12, 23, 10, 0, tzinfo=ZoneInfo(PACIFIC))
SERVED = "maybe remind me to call mom"
TIME_QUESTION = (
    'What time should I remind you about "call mom"? '
    "For example: 'at 3pm tomorrow' or 'in 2 hours'."
)
BOUND_QUESTION = 'Set a reminder "call mom" for tomorrow at 3pm? (yes/no)'
CXO_DECLINE = "Okay — I won't set that reminder. Nothing has been saved."


@pytest.fixture
def road(boundary, monkeypatch):  # noqa: F811
    """A service whose router read the first message as ``create_reminder`` (main's
    reading on 2026-12-23), and the list of every row the turns stored."""
    import services.utils.user_timezone as tz_mod
    from services.intent_service import inversion_live
    from services.intent_service import inversion_router as ir
    from services.intent_service.inversion_router import RoutingDecision
    from services.todo.todo_management_service import TodoManagementService

    stored = []

    async def _create(self, user_id, text, priority="medium", **kwargs):
        stored.append({"text": text, **kwargs})
        return MagicMock(id="t-2802", text=text, priority=priority, completed=False)

    async def _route(message, session_state=None, **kwargs):
        return RoutingDecision(
            outcome="operation",
            operation="create_reminder",
            confidence=0.95,
            args={"text": "call mom"},
        )

    monkeypatch.setattr(TodoManagementService, "create_todo", _create)
    monkeypatch.setattr(temporal_utils, "_anchor_now", lambda tz=None: WEDNESDAY)
    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value=PACIFIC))
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "create_reminder")
    monkeypatch.setattr(ir, "route", _route)
    return _service(category="execution", action="create_reminder"), stored


async def _say(service, message, sid):
    return await service.process_intent(message=message, session_id=sid, user_id=_USER)


@pytest.mark.asyncio
async def test_two_turns_in_the_yes_no_is_asked_and_nothing_is_stored(road):
    service, stored = road
    first = await _say(service, SERVED, "e2e-2802-a")
    assert first.message == TIME_QUESTION
    assert stored == []
    second = await _say(service, "tomorrow at 3pm", "e2e-2802-a")
    assert second.message == BOUND_QUESTION  # no mode line above it
    assert stored == []


@pytest.mark.asyncio
async def test_yes_stores_the_one_reminder_the_question_showed(road):
    service, stored = road
    await _say(service, SERVED, "e2e-2802-b")
    await _say(service, "tomorrow at 3pm", "e2e-2802-b")
    assert stored == []
    third = await _say(service, "yes", "e2e-2802-b")
    assert len(stored) == 1
    assert stored[0]["text"] == "call mom"
    at = datetime(2026, 12, 24, 15, 0, tzinfo=ZoneInfo(PACIFIC))
    assert stored[0]["reminder_date"] == at
    assert stored[0]["due_date"] == at
    assert third.message.startswith("Reminder saved: **call mom** (scheduled for tomorrow at 3pm).")


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["no", "never mind"])
async def test_no_and_never_mind_store_nothing_and_say_cxos_decline(road, answer):
    service, stored = road
    await _say(service, SERVED, f"e2e-2802-c-{answer}")
    await _say(service, "tomorrow at 3pm", f"e2e-2802-c-{answer}")
    third = await _say(service, answer, f"e2e-2802-c-{answer}")
    assert third.message == CXO_DECLINE
    assert stored == []
