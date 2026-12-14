"""Issue 2660: "show all my to-dos" includes done items, however the word is spelled.

Before: ``TodoIntentHandlers._wants_completed_todos`` matched a fixed list of typed
phrases ("all my todos", "all todos", ...), unhyphenated only, so the spelling every
reply has used since 2655 ("to-dos") missed it. Arch's ruling (2026-12-12, mail
01M9PPB02T): do not extend the list; "include completed" is one more output of the
model-backed list selector, and the word list is deleted (ADR-080).

What the model answers for each phrasing is measured, not unit-tested: the selector x6
on 25 rows and both providers, ``dev/2026/12/14/2660-selector/``. These tests hold the
code around that one call.
"""

from __future__ import annotations

import inspect
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from services.domain.models import Intent
from services.intent_service import todo_handlers
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.intent_service.todo_select_resolve import (
    OUTCOME_ALL,
    OUTCOME_COMPLETED,
    OUTCOME_FAILED,
    OUTCOME_LIST,
    TODO_SELECTOR_SYSTEM_PROMPT,
    TodoSelection,
    parse_selection,
)
from services.shared_types import IntentCategory

USER = uuid4()


def _todo(text, completed=False):
    return SimpleNamespace(
        id=str(uuid4()), text=text, priority="medium", completed=completed, status=""
    )


OPEN = _todo("book the venue")
DONE = _todo("renew the domain", completed=True)


def _handlers(outcome):
    """A handler whose read answers by ``include_completed``, as the service does."""
    h = TodoIntentHandlers()
    h.todo_service = MagicMock()

    async def read(user_id, include_completed=False, **kw):
        return [OPEN, DONE] if include_completed else [OPEN]

    h.todo_service.list_todos = AsyncMock(side_effect=read)
    h._resolve_list_selection = AsyncMock(return_value=TodoSelection(outcome=outcome))
    return h


def _intent(message):
    return Intent(
        category=IntentCategory.QUERY,
        action="list_todos_query",
        original_message=message,
        confidence=0.9,
    )


def _reads(h):
    return [c.kwargs.get("include_completed") for c in h.todo_service.list_todos.await_args_list]


def test_the_selector_reply_all_parses_to_its_own_outcome():
    assert parse_selection('{"selector": "all"}').outcome == OUTCOME_ALL
    assert parse_selection('{"selector": null}').outcome == OUTCOME_LIST


def test_the_prompt_offers_the_all_selector_and_null_is_the_open_list():
    assert '{"selector": "all"}' in TODO_SELECTOR_SYSTEM_PROMPT
    assert '{"selector": null} otherwise (the list of open todos).' in TODO_SELECTOR_SYSTEM_PROMPT


@pytest.mark.parametrize("message", ["show all my to-dos", "show all my todos"])
@pytest.mark.asyncio
async def test_all_includes_done_items_whatever_the_spelling(message):
    """Fails before the fix for the hyphen spelling: the word list decided, the selector's
    answer was not asked, and "show all my to-dos" read the open list only."""
    h = _handlers(OUTCOME_ALL)
    reply = await h.handle_list_todos(_intent(message), "s", USER)
    assert "book the venue" in reply and "renew the domain" in reply
    # The open list is read with the selector; "all" reads once more with done rows.
    assert _reads(h) == [False, True]


@pytest.mark.parametrize("message", ["show my to-dos", "show all my todos"])
@pytest.mark.asyncio
async def test_the_plain_list_is_open_items_only_and_words_decide_nothing(message):
    """The selector decides, never the typed words: with the selector answering "list",
    even a message that holds an old word-list phrase gets the open list, in one read."""
    h = _handlers(OUTCOME_LIST)
    reply = await h.handle_list_todos(_intent(message), "s", USER)
    assert "book the venue" in reply and "renew the domain" not in reply
    assert _reads(h) == [False]


@pytest.mark.asyncio
async def test_a_failed_selector_gives_the_open_list():
    h = _handlers(OUTCOME_FAILED)
    reply = await h.handle_list_todos(_intent("show all my to-dos"), "s", USER)
    assert "book the venue" in reply and "renew the domain" not in reply
    assert _reads(h) == [False]


@pytest.mark.asyncio
async def test_completed_shows_only_done_items():
    h = _handlers(OUTCOME_COMPLETED)
    reply = await h.handle_list_todos(_intent("show my completed to-dos"), "s", USER)
    assert "renew the domain" in reply and "book the venue" not in reply
    assert _reads(h) == [False, True]


@pytest.mark.asyncio
async def test_the_all_list_is_the_one_later_numbers_bind_to():
    """The numbered list recorded for the session is the list shown (done item included)."""
    h = _handlers(OUTCOME_ALL)
    seen = {}
    h._remember_todo_list_lines = lambda sid, uid, todos: seen.update(texts=[t.text for t in todos])
    await h.handle_list_todos(_intent("show all my to-dos"), "s", USER)
    assert seen["texts"] == ["book the venue", "renew the domain"]


def test_the_word_list_is_gone():
    """The deleted write's readers: one, ``handle_list_todos``, which now reads the
    selector's outcome. None of the list's phrases is left in the handler module."""
    assert not hasattr(TodoIntentHandlers, "_wants_completed_todos")
    source = inspect.getsource(todo_handlers)
    for phrase in (
        '"all my todos"',
        '"all todos"',
        '"completed todos"',
        '"done todos"',
        '"finished todos"',
        '"including completed"',
        '"include completed"',
        '"show everything"',
    ):
        assert phrase not in source, phrase
