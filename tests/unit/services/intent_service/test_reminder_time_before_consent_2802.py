"""Issue 2802: a held reminder with its text and no time asks for the time, and the
time answer asks the yes/no question. Nothing is saved before the yes.

Served on beta ``01cdecd5a5`` (Web, mail 01MAJX9TCF8XPD81Z1GZH469FX): ``maybe remind me
to call mom`` got ``I'm not sure what you want changed, so I haven't done anything. Tell
me what to change.``

CXO's words for the time question (mail 01MAJTTJKY9PPN8JY8DD8B3FTX) and for the second
question and its decline (mail 01MAJY0787X6JZB59W8KZ552RW). Arch's ruling, Option A
(mail 01MAJXYPNV2NGBNVS349D196HW, the #2082 pattern): the consent gate held the turn,
an answer to "what time?" is not a yes, so the reminder's time carrier takes a
``consent_owed`` flag; with it set the time answer binds and asks, and never writes.
The direct road (``remind me to call mom`` then ``at 3pm``) still saves on the answer.

The yes road is the real ``run_confirm_pending_action_workflow``; only the storage
seam, the person's zone and the clock are replaced.
"""

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import pytest

from services.intent_service import temporal_utils
from services.intent_service.consent_gate import CONSENT_CHECK_KIND
from services.intent_service.destructive_confirm import CONFIRM_PENDING_ACTION_WORKFLOW
from services.intent_service.todo_handlers import (
    CLARIFY_REMINDER_TIME_WORKFLOW,
    REMINDER_CONSENT_DECLINE,
    REMINDER_TIME_CONSENT_OWED_KEY,
    REMINDER_TIME_QUESTION_KIND,
    build_reminder_time_offer,
    handle_reminder_time_turn,
)
from services.intent_service.workflow_entries import run_confirm_pending_action_workflow
from services.intent_service.write_confirm_words import (
    NOT_SURE_STATEMENT,
    REMINDER_TIME_BEFORE_CONSENT_QUESTION,
    WRITE_ASK_BOUND_KEY,
)
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _USER,
    _service,
)
from tests.unit.services.intent_service.test_write_confirm_words_2304 import (
    _ask,
    _Offers,
    _service_stub,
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
ANSWER = "tomorrow at 3pm"


@pytest.fixture
def clock(monkeypatch):
    import services.utils.user_timezone as tz_mod

    monkeypatch.setattr(temporal_utils, "_anchor_now", lambda tz=None: WEDNESDAY)
    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value=PACIFIC))


@pytest.fixture
def stored(monkeypatch):
    """Every ``create_todo`` the service is asked to make, with its keyword values."""
    from services.todo.todo_management_service import TodoManagementService

    calls = []

    async def _create(self, user_id, text, priority="medium", **kwargs):
        calls.append({"text": text, **kwargs})
        return MagicMock(id="t-2802", text=text, priority=priority, completed=False)

    monkeypatch.setattr(TodoManagementService, "create_todo", _create)
    return calls


class _BrokenOffers:
    """A store whose error text quotes the record, as a database error can."""

    def set_pending_offer(self, session_id, offer, user_id=None):
        raise RuntimeError(f"store down while writing {offer!r}")


def _time_turn_service(offers=None):
    """The seam double the time turn needs: an offer store and a recording to-do service."""
    todo_service = MagicMock()
    todo_service.create_todo = AsyncMock(return_value=SimpleNamespace(id="t-2802", text="x"))
    return SimpleNamespace(
        workflow_offer_service=offers if offers is not None else _Offers(),
        todo_handlers=SimpleNamespace(todo_service=todo_service),
    )


def _owed_offer():
    return build_reminder_time_offer("call mom", _USER, question=TIME_QUESTION, consent_owed=True)


async def _answer(service, offer, text=ANSWER, user=_USER):
    return await handle_reminder_time_turn(
        offer, text, session_id="s-2802", user_id=user, intent_service=service
    )


# --- the words ------------------------------------------------------------------------


def test_the_words_are_cxos_word_for_word():
    assert REMINDER_TIME_BEFORE_CONSENT_QUESTION.format(text="call mom") == TIME_QUESTION
    assert REMINDER_CONSENT_DECLINE == CXO_DECLINE


# --- the first question: the builder asks for the time and arms the carrier --------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [SERVED, "remind me to call mom", "I'd like you to remind me to call mom"],
)
async def test_a_held_reminder_with_text_and_no_time_asks_for_the_time(message):
    offers = _Offers()
    ask = await _ask("create_reminder", message, session_id="s-2802", service=_service_stub(offers))
    assert ask.reply == TIME_QUESTION
    assert ask.armed is True
    assert ask.words is None  # no yes/no is armed for a reminder with no time
    assert len(offers.armed) == 1
    session_id, offer, user_id = offers.armed[0]
    assert session_id == "s-2802" and user_id == _USER
    assert offer["workflow_type"] == CLARIFY_REMINDER_TIME_WORKFLOW
    assert offer["question"] == TIME_QUESTION  # what is stored is what was said
    payload = offer["pending_action"]
    assert payload["kind"] == REMINDER_TIME_QUESTION_KIND
    assert payload["task_text"] == "call mom"
    assert payload[REMINDER_TIME_CONSENT_OWED_KEY] is True


@pytest.mark.asyncio
async def test_with_nowhere_to_hold_the_answer_it_is_not_asked():
    offers = _Offers()
    ask = await _ask("create_reminder", SERVED, session_id=None, service=_service_stub(offers))
    assert ask.reply == NOT_SURE_STATEMENT
    assert ask.armed is False
    assert offers.armed == []


@pytest.mark.asyncio
async def test_if_the_time_question_cannot_be_armed_it_is_not_asked():
    """Arch: a "what time?" with no carrier would send the answer to the router with
    nothing bound, so the statement is said instead. The log line carries the error's
    type and the session, never its text (the failing call holds the task text)."""
    from structlog.testing import capture_logs

    with capture_logs() as logs:
        ask = await _ask(
            "create_reminder", SERVED, session_id="s-2802", service=_service_stub(_BrokenOffers())
        )
    assert ask.reply == NOT_SURE_STATEMENT
    assert ask.armed is False
    assert ask.words is None
    line = [entry for entry in logs if entry["event"] == "reminder_time_before_consent_arm_failed"]
    assert len(line) == 1
    assert line[0]["error_type"] == "RuntimeError"
    assert line[0]["session_id"] == "s-2802"
    assert "error" not in line[0]
    assert "call mom" not in repr(line[0])


@pytest.mark.asyncio
async def test_a_reminder_that_says_its_time_still_asks_the_yes_no_question_at_once(clock):
    offers = _Offers()
    ask = await _ask(
        "create_reminder",
        "maybe remind me to call mom tomorrow at 3pm",
        session_id="s-2802",
        service=_service_stub(offers),
    )
    assert ask.reply is None
    assert ask.words.question == BOUND_QUESTION
    assert ask.words.decline is None  # that road's decline is unchanged
    assert offers.armed == []


# --- the carrier record -----------------------------------------------------------------


def test_the_direct_roads_record_is_unchanged():
    assert build_reminder_time_offer("buy milk", _USER, question="When?") == {
        "workflow_type": CLARIFY_REMINDER_TIME_WORKFLOW,
        "question": "When?",
        "pending_action": {
            "kind": REMINDER_TIME_QUESTION_KIND,
            "action": "create_reminder",
            "task_text": "buy milk",
            "user_id": _USER,
            "summary": 'set a reminder for "buy milk"',
        },
        "decline_message": "Okay — I haven't set that reminder. Nothing was saved.",
    }


def test_the_flag_is_the_only_difference_on_the_held_road():
    direct = build_reminder_time_offer("call mom", _USER, question=TIME_QUESTION)
    owed = _owed_offer()
    assert owed["pending_action"].pop(REMINDER_TIME_CONSENT_OWED_KEY) is True
    assert owed == direct


# --- the time answer: binds and asks, writes nothing ------------------------------------


@pytest.mark.asyncio
async def test_with_consent_owed_the_time_answer_asks_the_bound_question_and_saves_nothing(clock):
    service = _time_turn_service()
    result = await _answer(service, _owed_offer())
    assert result["message"] == BOUND_QUESTION
    assert "just do things directly" not in result["message"]  # CXO: no mode line here
    assert "like usual" not in result["message"]
    assert result["requires_clarification"] is True
    assert result["intent_data"]["reminder_consent_question_pending"] is True
    assert "reminder_saved" not in result["intent_data"]
    service.todo_handlers.todo_service.create_todo.assert_not_awaited()

    assert len(service.workflow_offer_service.armed) == 1
    _, offer, user_id = service.workflow_offer_service.armed[0]
    assert user_id == _USER
    assert offer["workflow_type"] == CONFIRM_PENDING_ACTION_WORKFLOW
    assert offer["question"] == BOUND_QUESTION
    assert offer["decline_message"] == CXO_DECLINE
    payload = offer["pending_action"]
    assert payload["kind"] == CONSENT_CHECK_KIND
    assert payload["action"] == "create_reminder"
    bound = payload["intent"].context[WRITE_ASK_BOUND_KEY]
    assert bound["op"] == "create_reminder"
    assert bound["text"] == "call mom"
    assert bound["when"] == "tomorrow at 3pm"
    assert datetime.fromisoformat(bound["when_at"]).astimezone(ZoneInfo(PACIFIC)) == datetime(
        2026, 12, 24, 15, 0, tzinfo=ZoneInfo(PACIFIC)
    )


@pytest.mark.asyncio
async def test_the_direct_road_still_saves_on_the_time_answer(clock):
    service = _time_turn_service()
    direct = build_reminder_time_offer("call mom", _USER, question="When should I remind you?")
    result = await _answer(service, direct)
    assert result["intent_data"]["reminder_saved"] is True
    service.todo_handlers.todo_service.create_todo.assert_awaited_once()
    assert service.todo_handlers.todo_service.create_todo.await_args.kwargs["text"] == "call mom"
    assert service.workflow_offer_service.armed == []


@pytest.mark.asyncio
async def test_if_the_yes_no_question_cannot_be_armed_nothing_is_saved(clock):
    from structlog.testing import capture_logs

    service = _time_turn_service(_BrokenOffers())
    with capture_logs() as logs:
        result = await _answer(service, _owed_offer())
    assert result["message"] == BOUND_QUESTION  # still asked; a failure costs a turn
    assert result["intent_data"]["reminder_consent_question_pending"] is False
    assert "reminder_saved" not in result["intent_data"]
    service.todo_handlers.todo_service.create_todo.assert_not_awaited()
    line = [entry for entry in logs if entry["event"] == "reminder_time_consent_confirm_arm_failed"]
    assert len(line) == 1
    assert line[0]["error_type"] == "RuntimeError"
    assert line[0]["session_id"] == "s-2802"
    assert "error" not in line[0]  # the type, never the error's text
    assert "call mom" not in repr(line[0])


@pytest.mark.asyncio
@pytest.mark.parametrize("text", ["never mind", "no", "hmm, not sure yet"])
async def test_with_consent_owed_an_answer_that_is_no_time_saves_nothing(clock, text):
    service = _time_turn_service()
    await _answer(service, _owed_offer(), text=text)
    service.todo_handlers.todo_service.create_todo.assert_not_awaited()
    for _, offer, _ in service.workflow_offer_service.armed:
        assert offer["workflow_type"] != CONFIRM_PENDING_ACTION_WORKFLOW  # no yes/no for no time


@pytest.mark.asyncio
async def test_with_consent_owed_another_persons_answer_is_refused(clock):
    service = _time_turn_service()
    result = await _answer(service, _owed_offer(), user="00000000-0000-4000-8000-000000002802")
    assert result["intent_data"]["principal_mismatch"] is True
    service.todo_handlers.todo_service.create_todo.assert_not_awaited()
    assert service.workflow_offer_service.armed == []


# --- the whole road: 0 written until yes, yes writes 1, no writes 0 ---------------------


async def _to_the_bound_question():
    """Turn 1 (the builder) and turn 2 (the time answer). Returns the armed yes/no record."""
    first = _Offers()
    ask = await _ask("create_reminder", SERVED, session_id="s-2802", service=_service_stub(first))
    assert ask.reply == TIME_QUESTION
    second = _time_turn_service()
    result = await _answer(second, first.armed[0][1])
    assert result["message"] == BOUND_QUESTION
    second.todo_handlers.todo_service.create_todo.assert_not_awaited()
    return second.workflow_offer_service.armed[0][1]


@pytest.mark.asyncio
async def test_yes_on_the_bound_question_saves_the_one_reminder_it_showed(clock, stored):
    offer = await _to_the_bound_question()
    assert stored == []  # two turns in, nothing written
    intent = offer["pending_action"]["intent"]
    bound = dict(intent.context[WRITE_ASK_BOUND_KEY])
    # The yes writes the bound values and reads no message again (Arch): a message
    # that says something else changes nothing that is stored.
    intent.original_message = "remind me to feed the cat in 2 hours"
    intent.context["original_message"] = intent.original_message
    service = _service(category="execution", action="create_reminder")
    await run_confirm_pending_action_workflow(
        "s-2802",
        _USER,
        context={"pending_action": offer["pending_action"], "intent_service": service},
    )
    assert len(stored) == 1
    assert stored[0]["text"] == "call mom"
    at = datetime(2026, 12, 24, 15, 0, tzinfo=ZoneInfo(PACIFIC))
    assert stored[0]["reminder_date"] == at
    assert stored[0]["due_date"] == at
    assert stored[0]["text"] == bound["text"]
    assert stored[0]["reminder_date"] == datetime.fromisoformat(bound["when_at"])


@pytest.mark.asyncio
async def test_no_on_the_bound_question_saves_nothing_and_says_cxos_decline(clock, stored):
    offer = await _to_the_bound_question()
    # A no never reaches the confirmed road: the offer seam says the record's decline.
    assert offer["decline_message"] == CXO_DECLINE
    assert stored == []
