"""Issue 2858: the replies said when there is nowhere to hold a confirm question.

Concept: a reply never asks a person for something only we have a word for.

Five replies said "I need a session". CXO's words (on the issue) say instead what Piper
cannot do here, that nothing changed, and the one-at-a-time way out. CXO: the path is
not reachable in chat today (a chat turn always has a session), so these pins call the
handlers directly with no session; that is the layer, and it is not a whole turn.

Replaced: the to-do store and the shown-list context. No model is called.
"""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from services.domain.models import Intent, Todo
from services.intent_service import clear_todos
from services.intent_service.todo_handlers import (
    TodoIntentHandlers,
    delete_no_place_to_ask_line,
)
from services.shared_types import IntentCategory

SERVICES = Path(__file__).resolve().parents[4] / "services"
VENDOR = "zz handle the vendor call"
PLAN = "zz review the plan"

SEVERAL_COMPLETE = (
    "I can mark several at once, but I can't ask you to confirm here. "
    "Nothing has been changed. Try them one at a time: 'complete to-do 1'."
)
ONE_DELETE = (
    f'I found the to-do "{VENDOR}", but I can\'t ask you to confirm here, '
    "so I haven't deleted it. Nothing has been deleted."
)
CLEAR_LINE = (
    "I can ask you about several at once, but I can't do that here. Nothing has been "
    "changed. Try one at a time: 'complete to-do 1' or 'delete to-do 1'."
)


def _todo(text: str) -> Todo:
    t = Todo(text=text, priority="medium")
    t.id = str(uuid4())
    t.completed = False
    return t


def _intent(action: str, message: str, targets) -> Intent:
    return Intent(
        category=IntentCategory.EXECUTION,
        action=action,
        original_message=message,
        confidence=0.9,
        context={"original_message": message, "inversion_args": {"targets": targets}},
    )


@pytest.fixture
def two():
    return [_todo(VENDOR), _todo(PLAN)]


@pytest.fixture
def handlers(two, monkeypatch):
    h = TodoIntentHandlers()
    h.todo_service = AsyncMock()
    h.todo_service.list_todos = AsyncMock(return_value=two)
    h._due_reminder_todos = AsyncMock(return_value=[])
    ctx = MagicMock()
    ctx.last_numbered_list = None
    monkeypatch.setattr(
        "services.intent_service.conversation_context.get_or_create_context",
        lambda session_id, user_id=None: ctx,
    )
    return h


@pytest.mark.asyncio
async def test_several_to_complete_with_nowhere_to_ask(handlers):
    offers = MagicMock()
    msg, armed = await handlers.handle_complete_todo_targets(
        _intent("complete_todo", "complete all my to-dos", ["all"]), None, uuid4(), offers, "u"
    )

    assert (msg, armed) == (SEVERAL_COMPLETE, False)
    handlers.todo_service.complete_todo.assert_not_awaited()
    offers.set_pending_offer.assert_not_called()


@pytest.mark.asyncio
async def test_one_picked_for_delete_with_nowhere_to_ask_names_the_to_do(handlers):
    """Since issue 2019 a delete confirms one item at most, so this line is reached
    with one to-do picked. CXO's one-item words (mail 01MAYRK6ZTV5CPE2RMYB52S06T) name
    it; the earlier "I can delete several at once" was untrue every time it showed."""
    offers = MagicMock()
    msg, armed = await handlers.handle_delete_todo_targets(
        _intent("delete_todo", f"delete {VENDOR}", [f"name:{VENDOR}"]), None, uuid4(), offers, "u"
    )

    assert (msg, armed) == (ONE_DELETE, False)
    handlers.todo_service.delete_todo.assert_not_awaited()
    offers.set_pending_offer.assert_not_called()


def test_the_delete_line_carries_the_date_words_the_confirm_would_show():
    assert delete_no_place_to_ask_line("call mom", "todo", "due Dec 19") == (
        'I found the to-do "call mom" (due Dec 19), but I can\'t ask you to confirm here, '
        "so I haven't deleted it. Nothing has been deleted."
    )
    assert delete_no_place_to_ask_line("buy milk", "reminder").startswith(
        'I found the reminder "buy milk", but'
    )


def test_the_several_form_for_delete_is_gone():
    source = (SERVICES / "intent_service" / "todo_handlers.py").read_text()
    assert "I can delete several at once" not in source


def test_the_clear_line_is_cxos_words_and_both_places_say_it():
    assert clear_todos.NO_PLACE_TO_ASK_LINE == CLEAR_LINE
    source = (SERVICES / "intent_service" / "clear_todos.py").read_text()
    assert source.count("message=NO_PLACE_TO_ASK_LINE,") == 2


def test_no_reply_in_these_two_files_asks_for_a_session():
    for name in ("todo_handlers.py", "clear_todos.py"):
        source = (SERVICES / "intent_service" / name).read_text()
        assert "need a session" not in source, name
