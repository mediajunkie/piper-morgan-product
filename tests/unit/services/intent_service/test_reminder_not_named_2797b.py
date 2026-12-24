"""Issue 2797 part (b) (CXO, mail 01MAJP7Q72T0JE0XPE44EFAE2B; Web's served read on beta
``e34baeb1ef``, mail 01MAJM3HG9ZHPVM0GTCGED5RV1).

Served: ``tomorrow, add a to-do to buy milk`` got ``I'm not sure what you want changed,
so I haven't done anything. Tell me what to change.`` The router had read the phrase as
``create_reminder`` (6 of 6 on main, 2026-12-23), and the reminder question builder's
own extractor finds no reminder text in a sentence that says ``add a to-do``, so the
generic line was all that could be said.

CXO's words for that road only: the reply names the operation the router chose, says
nothing was set, and offers both ways out. It fires only when the reminder builder's
extractor finds no text. No code reads the person's words to choose it, nothing is
armed, and nothing is written. Every other road keeps the generic line.
"""

from unittest.mock import MagicMock

import pytest

from services.intent_service.write_confirm_words import (
    NOT_SURE_STATEMENT,
    REMINDER_NOT_NAMED_STATEMENT,
    WRITE_ASK_BOUND_KEY,
)
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _USER,
    _service,
    boundary,
)
from tests.unit.services.intent_service.test_write_confirm_words_2304 import (
    _ask,
    _Offers,
    _service_stub,
)

CXO_WORDS = (
    "I couldn't tell what the reminder should say, so I haven't set anything. "
    "Tell me what to remind you about, for example 'remind me to call the dentist "
    "tomorrow', or say 'add a to-do to …' if you meant a to-do."
)
SERVED_DATE_FIRST = "tomorrow, add a to-do to buy milk"
SERVED_BY_FRIDAY = "by Friday, add a to-do to send the invoice"


def test_the_words_are_cxos_word_for_word():
    assert REMINDER_NOT_NAMED_STATEMENT == CXO_WORDS
    assert "?" not in REMINDER_NOT_NAMED_STATEMENT  # a statement: nothing to say yes to
    assert REMINDER_NOT_NAMED_STATEMENT != NOT_SURE_STATEMENT


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        SERVED_DATE_FIRST,  # a time word, and no reminder text
        SERVED_BY_FRIDAY,  # no time word the handler family knows, and no reminder text
        "add a to-do to buy milk",  # a plain to-do sentence the router read as a reminder
    ],
)
async def test_a_reminder_with_no_reminder_text_says_cxos_words_and_arms_nothing(message):
    offers = _Offers()
    ask = await _ask(
        "create_reminder", message, session_id="s-2797b", service=_service_stub(offers)
    )
    assert ask.reply == CXO_WORDS
    assert ask.words is None
    assert ask.armed is False
    assert ask.passthrough is False
    assert offers.armed == []


@pytest.mark.asyncio
async def test_nothing_is_bound_for_a_later_yes():
    from services.domain.models import Intent
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows
    from services.intent_service.write_confirm_words import WriteAskRequest, resolve_write_ask
    from services.shared_types import IntentCategory

    register_default_workflows()
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="create_reminder",
        confidence=0.9,
        original_message=SERVED_DATE_FIRST,
        context={"original_message": SERVED_DATE_FIRST},
    )
    ask = await resolve_write_ask(
        get_action_workflows()["create_reminder"],
        WriteAskRequest(
            intent=intent,
            message=SERVED_DATE_FIRST,
            intent_service=_service_stub(),
            session_id="s-2797b-bound",
            user_id=_USER,
        ),
    )
    assert ask.reply == CXO_WORDS
    assert not (intent.context or {}).get(WRITE_ASK_BOUND_KEY)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        "remind me to call mom",
        "set a reminder to water the fern",
    ],
)
async def test_a_reminder_with_text_and_no_time_is_not_this_road(message):
    """Reminder text and no time. Until issue 2802 this got the generic line; it now
    asks for the time (pinned in test_reminder_time_before_consent_2802.py). Either
    way it is never this file's sentence."""
    ask = await _ask("create_reminder", message, session_id="s-2797b", service=_service_stub())
    assert ask.reply != CXO_WORDS
    assert ask.reply.startswith("What time should I remind you about ")
    assert ask.words is None


@pytest.mark.asyncio
async def test_a_reminder_with_text_and_a_time_still_asks_its_question():
    ask = await _ask(
        "create_reminder",
        "remind me to call mom tomorrow at 3pm",
        session_id="s-2797b",
        service=_service_stub(),
    )
    assert ask.reply is None
    assert ask.words is not None
    assert ask.words.question == 'Set a reminder "call mom" for tomorrow at 3pm? (yes/no)'


@pytest.mark.asyncio
async def test_an_empty_message_keeps_the_generic_line():
    ask = await _ask("create_reminder", "", session_id="s-2797b", service=_service_stub())
    assert ask.reply == NOT_SURE_STATEMENT


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "action,message",
    [
        ("archive_project", "archive"),
        ("link_repo", "link it up"),
    ],
)
async def test_other_builders_keep_the_generic_line(action, message):
    ask = await _ask(action, message, session_id="s-2797b", service=_service_stub())
    assert ask.reply == NOT_SURE_STATEMENT


# --- the whole turn, through the real process_intent, the router's reply pinned ---------


@pytest.mark.asyncio
async def test_whole_turn_the_served_phrase_gets_cxos_words_and_writes_nothing(
    boundary, monkeypatch
):
    """The router reading is pinned to what main's router gave for this phrase on
    2026-12-23 (``create_reminder``, ``text`` buy milk, ``time`` tomorrow). No model
    call. The reply is CXO's sentence whole, and no reminder or to-do is stored."""
    from services.intent_service import inversion_live
    from services.intent_service import inversion_router as ir
    from services.intent_service.inversion_router import RoutingDecision
    from services.todo.todo_management_service import TodoManagementService

    async def _route(message, session_state=None, **kwargs):
        return RoutingDecision(
            outcome="operation",
            operation="create_reminder",
            confidence=0.95,
            args={"text": "buy milk", "time": "tomorrow"},
        )

    created = MagicMock()
    monkeypatch.setattr(TodoManagementService, "create_todo", created)
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "create_reminder")
    monkeypatch.setattr(ir, "route", _route)
    service = _service(category="execution", action="create_reminder")
    result = await service.process_intent(
        message=SERVED_DATE_FIRST, session_id="e2e-2797b", user_id=_USER
    )
    assert result.message == CXO_WORDS
    created.assert_not_called()
