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


# --- the carrier table (Arch's second seam, mail 01MB40YCDDP1BRFKXN7ED9EY22) ----------

ROUTER_OUTCOMES = (rar.ROUTER_RELEASE, rar.ROUTER_BIND, rar.ROUTER_CONFIRM)
TABLE = {
    # router says:      ANSWER,               OTHER,                BOTH,                 UNCLEAR,              no label
    rar.ROUTER_RELEASE: ("release", "release", "release", "release", "release"),
    rar.ROUTER_BIND: ("bind", "reask", "reask", "reask", "bind"),
    rar.ROUTER_CONFIRM: ("bind", "reask", "reask", "reask", "reask"),
}
LABEL_COLUMNS = (rar.LABEL_ANSWER, rar.LABEL_OTHER, rar.LABEL_BOTH, rar.LABEL_UNCLEAR, None)
CELLS = [
    (router, label, TABLE[router][i])
    for router in ROUTER_OUTCOMES
    for i, label in enumerate(LABEL_COLUMNS)
]


@pytest.mark.parametrize("router,label,expected", CELLS)
def test_the_decision_table_is_archs_fifteen_cells(router, label, expected):
    assert rar.carrier_decision(router, label) == expected


def test_a_command_the_router_names_is_never_bound_whatever_the_label():
    for label in LABEL_COLUMNS:
        assert rar.carrier_decision(rar.ROUTER_RELEASE, label) == rar.DECISION_RELEASE


def test_with_no_label_every_row_is_todays_path():
    assert rar.carrier_decision(rar.ROUTER_RELEASE, None) == rar.DECISION_RELEASE
    assert rar.carrier_decision(rar.ROUTER_BIND, None) == rar.DECISION_BIND
    assert rar.carrier_decision(rar.ROUTER_CONFIRM, None) == rar.DECISION_REASK


def test_the_check_adds_one_bind_and_removes_one():
    """Against the no-label column: ANSWER over the router's unsure reading is the bind it
    adds; the router's ``none`` on a message not read as the answer is the bind it removes."""
    added = [
        (router, label)
        for router, label, decision in CELLS
        if decision == "bind" and rar.carrier_decision(router, None) != "bind"
    ]
    removed = [
        (router, label)
        for router, label, decision in CELLS
        if decision != "bind" and rar.carrier_decision(router, None) == "bind"
    ]
    assert added == [(rar.ROUTER_CONFIRM, rar.LABEL_ANSWER)]
    assert removed == [
        (rar.ROUTER_BIND, rar.LABEL_OTHER),
        (rar.ROUTER_BIND, rar.LABEL_BOTH),
        (rar.ROUTER_BIND, rar.LABEL_UNCLEAR),
    ]


# --- the second variant, B-prime ------------------------------------------------------

TABLE_B_PRIME = {
    rar.ROUTER_RELEASE: ("release", "release", "release", "release", "release"),
    rar.ROUTER_BIND: ("bind", "bind", "bind", "bind", "bind"),
    rar.ROUTER_CONFIRM: ("bind", "reask", "reask", "reask", "reask"),
}
CELLS_B_PRIME = [
    (router, label, TABLE_B_PRIME[router][i])
    for router in ROUTER_OUTCOMES
    for i, label in enumerate(LABEL_COLUMNS)
]


def test_the_variant_the_carrier_follows_is_b_as_built():
    assert rar.VARIANT == rar.VARIANT_B
    for router, label, expected in CELLS:
        assert rar.carrier_decision(router, label, rar.VARIANT_B) == expected


@pytest.mark.parametrize("router,label,expected", CELLS_B_PRIME)
def test_b_prime_is_the_table_with_the_routers_none_left_as_today(router, label, expected):
    assert rar.carrier_decision(router, label, rar.VARIANT_B_PRIME) == expected


def test_b_prime_differs_from_b_only_where_the_router_said_none_and_the_check_did_not_say_answer():
    differs = [
        (router, label)
        for (router, label, b), (_r, _l, b_prime) in zip(CELLS, CELLS_B_PRIME)
        if b != b_prime
    ]
    assert differs == [
        (rar.ROUTER_BIND, rar.LABEL_OTHER),
        (rar.ROUTER_BIND, rar.LABEL_BOTH),
        (rar.ROUTER_BIND, rar.LABEL_UNCLEAR),
    ]


def test_b_prime_can_add_a_bind_and_cannot_take_one_away():
    for router, label, decision in CELLS_B_PRIME:
        todays = rar.carrier_decision(router, None, rar.VARIANT_B_PRIME)
        if todays == "bind":
            assert decision == "bind", (router, label)
    assert rar.carrier_decision(rar.ROUTER_CONFIRM, rar.LABEL_ANSWER, rar.VARIANT_B_PRIME) == "bind"


# --- the carrier ----------------------------------------------------------------------

ROUTER_DECISIONS = {
    rar.ROUTER_RELEASE: RoutingDecision(
        outcome="operation", operation="create_todo", confidence=1.0
    ),
    rar.ROUTER_BIND: RoutingDecision(outcome="none"),
    rar.ROUTER_CONFIRM: RoutingDecision(outcome="clarify"),
}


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


def _what_the_carrier_did(service, result, session_id):
    if result is None:
        return "release"
    if result["message"] == REASK:
        assert _bound_task(service, session_id) is None
        return "reask"
    assert _bound_task(service, session_id) == "buy milk"
    return "bind"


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
@pytest.mark.parametrize("router", ROUTER_OUTCOMES)
async def test_while_not_served_each_router_outcome_is_todays_path(monkeypatch, router):
    calls = []
    _route_returns(monkeypatch, ROUTER_DECISIONS[router], calls)
    service = _service(_llm(_reply(rar.LABEL_ANSWER)))
    result = await _turn(service, "buy milk", f"s-2809-off-{router}")
    assert _what_the_carrier_did(service, result, f"s-2809-off-{router}") == TABLE[router][4]


@pytest.mark.asyncio
@pytest.mark.parametrize("router,label,expected", CELLS)
async def test_the_carrier_follows_the_table_in_every_cell(monkeypatch, router, label, expected):
    """All fifteen cells through the real carrier: the router always runs, and the label
    only moves the two rows where the router named no command."""
    monkeypatch.setattr(rar, "SERVED", True)
    calls = []
    _route_returns(monkeypatch, ROUTER_DECISIONS[router], calls)
    llm = _llm(_reply(label)) if label is not None else _llm(raises=RuntimeError("down"))
    service = _service(llm)
    session_id = f"s-2809-{router}-{label}"

    result = await _turn(service, "buy milk", session_id)

    assert calls == ["buy milk"]  # the router is asked on every turn
    assert llm.complete.await_count == 1  # and so is the check, once
    assert _what_the_carrier_did(service, result, session_id) == expected
    assert rar.carrier_decision(router, label) == expected


@pytest.mark.asyncio
async def test_a_command_read_as_an_answer_is_released_not_bound(monkeypatch):
    """The first candidate's miss (bar row 2-B): the check read "add a to-do to ..." as
    the answer. The router names it a command, so it is released, and nothing is bound."""
    monkeypatch.setattr(rar, "SERVED", True)
    calls = []
    _route_returns(monkeypatch, ROUTER_DECISIONS[rar.ROUTER_RELEASE], calls)
    service = _service(_llm(_reply(rar.LABEL_ANSWER)))

    result = await _turn(service, "add a to-do to feed the cat", "s-2809-command")

    assert result is None
    assert calls == ["add a to-do to feed the cat"]
    assert service.workflow_offer_service.peek_pending_offer("s-2809-command") is None


@pytest.mark.asyncio
async def test_an_answer_the_router_was_unsure_of_now_binds(monkeypatch):
    """The gain (issue 2780): today the router's unsure reading asks again."""
    monkeypatch.setattr(rar, "SERVED", True)
    calls = []
    _route_returns(monkeypatch, ROUTER_DECISIONS[rar.ROUTER_CONFIRM], calls)
    service = _service(_llm(_reply(rar.LABEL_ANSWER)))

    result = await _turn(service, "buy milk", "s-2809-gain")

    assert "**buy milk**" in result["message"]
    assert _bound_task(service, "s-2809-gain") == "buy milk"
    # Nothing is saved on the label: the carrier chains to the time question.
    assert result["intent_data"].get("reminder_saved") is not True


@pytest.mark.asyncio
async def test_a_reply_that_is_not_the_answer_is_no_longer_bound(monkeypatch):
    """The fault behind issue 2782: a conversational reply stored as the task."""
    monkeypatch.setattr(rar, "SERVED", True)
    calls = []
    _route_returns(monkeypatch, ROUTER_DECISIONS[rar.ROUTER_BIND], calls)
    service = _service(_llm(_reply(rar.LABEL_OTHER)))

    result = await _turn(service, "hmm, let me think", "s-2809-other")

    assert result["message"] == REASK
    assert _bound_task(service, "s-2809-other") is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "llm",
    [
        _llm(raises=RuntimeError("down")),
        _llm(raises=LLMKeyRequiredError("no key")),
        _llm(raises=SpendCapReached("cap")),
        _llm("not a label"),
        None,
    ],
)
async def test_a_failed_check_runs_todays_path_unchanged(monkeypatch, llm):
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
async def test_declines_and_questions_are_handled_before_either_call(monkeypatch, message):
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


@pytest.mark.asyncio
async def test_the_check_is_sent_the_fixed_question_never_the_persons_first_message(monkeypatch):
    """The armed record holds the message that started the reminder ("check the oven")
    and the question as shown. The check gets the constant and this turn's message only."""
    monkeypatch.setattr(rar, "SERVED", True)
    _route_returns(monkeypatch, RoutingDecision(outcome="none"), [])
    llm = _llm(_reply(rar.LABEL_ANSWER))

    await _turn(_service(llm), "buy milk", "s-2809-sent")

    kwargs = llm.complete.await_args.kwargs
    assert (
        kwargs["prompt"] == f"Assistant's question: {REMINDER_TASK_ASK}\nPerson's message: buy milk"
    )
    assert "check the oven" not in kwargs["prompt"] and "check the oven" not in kwargs["system"]


@pytest.mark.asyncio
async def test_the_two_calls_run_together_not_one_after_the_other(monkeypatch):
    """Arch: the added time on a turn is how far the check runs past the router, so they
    must overlap. Each stub waits for the other to have started."""
    monkeypatch.setattr(rar, "SERVED", True)
    router_started, check_started = asyncio.Event(), asyncio.Event()

    async def _route(message, session_state=None, **kwargs):
        router_started.set()
        await asyncio.wait_for(check_started.wait(), timeout=2)
        return RoutingDecision(outcome="none")

    async def _complete(**kwargs):
        check_started.set()
        await asyncio.wait_for(router_started.wait(), timeout=2)
        return _reply(rar.LABEL_ANSWER)

    monkeypatch.setattr(ir, "route", _route)
    service = _service(SimpleNamespace(complete=_complete))

    result = await _turn(service, "buy milk", "s-2809-together")

    assert _bound_task(service, "s-2809-together") == "buy milk"
    assert "**buy milk**" in result["message"]


@pytest.mark.asyncio
@pytest.mark.parametrize("router,label,expected", CELLS_B_PRIME)
async def test_the_carrier_follows_b_prime_in_every_cell_when_set_to_it(
    monkeypatch, router, label, expected
):
    monkeypatch.setattr(rar, "SERVED", True)
    monkeypatch.setattr(rar, "VARIANT", rar.VARIANT_B_PRIME)
    calls = []
    _route_returns(monkeypatch, ROUTER_DECISIONS[router], calls)
    llm = _llm(_reply(label)) if label is not None else _llm(raises=RuntimeError("down"))
    service = _service(llm)
    session_id = f"s-2809-bprime-{router}-{label}"

    result = await _turn(service, "buy milk", session_id)

    assert calls == ["buy milk"]
    assert _what_the_carrier_did(service, result, session_id) == expected
