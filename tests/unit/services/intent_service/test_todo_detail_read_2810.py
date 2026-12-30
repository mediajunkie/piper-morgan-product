"""Issue 2810: the small call that copies a to-do's title and due words out of the request.

Concept: docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md (choice 4).

What these pins hold:
- the call is given the person's message and nothing else;
- the reply is read strictly, and code checks every piece: the title is the person's own
  words in their order, the due words stand together in the message, and the title does
  not hold them;
- every failure, and every refused piece, leaves the router's arguments as they are;
- the create path does not make the call while ``SERVED`` is False;
- where the checked details are used, they replace only the router's title and due
  words, and today's code stores the date and the title from them.

Layer: the module's own functions with a stand-in model client, the helper that feeds
the router's arguments, and ``handle_create_todo`` with the to-do service stubbed. No
model is called. Not covered here: what a real model returns (the measured run), the
project question's road, and anything served.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import types
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import pytest
import structlog

from services.domain.models import Intent
from services.ethics.output_filter import Profile, profile_for
from services.intent_service import inversion_router as ir
from services.intent_service import temporal_utils, workflow_entries
from services.intent_service import todo_detail_read as tdr
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.intent_service.write_confirm_words import WRITE_ASK_BOUND_KEY
from services.llm.config import MODEL_CONFIGS
from services.llm.request_key import LLMKeyRequiredError
from services.llm.spend_cap import SpendCapReached, SpendCapUncounted
from services.shared_types import IntentCategory

PACIFIC = "America/Los_Angeles"
USER = "22222222-2810-4222-8222-222222222810"
# A Wednesday morning on the person's clock.
WEDNESDAY = datetime(2026, 12, 30, 9, 0, tzinfo=ZoneInfo(PACIFIC))


class _UnnamedFailure(Exception):
    """A failure no list names: the contract is that any failure gives no details."""


def _reply(title, due):
    return json.dumps({"title": title, "due": due})


def _llm(reply=None, *, raises=None):
    return SimpleNamespace(complete=AsyncMock(return_value=reply, side_effect=raises))


# --- strict reading -------------------------------------------------------------------


def test_a_reply_with_both_keys_parses_and_blank_strings_read_as_none():
    assert tdr.parse_reply(_reply("call  the dentist", "tomorrow")) == {
        "title": "call the dentist",
        "due": "tomorrow",
    }
    assert tdr.parse_reply(_reply("buy milk", None)) == {"title": "buy milk", "due": None}
    assert tdr.parse_reply(_reply("buy milk", "  ")) == {"title": "buy milk", "due": None}
    assert tdr.parse_reply(_reply(None, None)) == {"title": None, "due": None}
    assert tdr.parse_reply(f"```json\n{_reply('buy milk', None)}\n```")["title"] == "buy milk"


@pytest.mark.parametrize(
    "reply",
    [
        "",
        "buy milk",
        "[]",
        '{"title": "buy milk"}',
        '{"title": "buy milk", "due": null, "priority": "high"}',
        '{"title": ["buy milk"], "due": null}',
        '{"title": "buy milk", "due": 3}',
        'Here you go: {"title": "buy milk", "due": null}',
    ],
)
def test_anything_else_is_refused(reply):
    with pytest.raises((ValueError, json.JSONDecodeError)):
        tdr.parse_reply(reply)


# --- what code lets through -----------------------------------------------------------


@pytest.mark.parametrize(
    "message,title,due,expected",
    [
        (
            "add a to-do to call the dentist tomorrow",
            "call the dentist",
            "tomorrow",
            ("call the dentist", "tomorrow"),
        ),
        ("Tomorrow, add a to-do to buy milk", "buy milk", "Tomorrow", ("buy milk", "Tomorrow")),
        # A date in the middle: the title's words are in order with one left out.
        (
            "add a to-do to call the dentist tomorrow about the bill",
            "call the dentist about the bill",
            "tomorrow",
            ("call the dentist about the bill", "tomorrow"),
        ),
        ("add a to-do to buy milk", "buy milk", None, ("buy milk", None)),
        # A day that is part of the to-do stays in the title, with no due words.
        (
            "add a to-do to send the Friday report",
            "send the Friday report",
            None,
            ("send the Friday report", None),
        ),
        (
            "add a to-do: file taxes by next Tuesday",
            "file taxes",
            "next Tuesday",
            ("file taxes", "next Tuesday"),
        ),
    ],
)
def test_pieces_that_are_the_persons_own_words_pass(message, title, due, expected):
    details = tdr.checked(message, title, due)
    assert (details.title, details.due) == expected
    assert details.usable is True
    assert details.refused_pieces == 0


@pytest.mark.parametrize(
    "message,title,due,why",
    [
        (
            "add a to-do to call the dentist tomorrow",
            "phone the dentist",
            "tomorrow",
            "a word not said",
        ),
        (
            "add a to-do to call the dentist tomorrow",
            "the dentist call",
            "tomorrow",
            "out of order",
        ),
        (
            "add a to-do to call the dentist tomorrow",
            "call the dentist",
            "Thursday",
            "due not said",
        ),
        (
            "add a to-do to call the dentist by next Tuesday",
            "call the dentist",
            "next week Tuesday",
            "due words not side by side in the message",
        ),
        (
            "add a to-do to call the dentist tomorrow",
            "call the dentist tomorrow",
            "tomorrow",
            "the title holds the due words",
        ),
        (
            "add a to-do to call the dentist tomorrow",
            "call the dentist",
            "2026-12-31",
            "a worked-out date",
        ),
    ],
)
def test_a_piece_that_is_not_refuses_everything(message, title, due, why):
    details = tdr.checked(message, title, due)
    assert details.usable is False, why
    assert (details.title, details.due) == (None, None)
    assert details.refused_pieces == 1


@pytest.mark.parametrize(
    "message,title,due,why",
    [
        (
            "add a to-do to make sure we do not move the standing meeting",
            "make sure we do move the standing meeting",
            None,
            "a word left out of the middle of the title (here it reverses the meaning)",
        ),
        (
            "add a to-do to email the long overdue report to finance tomorrow",
            "email the report to finance",
            "tomorrow",
            "two words left out of the title",
        ),
        (
            "add a to-do to water the fern and feed the heron",
            "water the heron",
            None,
            "words taken from two places",
        ),
    ],
)
def test_a_title_with_a_word_left_out_is_refused(message, title, due, why):
    """Arch's tightening (mail 01MB414E0P8DER0DAZQTGT2ZMF): only the due words may be
    left out of the middle of a title."""
    details = tdr.checked(message, title, due)
    assert details.usable is False, why
    assert details.refused_pieces == 1


@pytest.mark.parametrize(
    "message,title,due,kept_title,kept_due",
    [
        # The model changed the casing: the person's own is kept.
        (
            "add a to-do to Call Dr. Okafor Tomorrow",
            "call dr. okafor",
            "tomorrow",
            "Call Dr. Okafor",
            "Tomorrow",
        ),
        # A closing full stop is not part of the title.
        (
            "please add a to-do to return the ladder.",
            "Return the ladder",
            None,
            "return the ladder",
            None,
        ),
        # Brackets the person typed are kept, whichever way the model copied them.
        (
            "add a to-do: walk step 4 (item 22)",
            "walk step 4 (item 22)",
            None,
            "walk step 4 (item 22)",
            None,
        ),
        (
            "add a to-do: walk step 4 (item 22)",
            "walk step 4 item 22",
            None,
            "walk step 4 (item 22)",
            None,
        ),
        # The due words come out of the middle, and the title closes up around them.
        (
            "add a to-do to ring the garage tomorrow about the brakes",
            "ring the garage about the brakes",
            "tomorrow",
            "ring the garage about the brakes",
            "tomorrow",
        ),
    ],
)
def test_what_is_kept_is_the_persons_own_casing_and_spelling(
    message, title, due, kept_title, kept_due
):
    details = tdr.checked(message, title, due)
    assert (details.title, details.due) == (kept_title, kept_due)
    assert details.refused_pieces == 0


@pytest.mark.parametrize("title", [None, "", "   ", "!!!"])
def test_no_title_is_not_usable_and_is_not_counted_as_a_refusal(title):
    details = tdr.checked("add a to-do for tomorrow", title, "tomorrow")
    assert details.usable is False
    assert details.refused_pieces == 0


# --- the call -------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_call_is_given_the_message_and_nothing_else():
    llm = _llm(_reply("call the dentist", "tomorrow"))
    message = "add a to-do to call the dentist tomorrow"

    details = await tdr.read_todo_details(f"  {message}  ", llm_service=llm, user_id=USER)

    assert (details.title, details.due) == ("call the dentist", "tomorrow")
    llm.complete.assert_awaited_once()
    kwargs = llm.complete.await_args.kwargs
    assert set(kwargs) == {"task_type", "prompt", "system", "response_format", "user_id", "served"}
    assert kwargs["task_type"] == "todo_detail_read"
    assert kwargs["prompt"] == f"Message: {message}"
    assert kwargs["system"] == tdr.TODO_DETAIL_SYSTEM_PROMPT
    assert kwargs["user_id"] == USER


def test_the_system_prompt_names_no_ability_and_no_date():
    prompt = tdr.TODO_DETAIL_SYSTEM_PROMPT
    for name in ("create_todo", "create_reminder", "list_todos", "inversion"):
        assert name not in prompt
    for year in ("2026", "2027"):
        assert year not in prompt


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "raises,error_class",
    [
        (LLMKeyRequiredError("no key"), "LLMKeyRequiredError"),
        (RuntimeError("all providers failed"), "RuntimeError"),
        (asyncio.TimeoutError(), "TimeoutError"),
        (SpendCapReached("at the cap"), "SpendCapReached"),
        (SpendCapUncounted("not counted"), "SpendCapUncounted"),
        (_UnnamedFailure("anything else"), "_UnnamedFailure"),
    ],
)
async def test_a_failed_call_gives_no_details_and_is_not_retried(raises, error_class):
    llm = _llm(raises=raises)
    details = await tdr.read_todo_details("add a to-do to buy milk", llm_service=llm, user_id=USER)
    assert details.usable is False
    assert details.error_class == error_class
    assert llm.complete.await_count == 1


@pytest.mark.asyncio
async def test_cancellation_is_not_swallowed():
    llm = _llm(raises=asyncio.CancelledError())
    with pytest.raises(asyncio.CancelledError):
        await tdr.read_todo_details("add a to-do to buy milk", llm_service=llm, user_id=USER)


@pytest.mark.asyncio
@pytest.mark.parametrize("reply", ["buy milk", '{"title": "buy milk"}', "{}"])
async def test_a_reply_out_of_shape_gives_no_details_and_is_not_retried(reply):
    llm = _llm(reply)
    details = await tdr.read_todo_details("add a to-do to buy milk", llm_service=llm, user_id=USER)
    assert details.usable is False
    assert llm.complete.await_count == 1


@pytest.mark.asyncio
async def test_a_slow_call_is_cut_off_at_the_hard_timeout(monkeypatch):
    monkeypatch.setattr(tdr, "READ_TIMEOUT_SECONDS", 0.05)

    async def _slow(**_kwargs):
        await asyncio.sleep(5)
        return _reply("buy milk", None)

    details = await tdr.read_todo_details(
        "add a to-do to buy milk", llm_service=SimpleNamespace(complete=_slow), user_id=USER
    )
    assert details.usable is False
    assert details.error_class == "TimeoutError"


@pytest.mark.asyncio
@pytest.mark.parametrize("message,llm", [("", _llm(_reply("x", None))), ("buy milk", None)])
async def test_nothing_to_read_or_no_client_makes_no_call(message, llm):
    details = await tdr.read_todo_details(message, llm_service=llm, user_id=USER)
    assert details.usable is False
    if llm is not None:
        llm.complete.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "llm",
    [
        _llm(_reply("quokka-message-text", None)),
        _llm("zebra-reply-text that is not an object"),
        _llm(raises=RuntimeError("zebra-error-text")),
    ],
)
async def test_no_log_line_carries_the_message_or_the_reply(llm):
    with structlog.testing.capture_logs() as logs:
        await tdr.read_todo_details(
            "add a to-do to quokka-message-text", llm_service=llm, user_id=USER
        )
    assert logs  # control: the call did log
    rendered = json.dumps(logs, default=str)
    for secret in ("quokka-message-text", "zebra-reply-text", "zebra-error-text"):
        assert secret not in rendered


# --- registration ---------------------------------------------------------------------


def test_the_task_has_its_own_name_config_and_profile():
    assert tdr.TASK_TYPE == "todo_detail_read"
    assert tdr.TASK_TYPE != ir.TASK_TYPE
    assert MODEL_CONFIGS[tdr.TASK_TYPE] == {
        "model_tier": "light",
        "temperature": 0.1,
        "max_tokens": 120,
    }
    assert profile_for(tdr.TASK_TYPE) == Profile.STRUCTURED


def test_it_is_not_served_and_the_create_path_calls_it_only_behind_the_switch():
    assert tdr.SERVED is False
    source = inspect.getsource(workflow_entries.run_create_todo_workflow)
    gate = source.index("if _detail.SERVED:")
    call = source.index("_read_details_into_router_args(")
    no_title = source.index("router_gave_no_title(")
    project = source.index("bound_project_id =")
    # After the no-title check, inside the switch, before the project lookup.
    assert no_title < gate < call < project
    assert source.count("_read_details_into_router_args(") == 1


# --- replacing the router's arguments -------------------------------------------------

TEXT_KEYS = TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS
DUE_KEYS = TodoIntentHandlers.ROUTER_TODO_DUE_KEYS


def test_checked_details_replace_only_the_title_and_due_words():
    router_args = {
        "task": "review prs today",
        "when": "later",
        "project": "One Job",
        "priority": "high",
    }
    details = tdr.TodoDetails(title="review prs", due="today")
    assert tdr.with_details(router_args, details, TEXT_KEYS, DUE_KEYS) == {
        "text": "review prs",
        "due": "today",
        "project": "One Job",
        "priority": "high",
    }
    assert router_args["task"] == "review prs today"  # the router's own dict is not edited


def test_details_with_no_due_drop_the_routers_due_words_too():
    details = tdr.TodoDetails(title="send the Friday report", due=None)
    assert tdr.with_details(
        {"text": "send the report", "due": "Friday"}, details, TEXT_KEYS, DUE_KEYS
    ) == {"text": "send the Friday report"}


@pytest.mark.parametrize("router_args", [None, "text", ["text"]])
def test_unusable_details_or_odd_arguments_change_nothing(router_args):
    assert (
        tdr.with_details(router_args, tdr.TodoDetails(title="x"), TEXT_KEYS, DUE_KEYS)
        is router_args
    )
    args = {"text": "buy milk"}
    assert tdr.with_details(args, tdr.TodoDetails(), TEXT_KEYS, DUE_KEYS) is args


# --- where the reader applies (Arch's placement (a)) ----------------------------------


def _intent(message, args=None, bound=None):
    ctx = {"original_message": message}
    if args is not None:
        ctx["inversion_args"] = args
    if bound is not None:
        ctx[WRITE_ASK_BOUND_KEY] = bound
    return Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        original_message=message,
        confidence=0.9,
        context=ctx,
    )


def _handlers(monkeypatch):
    monkeypatch.setattr(temporal_utils, "_anchor_now", lambda tz=None: WEDNESDAY)
    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    calls = []

    async def create_todo(user_id, text, priority="medium", **kwargs):
        calls.append({"text": text, "priority": priority, **kwargs})
        return types.SimpleNamespace(id="t-1", text=text, priority=priority, completed=False)

    h.todo_service = MagicMock()
    h.todo_service.create_todo = AsyncMock(side_effect=create_todo)
    h._remember_created_todo = MagicMock()
    import services.utils.user_timezone as tz_mod

    monkeypatch.setattr(tz_mod, "get_user_timezone", AsyncMock(return_value=PACIFIC))
    return h, calls


def _service(handlers, llm):
    return SimpleNamespace(todo_handlers=handlers, intent_classifier=SimpleNamespace(_llm=llm))


MESSAGE = "add a to-do to review prs today"


def test_it_applies_to_a_direct_create_with_one_title(monkeypatch):
    h, _calls = _handlers(monkeypatch)
    applies = workflow_entries.todo_detail_read_applies
    assert applies(h, _intent(MESSAGE, {"text": "review prs today"}), MESSAGE) is True


@pytest.mark.parametrize(
    "args,bound,why",
    [
        (None, None, "no router arguments (the classifier's road)"),
        (
            {"text": "review prs today"},
            {"op": "create_todo", "text": "review prs today"},
            "a confirmed yes bound the title",
        ),
        (
            {"text": "review prs today"},
            {"op": "create_todo", "project_id": "p-1"},
            "a confirmed project question",
        ),
        ({"items": ["review prs", "buy milk"]}, None, "a list of titles"),
        ({"text": "something never typed"}, None, "the router's title fails today's guard"),
    ],
)
def test_it_does_not_apply(monkeypatch, args, bound, why):
    h, _calls = _handlers(monkeypatch)
    message = "add to-dos: review prs, buy milk" if args and "items" in args else MESSAGE
    assert (
        workflow_entries.todo_detail_read_applies(h, _intent(message, args, bound), message)
        is False
    ), why


# --- end to end at the handler: what is stored ----------------------------------------


@pytest.mark.asyncio
async def test_the_date_left_in_the_title_is_stored_as_the_due_date(monkeypatch):
    """Issue 2796's last case: the router keeps ``today`` inside the title, so today
    nothing is stored as a date. With the reader's checked words, today's code stores it."""
    h, calls = _handlers(monkeypatch)
    intent = _intent(MESSAGE, {"text": "review prs today"})
    llm = _llm(_reply("review prs", "today"))

    await workflow_entries._read_details_into_router_args(_service(h, llm), intent, USER)
    reply = await h.handle_create_todo(intent, "s-2810", USER)

    assert intent.context["inversion_args"] == {"text": "review prs", "due": "today"}
    assert calls == [
        {
            "text": "review prs",
            "priority": "medium",
            "due_date": datetime(2026, 12, 30, tzinfo=timezone.utc),
        }
    ]
    assert reply == "I've added 'review prs' to your to-dos, due Wednesday, December 30."


@pytest.mark.asyncio
async def test_control_without_the_reader_the_same_request_stores_no_date(monkeypatch):
    h, calls = _handlers(monkeypatch)
    await h.handle_create_todo(_intent(MESSAGE, {"text": "review prs today"}), "s-2810", USER)
    assert calls == [{"text": "review prs today", "priority": "medium"}]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "llm",
    [
        _llm(_reply("check pull requests", "today")),  # a word the person did not type
        _llm(_reply("review prs", "tonight")),  # due words not in the message
        _llm("not an object"),
        _llm(raises=RuntimeError("down")),
        _llm(raises=SpendCapReached("cap")),
        None,
    ],
)
async def test_a_refused_piece_or_a_failed_call_leaves_todays_behaviour(monkeypatch, llm):
    h, calls = _handlers(monkeypatch)
    router_args = {"text": "review prs today"}
    intent = _intent(MESSAGE, router_args)

    await workflow_entries._read_details_into_router_args(_service(h, llm), intent, USER)
    await h.handle_create_todo(intent, "s-2810", USER)

    assert intent.context["inversion_args"] is router_args
    assert calls == [{"text": "review prs today", "priority": "medium"}]


@pytest.mark.asyncio
async def test_due_words_the_date_code_does_not_read_stay_in_the_title(monkeypatch):
    """Issue 2524's rule holds on the reader's words too: when no date is stored, no
    word the person typed is lost from the title."""
    h, calls = _handlers(monkeypatch)
    message = "add a to-do to call the bank at 25:99"
    intent = _intent(message, {"text": "call the bank at 25:99"})
    llm = _llm(_reply("call the bank", "at 25:99"))

    await workflow_entries._read_details_into_router_args(_service(h, llm), intent, USER)
    await h.handle_create_todo(intent, "s-2810", USER)

    assert len(calls) == 1
    assert "due_date" not in calls[0]
    assert "25:99" in calls[0]["text"] and "call the bank" in calls[0]["text"]


@pytest.mark.asyncio
async def test_a_confirmed_yes_makes_no_call(monkeypatch):
    h, _calls = _handlers(monkeypatch)
    llm = _llm(_reply("review prs", "today"))
    intent = _intent(
        MESSAGE,
        {"text": "review prs today"},
        bound={"op": "create_todo", "text": "review prs today"},
    )

    await workflow_entries._read_details_into_router_args(_service(h, llm), intent, USER)

    llm.complete.assert_not_awaited()
    assert intent.context["inversion_args"] == {"text": "review prs today"}
