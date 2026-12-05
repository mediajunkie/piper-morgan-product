"""Issue 2525: on OpenAI the router returns a list of new titles under ``targets``.

Measured 2026-12-05, six of six on OpenAI's router model: "Add three todos for the launch:
draft brief, book venue, send invites" came back ``{"targets": ["draft brief", "book venue",
"send invites"]}``. The create path read ``items`` and ``titles`` only, so the turn stored
nothing and said it didn't catch the ask. Arch's ruling (12-05): read ``targets`` on create
only when ``items`` and ``titles`` are absent, each element under the items' word-set guard;
a reference token (``all``, ``last``, an ordinal, a range) refuses the whole list, because on
every other todo op ``targets`` names stored todos; a ``name:`` prefix is dropped.

LAYER: the handler's own title chain (``_router_todo_items``, ``resolve_create_titles``) and
``handle_create_todo`` with the todo service replaced at its one seam. No router call.
DENOMINATOR: the measured args; precedence under ``items`` and ``titles``; each reference
token kind; the ``name:`` prefix; the word-set guard; a string where a list is expected; one
element; the whole turn.
"""

import types
from unittest.mock import AsyncMock, MagicMock

import pytest

from services.domain.models import Intent
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.shared_types import IntentCategory

MSG = "Add three todos for the launch: draft brief, book venue, send invites"
THREE = ["draft brief", "book venue", "send invites"]
USER = "11111111-1111-1111-1111-111111111111"


def _intent(message, args=None):
    ctx = {"original_message": message}
    if args is not None:
        ctx["inversion_args"] = args
    return Intent(
        original_message=message,
        category=IntentCategory.EXECUTION,
        action="create_todo",
        confidence=1.0,
        context=ctx,
    )


def _items(message, args):
    return TodoIntentHandlers._router_todo_items(_intent(message, args), message)


def test_the_measured_openai_args_yield_the_three_titles():
    assert _items(MSG, {"targets": THREE}) == THREE


def test_items_wins_over_targets():
    assert _items(MSG, {"items": ["draft brief"], "targets": THREE}) == ["draft brief"]


def test_titles_wins_over_targets():
    assert _items(MSG, {"titles": ["book venue"], "targets": THREE}) == ["book venue"]


def test_an_items_list_that_fails_its_guard_does_not_fall_through_to_targets():
    """``items`` present and refused stays refused: ``targets`` is read only when
    ``items`` and ``titles`` are ABSENT."""
    assert _items(MSG, {"items": ["buy a boat"], "targets": THREE}) == []


@pytest.mark.parametrize(
    "token",
    ["all", "ALL", "last", "Last", "1", "#2", "3", "1-3", "#1 - #2", "2–4", '"all"', " last "],
)
def test_a_reference_token_refuses_the_whole_list(token):
    """On complete, delete and clear, ``targets`` names stored todos. One such token in
    the list and nothing is read as a title, however the other elements look."""
    message = f"add todos: draft brief, {token}, book venue"
    assert _items(message, {"targets": ["draft brief", token, "book venue"]}) == []
    assert _items(f"add a todo: {token}", {"targets": [token]}) == []


def test_the_reference_test_is_the_resolvers_own():
    import inspect

    src = inspect.getsource(TodoIntentHandlers._router_todo_items)
    assert "_is_positional(" in src
    assert "re.compile" not in src and "re.match" not in src and "re.search" not in src


def test_a_name_prefix_is_dropped_as_the_resolver_drops_it():
    assert (
        _items(MSG, {"targets": ["name:draft brief", 'name: "book venue"', "send invites"]})
        == THREE
    )


def test_an_empty_name_prefix_refuses():
    assert _items(MSG, {"targets": ["name:", "book venue"]}) == []


def test_a_word_the_person_did_not_say_refuses_the_whole_list():
    assert _items(MSG, {"targets": ["draft brief", "book the big venue"]}) == []


@pytest.mark.parametrize("value", ["draft brief, book venue", "all", 3, {"a": 1}, [], [3], [""]])
def test_only_a_list_of_non_empty_strings_is_read(value):
    """A string is never split here (the 2094 rule holds for ``targets`` too)."""
    assert _items(MSG, {"targets": value}) == []


def test_one_element_is_one_title():
    message = "add a todo: draft brief"
    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    assert h.resolve_create_titles(_intent(message, {"targets": ["draft brief"]}), message) == [
        "draft brief"
    ]


def test_without_targets_the_chain_is_unchanged():
    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    for message, args, want in [
        ("add a todo to web test one", {"name": "web test one"}, ["web test one"]),
        ("add a todo: zz buy milk", {"name": "buy milk"}, ["zz buy milk"]),
        ("add todo buy oat milk", {"text": "buy oat milk"}, ["buy oat milk"]),
        (MSG, {"items": THREE, "context": "launch"}, THREE),
    ]:
        assert h.resolve_create_titles(_intent(message, args), message) == want


def test_targets_is_named_as_consumed_by_the_create_path():
    assert "targets" in TodoIntentHandlers.create_consumed_router_keys()
    assert TodoIntentHandlers.ROUTER_TODO_TARGETS_KEY == "targets"


@pytest.mark.asyncio
async def test_the_whole_turn_creates_three_todos_and_names_them():
    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    created = []

    async def create_todo(user_id, text, priority="medium", **_):
        todo = types.SimpleNamespace(
            id=f"t-{len(created) + 1}", text=text, priority=priority, completed=False
        )
        created.append(todo)
        return todo

    h.todo_service = MagicMock()
    h.todo_service.create_todo = AsyncMock(side_effect=create_todo)
    reply = await h.handle_create_todo(_intent(MSG, {"targets": THREE}), "s-1", USER)
    assert [t.text for t in created] == THREE
    for title in THREE:
        assert title in reply
    assert "didn't catch" not in reply


@pytest.mark.asyncio
async def test_the_whole_turn_with_a_reference_token_writes_nothing():
    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    h.todo_service = MagicMock()
    h.todo_service.create_todo = AsyncMock()
    message = "Add three todos for the launch: all"
    reply = await h.handle_create_todo(_intent(message, {"targets": ["all"]}), "s-1", USER)
    h.todo_service.create_todo.assert_not_called()
    assert "didn't catch" in reply
