"""Issue 2809: the small call that reads whether a reply answers the reminder's task question.

Concept: docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md (choice 2).

What these pins hold:
- the call is given the question's fixed words and the person's message, and nothing else;
- the reply is read strictly: one JSON object, one key, one of four labels;
- every failure gives no label, with no retry, and no log line carries a text;
- the carrier does not make the call while ``SERVED`` is False, so today's path is
  what runs (bar row 2-H);
- with ``SERVED`` on, each label takes the path Arch's seam names, in words the
  carrier already uses (bar row 2-I), and no label alone writes anything.

Layer: the module's own functions with a stand-in model client, and
``handle_reminder_task_turn`` at its seam with the router stubbed. No model is called.
Not covered here: what a real model answers (the measured run), and anything served.
"""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
import structlog

from services.ethics.output_filter import Profile, profile_for
from services.intent_service import inversion_router as ir
from services.intent_service import reminder_answer_check as rar
from services.intent_service import todo_handlers
from services.intent_service.inversion_router import RoutingDecision
from services.intent_service.soft_invocation import WorkflowOfferService
from services.intent_service.todo_handlers import (
    _TASK_REASK_TAIL,
    REMINDER_TASK_ASK,
    REMINDER_TIME_QUESTION_KIND,
    build_reminder_task_offer,
    handle_reminder_task_turn,
)
from services.llm.config import MODEL_CONFIGS
from services.llm.request_key import LLMKeyRequiredError
from services.llm.spend_cap import SpendCapReached, SpendCapUncounted

USER = "3f7b8a52-2809-4b00-9e00-000000002809"
QUESTION = REMINDER_TASK_ASK


class _UnnamedFailure(Exception):
    """A failure no list names: the contract is that any failure gives no label."""


def _reply(label):
    return json.dumps({"label": label})


def _llm(reply=None, *, raises=None):
    complete = AsyncMock(return_value=reply, side_effect=raises)
    return SimpleNamespace(complete=complete)


# --- the fixed question ---------------------------------------------------------------


def test_the_question_is_the_words_the_carrier_has_always_asked():
    assert REMINDER_TASK_ASK == (
        "I didn't catch what you'd like to be reminded about. "
        "Tell me the task (for example: 'review the beta notes'), "
        "or give me the whole thing — 'remind me to check in with "
        "the team in 2 hours'."
    )


# --- strict reading -------------------------------------------------------------------


@pytest.mark.parametrize("label", rar.LABELS)
def test_each_of_the_four_labels_parses(label):
    assert rar.parse_label(_reply(label)) == label
    assert rar.parse_label(f"```json\n{_reply(label)}\n```") == label


@pytest.mark.parametrize(
    "reply",
    [
        "ANSWER",
        "",
        "{}",
        '{"label": "answer"}',
        '{"label": "MAYBE"}',
        '{"label": null}',
        '{"label": ["ANSWER"]}',
        '{"label": "ANSWER", "why": "it is a task"}',
        '{"labels": "ANSWER"}',
        '["ANSWER"]',
        'The label is {"label": "ANSWER"}',
    ],
)
def test_anything_that_is_not_exactly_one_label_is_refused(reply):
    with pytest.raises((ValueError, json.JSONDecodeError)):
        rar.parse_label(reply)


# --- what the call is given -----------------------------------------------------------


@pytest.mark.asyncio
async def test_the_call_is_given_the_question_and_the_message_and_nothing_else():
    llm = _llm(_reply(rar.LABEL_ANSWER))

    reading = await rar.read_reminder_answer(
        QUESTION, "  call the dentist  ", llm_service=llm, user_id=USER
    )

    assert reading.label == rar.LABEL_ANSWER
    llm.complete.assert_awaited_once()
    kwargs = llm.complete.await_args.kwargs
    assert set(kwargs) == {"task_type", "prompt", "system", "response_format", "user_id", "served"}
    assert kwargs["task_type"] == "reminder_answer_check"
    assert kwargs["system"] == rar.REMINDER_ANSWER_SYSTEM_PROMPT
    assert kwargs["prompt"] == (
        f"Assistant's question: {QUESTION}\nPerson's message: call the dentist"
    )
    assert kwargs["user_id"] == USER
    assert kwargs["response_format"] == {"type": "json_object"}


def test_the_system_prompt_holds_no_row_of_the_measured_sample():
    """The prompt's examples must not be the test's own rows (they once were: two of the
    first draft's three examples were rows of CXO's answer set)."""
    import importlib.util
    from pathlib import Path

    repo = Path(__file__).resolve().parents[4]
    spec = importlib.util.spec_from_file_location(
        "reminder_answer_check_run_2809", repo / "scripts/reminder_answer_check_run_2809.py"
    )
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)
    rows = [text for pairs in run.load_rows().values() for _id, text in pairs]
    assert len(rows) == 73  # control: the sample was read
    prompt = rar.REMINDER_ANSWER_SYSTEM_PROMPT.lower()
    quoted = [text for text in rows if f'"{text.lower()}"' in prompt]
    assert quoted == []
    for text in rows:
        if len(text.split()) >= 2:  # one-word rows ("no", "taxes") are ordinary words
            assert text.lower() not in prompt, text


def test_the_system_prompt_names_the_four_labels_and_no_ability():
    prompt = rar.REMINDER_ANSWER_SYSTEM_PROMPT
    for label in rar.LABELS:
        assert f'{{"label": "{label}"}}' in prompt
    # No operation name from the router's catalog: the call never sees the abilities.
    for name in ("create_todo", "create_reminder", "list_todos", "list_reminders"):
        assert name not in prompt


@pytest.mark.asyncio
@pytest.mark.parametrize("message,question", [("", QUESTION), ("   ", QUESTION), ("buy milk", "")])
async def test_an_empty_text_makes_no_call(message, question):
    llm = _llm(_reply(rar.LABEL_ANSWER))
    reading = await rar.read_reminder_answer(question, message, llm_service=llm, user_id=USER)
    assert reading.label is None
    llm.complete.assert_not_awaited()


@pytest.mark.asyncio
async def test_no_client_makes_no_call_and_no_label():
    reading = await rar.read_reminder_answer(QUESTION, "buy milk", llm_service=None, user_id=USER)
    assert reading.label is None


# --- failures -------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "raises,error_class",
    [
        (LLMKeyRequiredError("no key"), "LLMKeyRequiredError"),
        (RuntimeError("all providers failed"), "RuntimeError"),
        (asyncio.TimeoutError(), "TimeoutError"),
        (TypeError("bad"), "TypeError"),
        # Arch's condition (mail 01MB3XSYD29JD9HZ272CBN04P7): the spend cap's errors are
        # plain Exceptions the client re-raises as they are, and so is anything unnamed.
        (SpendCapReached("at the cap"), "SpendCapReached"),
        (SpendCapUncounted("not counted"), "SpendCapUncounted"),
        (_UnnamedFailure("anything else"), "_UnnamedFailure"),
    ],
)
async def test_a_failed_call_gives_no_label_and_is_not_retried(raises, error_class):
    llm = _llm(raises=raises)
    reading = await rar.read_reminder_answer(QUESTION, "buy milk", llm_service=llm, user_id=USER)
    assert reading.label is None
    assert reading.error_class == error_class
    assert llm.complete.await_count == 1


@pytest.mark.asyncio
async def test_cancellation_is_not_swallowed():
    """A cancelled turn must stay cancelled: the catch is of Exception, never BaseException."""
    llm = _llm(raises=asyncio.CancelledError())
    with pytest.raises(asyncio.CancelledError):
        await rar.read_reminder_answer(QUESTION, "buy milk", llm_service=llm, user_id=USER)


@pytest.mark.asyncio
@pytest.mark.parametrize("reply", ["ANSWER", '{"label": "SURE"}', "I think it is an answer."])
async def test_a_reply_that_is_not_a_label_gives_no_label_and_is_not_retried(reply):
    llm = _llm(reply)
    reading = await rar.read_reminder_answer(QUESTION, "buy milk", llm_service=llm, user_id=USER)
    assert reading.label is None
    assert llm.complete.await_count == 1


@pytest.mark.asyncio
async def test_a_slow_call_is_cut_off_at_the_hard_timeout(monkeypatch):
    monkeypatch.setattr(rar, "READ_TIMEOUT_SECONDS", 0.05)

    async def _slow(**_kwargs):
        await asyncio.sleep(5)
        return _reply(rar.LABEL_ANSWER)

    reading = await rar.read_reminder_answer(
        QUESTION, "buy milk", llm_service=SimpleNamespace(complete=_slow), user_id=USER
    )
    assert reading.label is None
    assert reading.error_class == "TimeoutError"
    assert reading.latency_ms is not None and reading.latency_ms < 2000


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "llm",
    [
        _llm(_reply(rar.LABEL_OTHER)),
        _llm("not a label at all: zebra-reply-text"),
        _llm(raises=RuntimeError("zebra-error-text")),
    ],
)
async def test_no_log_line_carries_the_message_the_question_or_the_reply(llm):
    message = "quokka-message-text call the dentist"
    with structlog.testing.capture_logs() as logs:
        await rar.read_reminder_answer(QUESTION, message, llm_service=llm, user_id=USER)
    assert logs  # control: the call did log
    rendered = json.dumps(logs, default=str)
    for secret in ("quokka-message-text", "zebra-reply-text", "zebra-error-text", "beta notes"):
        assert secret not in rendered


# --- registration ---------------------------------------------------------------------


def test_the_task_has_its_own_name_config_and_profile():
    assert rar.TASK_TYPE == "reminder_answer_check"
    assert rar.TASK_TYPE != ir.TASK_TYPE
    assert MODEL_CONFIGS[rar.TASK_TYPE] == {
        "model_tier": "light",
        "temperature": 0.1,
        "max_tokens": 30,
    }
    assert profile_for(rar.TASK_TYPE) == Profile.STRUCTURED


def test_it_is_not_served():
    assert rar.SERVED is False


# --- the carrier ----------------------------------------------------------------------


def _service(llm=None):
    return SimpleNamespace(
        workflow_offer_service=WorkflowOfferService(),
        todo_handlers=SimpleNamespace(todo_service=None),
        intent_classifier=SimpleNamespace(_llm=llm),
    )


def _offer():
    return build_reminder_task_offer("set a reminder: check the oven", USER, question=QUESTION)


def _route_returns(monkeypatch, decision, calls):
    async def _route(message, session_state=None, **kwargs):
        calls.append(message)
        return decision

    monkeypatch.setattr(ir, "route", _route)


async def _turn(service, message, session_id):
    return await handle_reminder_task_turn(
        _offer(), message, session_id=session_id, user_id=USER, intent_service=service
    )


def _bound_task(service, session_id):
    stored = service.workflow_offer_service.peek_pending_offer(session_id)
    if not stored or stored["pending_action"]["kind"] != REMINDER_TIME_QUESTION_KIND:
        return None
    return stored["pending_action"]["task_text"]


REASK = f"No reminder has been saved yet — I still need to know what it's for. {_TASK_REASK_TAIL}"


@pytest.mark.asyncio
async def test_while_not_served_the_carrier_never_makes_the_call(monkeypatch):
    """Bar row 2-H: today's path, with the model client untouched."""
    llm = _llm(_reply(rar.LABEL_OTHER))
    calls = []
    _route_returns(monkeypatch, RoutingDecision(outcome="none"), calls)
    service = _service(llm)

    result = await _turn(service, "buy milk", "s-2809-off")

    llm.complete.assert_not_awaited()
    assert calls == ["buy milk"]  # the router consult ran, as today
    assert "**buy milk**" in result["message"]
    assert _bound_task(service, "s-2809-off") == "buy milk"


@pytest.mark.asyncio
async def test_answer_binds_and_the_router_is_not_asked(monkeypatch):
    monkeypatch.setattr(rar, "SERVED", True)
    calls = []
    # The router would release this as a command (the fault behind issue 2780).
    _route_returns(
        monkeypatch,
        RoutingDecision(outcome="operation", operation="create_todo", confidence=1.0),
        calls,
    )
    service = _service(_llm(_reply(rar.LABEL_ANSWER)))

    result = await _turn(service, "buy milk", "s-2809-answer")

    assert calls == []
    assert "**buy milk**" in result["message"]
    assert _bound_task(service, "s-2809-answer") == "buy milk"
    # Nothing is saved on the label: the carrier chains to the time question.
    assert result["intent_data"].get("reminder_saved") is not True


@pytest.mark.asyncio
async def test_other_with_a_command_releases_as_today(monkeypatch):
    monkeypatch.setattr(rar, "SERVED", True)
    calls = []
    _route_returns(
        monkeypatch,
        RoutingDecision(outcome="operation", operation="list_todos_query", confidence=0.95),
        calls,
    )
    service = _service(_llm(_reply(rar.LABEL_OTHER)))

    result = await _turn(service, "show my to-dos", "s-2809-other-release")

    assert result is None  # released to normal routing
    assert calls == ["show my to-dos"]
    assert _bound_task(service, "s-2809-other-release") is None


@pytest.mark.asyncio
async def test_other_is_never_bound_even_when_the_router_names_no_command(monkeypatch):
    """The fault behind issue 2782: a conversational reply stored as the task."""
    monkeypatch.setattr(rar, "SERVED", True)
    calls = []
    _route_returns(monkeypatch, RoutingDecision(outcome="none"), calls)
    service = _service(_llm(_reply(rar.LABEL_OTHER)))

    result = await _turn(service, "hmm, let me think", "s-2809-other-none")

    assert calls == ["hmm, let me think"]
    assert result["message"] == REASK
    assert _bound_task(service, "s-2809-other-none") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("label", [rar.LABEL_BOTH, rar.LABEL_UNCLEAR])
async def test_both_and_unclear_ask_again_without_the_router(monkeypatch, label):
    monkeypatch.setattr(rar, "SERVED", True)
    calls = []
    _route_returns(monkeypatch, RoutingDecision(outcome="none"), calls)
    service = _service(_llm(_reply(label)))

    result = await _turn(service, "call mom, and what's on my list", "s-2809-reask")

    assert calls == []
    assert result["message"] == REASK
    assert _bound_task(service, "s-2809-reask") is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "llm",
    [
        _llm(raises=RuntimeError("down")),
        _llm(raises=LLMKeyRequiredError("no key")),
        _llm("not a label"),
        None,
    ],
)
async def test_a_failed_read_runs_todays_path_unchanged(monkeypatch, llm):
    monkeypatch.setattr(rar, "SERVED", True)
    calls = []
    _route_returns(monkeypatch, RoutingDecision(outcome="none"), calls)
    service = _service(llm)

    result = await _turn(service, "buy milk", "s-2809-failed")

    assert calls == ["buy milk"]
    assert "**buy milk**" in result["message"]
    assert _bound_task(service, "s-2809-failed") == "buy milk"


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["never mind", "no", "what do you mean?"])
async def test_declines_and_questions_are_handled_before_the_call(monkeypatch, message):
    """Bar row 2-C: the short non-answers reach today's code paths, not the model."""
    monkeypatch.setattr(rar, "SERVED", True)
    llm = _llm(_reply(rar.LABEL_ANSWER))
    calls = []
    _route_returns(monkeypatch, RoutingDecision(outcome="none"), calls)
    service = _service(llm)

    result = await _turn(service, message, "s-2809-early")

    assert result is None
    llm.complete.assert_not_awaited()
    assert calls == []


def test_the_carrier_sends_the_fixed_question_never_the_stored_one():
    """The armed record's ``question`` is what was shown; the call takes the constant."""
    import inspect

    source = inspect.getsource(todo_handlers.handle_reminder_task_turn)
    call = source[source.index("read_reminder_answer(") :]
    call = call[: call.index(")\n        answer_label")]
    assert "REMINDER_TASK_ASK" in call
    assert "pending_offer" not in call
    assert "original_message" not in call
