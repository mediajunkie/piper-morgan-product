"""Issue 2864, change A: a fresh "complete the overdue one" describes a row, never a title.

Concept: served on beta 9b0959cbdc, ``complete the overdue one`` with no pick armed
asked ``Mark "zz throwaway one" as done?``: the words were read as a name and the
title was the only one holding "one". Arch's ruling (mail 01MATWJBW0AD6ECNGKARFNFRZG):
a complete that the pick's own overdue test accepts is never name-matched, on any of
the three roads (the router's targets, the classifier's handler, the floor's ask).
The reply goes by how many list lines are overdue on the person's day: none is said
(CXO's words), exactly one gets the one-row confirm bound by id, several get a pick
over the overdue lines only. Nothing is written without an answer.

Layer: whole turns through the real ``IntentService.process_intent`` with the
classifier's result fixed and the to-do service a list in memory (the fixtures of
``test_numbered_delete_always_asks_2675``); the floor's ask is called directly. No
router model, not a served chat.
"""

from datetime import datetime, timedelta, timezone

import pytest

from services.domain.models import Intent
from services.intent_service import overdue_reference
from services.intent_service.floor_write_ask import complete_todo_write_ask
from services.intent_service.overdue_reference import (
    NONE_OVERDUE_LINE,
    asks_for_overdue_row,
    router_name_targets,
    several_overdue_opening,
)
from services.intent_service.todo_handlers import BATCH_COMPLETE_IDS_KEY
from services.intent_service.write_confirm_words import WriteAskRequest
from services.shared_types import IntentCategory
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _classified,
    _session,
    _todo,
    service,
    todos,
)

STRAY = "zz throwaway one"
OVERDUE = ["call mom", "sweep the porch", "call dad"]
REST = [STRAY, "zz throwaway two", "review prs"]


def _dated(text, days):
    row = _todo(text)
    row.due_date = datetime.now(timezone.utc) + timedelta(days=days)
    return row


def _rows(overdue=OVERDUE, rest=REST):
    """Web's title set: the overdue rows, then three with no date."""
    return [_dated(t, -3) for t in overdue] + [_todo(t) for t in rest]


def _router(router, words="the overdue one"):
    return [f"name:{words}"] if router else None


async def _turn(monkeypatch, service, message, router_targets=None):
    _classified(
        monkeypatch, service, message, router_targets=router_targets, action="complete_todo"
    )
    return message


# ── the test: only the crisp ask ──


@pytest.mark.parametrize(
    "message",
    ["complete the overdue one", "the overdue one", "finish the overdue one please"]
    + ["mark the one that's overdue", "complete the overdue to-do", "Complete the overdue one."],
)
def test_the_crisp_overdue_ask_is_read_from_the_message(message):
    assert asks_for_overdue_row(message)


@pytest.mark.parametrize(
    "message",
    ["complete the overdue report", "complete call mom", "complete the one that isn't overdue"]
    + ["complete anything but the overdue one", "complete the big one", ""],
)
def test_a_message_that_only_mentions_overdue_is_not_the_ask(message):
    assert not asks_for_overdue_row(message)


def test_the_routers_one_name_is_read_when_the_message_is_longer():
    said = "could you complete the overdue one for me"
    assert not asks_for_overdue_row(said)
    assert asks_for_overdue_row(said, router_name_targets(["name:the overdue one"]))
    assert not asks_for_overdue_row(said, router_name_targets(["name:the overdue report"]))


def test_a_number_or_several_names_are_not_router_names_for_this():
    assert router_name_targets(["1"]) == []
    assert router_name_targets(["name:the overdue one", "2"]) == []
    two = router_name_targets(["name:the overdue one", "name:call mom"])
    assert not asks_for_overdue_row("complete those", two)


# ── whole turns, with and without the router's name ──


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_several_overdue_asks_about_the_overdue_rows_only(
    monkeypatch, service, todos, router
):
    todos["todos"] = _rows()
    sid = _session()
    message = await _turn(monkeypatch, service, "complete the overdue one", _router(router))
    out = await service.process_intent(message=message, session_id=sid, user_id=_USER)
    assert out.message.startswith(several_overdue_opening(3))
    for title in OVERDUE:
        assert title in out.message
    for title in REST:
        assert title not in out.message
    assert "Which one should I complete?" in out.message
    assert todos["completed"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_a_number_then_binds_within_the_overdue_rows(monkeypatch, service, todos, router):
    todos["todos"] = _rows()
    sid = _session()
    message = await _turn(monkeypatch, service, "complete the overdue one", _router(router))
    await service.process_intent(message=message, session_id=sid, user_id=_USER)
    out = await service.process_intent(message="2", session_id=sid, user_id=_USER)
    assert todos["completed"] == ["sweep the porch"], out.message


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_one_overdue_names_it_and_a_yes_completes_only_it(
    monkeypatch, service, todos, router
):
    todos["todos"] = _rows(overdue=["call mom"])
    sid = _session()
    message = await _turn(monkeypatch, service, "complete the overdue one", _router(router))
    out = await service.process_intent(message=message, session_id=sid, user_id=_USER)
    assert out.message == 'Mark "call mom" as done? (yes/no)'
    assert todos["completed"] == []
    out = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert todos["completed"] == ["call mom"], out.message


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_one_overdue_and_a_no_changes_nothing(monkeypatch, service, todos, router):
    todos["todos"] = _rows(overdue=["call mom"])
    sid = _session()
    message = await _turn(monkeypatch, service, "complete the overdue one", _router(router))
    await service.process_intent(message=message, session_id=sid, user_id=_USER)
    out = await service.process_intent(message="no", session_id=sid, user_id=_USER)
    assert todos["completed"] == []
    assert "Nothing has been changed" in out.message


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_none_overdue_says_so_and_never_falls_to_a_name(monkeypatch, service, todos, router):
    todos["todos"] = [_dated("call mom", 3)] + [_todo(t) for t in REST]
    sid = _session()
    message = await _turn(monkeypatch, service, "complete the overdue one", _router(router))
    out = await service.process_intent(message=message, session_id=sid, user_id=_USER)
    assert out.message == NONE_OVERDUE_LINE
    assert todos["completed"] == []
    # nothing was armed: a yes on the next turn completes nothing
    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert todos["completed"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_the_stray_title_is_never_asked_about(monkeypatch, service, todos, router):
    """The served defect, on each count of overdue rows."""
    for overdue in (OVERDUE, ["call mom"], []):
        todos["todos"] = _rows(overdue=overdue)
        message = await _turn(monkeypatch, service, "complete the overdue one", _router(router))
        out = await service.process_intent(message=message, session_id=_session(), user_id=_USER)
        assert STRAY not in out.message
    assert todos["completed"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_a_title_that_mentions_overdue_is_still_matched_as_a_name(
    monkeypatch, service, todos, router
):
    todos["todos"] = _rows() + [_todo("file the overdue report")]
    message = await _turn(
        monkeypatch, service, "complete the overdue report", _router(router, "the overdue report")
    )
    out = await service.process_intent(message=message, session_id=_session(), user_id=_USER)
    assert "file the overdue report" in out.message or todos["completed"] == [
        "file the overdue report"
    ]
    assert NONE_OVERDUE_LINE not in out.message
    assert several_overdue_opening(3) not in out.message


@pytest.mark.asyncio
async def test_one_overdue_line_of_copies_asks_one_or_all(monkeypatch, service, todos):
    todos["todos"] = _rows(overdue=["call mom", "call mom"])
    # the two copies share a due day, so the list shows them as one line
    todos["todos"][1].due_date = todos["todos"][0].due_date
    message = await _turn(monkeypatch, service, "complete the overdue one")
    out = await service.process_intent(message=message, session_id=_session(), user_id=_USER)
    assert "call mom" in out.message and STRAY not in out.message
    assert out.message != 'Mark "call mom" as done? (yes/no)'
    assert todos["completed"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_a_grouped_overdue_line_is_counted_and_numbered_once(
    monkeypatch, service, todos, router
):
    """Arch's pin (mail 01MAW240AW5BKVWEKFM3003T92): two overdue lines, one holding two
    identical copies, are two to-dos in the count and two numbered lines, and the
    grouped line's number asks one or both."""
    todos["todos"] = _rows(overdue=["call mom", "call mom", "call dad"])
    todos["todos"][1].due_date = todos["todos"][0].due_date
    sid = _session()
    message = await _turn(monkeypatch, service, "complete the overdue one", _router(router))
    out = await service.process_intent(message=message, session_id=sid, user_id=_USER)
    assert out.message.startswith(several_overdue_opening(2)), out.message
    assert "\n1. " in out.message and "\n2. " in out.message
    assert "\n3. " not in out.message
    assert out.message.count('"call mom"') == 1
    out = await service.process_intent(message="1", session_id=sid, user_id=_USER)
    assert "Complete one, or both?" in out.message, out.message
    assert todos["completed"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_with_the_list_shown_first_it_still_asks_about_the_overdue_rows_only(
    monkeypatch, service, todos, router
):
    """The issue's acceptance row: an account with several overdue rows and a list
    shown, ``complete the overdue one`` never asks about an undated row. The shown
    list is recorded the way "show my to-dos" records it."""
    from services.intent_service.todo_handlers import TodoIntentHandlers

    todos["todos"] = _rows()
    sid = _session()
    rows = todos["todos"]
    TodoIntentHandlers._remember_numbered_list(
        sid,
        _USER,
        "todos",
        [t.id for t in rows],
        [t.text for t in rows],
        groups=[[t.id] for t in rows],
    )
    message = await _turn(monkeypatch, service, "complete the overdue one", _router(router))
    out = await service.process_intent(message=message, session_id=sid, user_id=_USER)
    assert out.message.startswith(several_overdue_opening(3)), out.message
    assert all(t in out.message for t in OVERDUE)
    assert not any(t in out.message for t in REST)
    assert todos["completed"] == []
    out = await service.process_intent(message="3", session_id=sid, user_id=_USER)
    assert todos["completed"] == ["call dad"], out.message


# ── the floor's ask, called directly ──


def _floor_request(service, message, sid, router_targets=None):
    context = {"original_message": message}
    if router_targets is not None:
        context["inversion_args"] = {"targets": list(router_targets)}
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="complete_todo",
        original_message=message,
        confidence=0.95,
        context=context,
    )
    request = WriteAskRequest(
        intent=intent,
        message=message,
        intent_service=service,
        principal=_USER,
        session_id=sid,
        user_id=_USER,
    )
    return intent, request


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_the_floors_ask_binds_the_one_overdue_row_by_id(service, todos, router):
    todos["todos"] = _rows(overdue=["call mom"])
    intent, request = _floor_request(
        service, "complete the overdue one", _session(), _router(router)
    )
    ask = await complete_todo_write_ask(request)
    assert ask.words is not None and ask.words.question == 'Mark "call mom" as done? (yes/no)'
    assert intent.context[BATCH_COMPLETE_IDS_KEY] == [todos["todos"][0].id]
    assert todos["completed"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_the_floors_ask_for_several_is_the_armed_pick(service, todos, router):
    todos["todos"] = _rows()
    _intent, request = _floor_request(
        service, "complete the overdue one", _session(), _router(router)
    )
    ask = await complete_todo_write_ask(request)
    assert ask.words is None and ask.armed is True
    assert ask.reply.startswith(several_overdue_opening(3))
    assert all(t in ask.reply for t in OVERDUE) and not any(t in ask.reply for t in REST)
    assert todos["completed"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("router", [False, True])
async def test_the_floors_ask_for_none_is_the_statement(service, todos, router):
    todos["todos"] = _rows(overdue=[])
    _intent, request = _floor_request(
        service, "complete the overdue one", _session(), _router(router)
    )
    ask = await complete_todo_write_ask(request)
    assert ask.words is None and ask.armed is False
    assert ask.reply == NONE_OVERDUE_LINE
    assert todos["completed"] == []


# ── the day is the list's ──


@pytest.mark.asyncio
async def test_a_to_do_due_today_is_not_overdue(todos):
    rows = [_dated("due today", 0), _dated("due last week", -7), _todo("no date")]
    lines = await overdue_reference.overdue_lines(rows, _USER)
    assert [line[0].text for line in lines] == ["due last week"]
