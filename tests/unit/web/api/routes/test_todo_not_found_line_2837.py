"""Issue 2837: a to-do that isn't there is answered in CXO's words, with no id.

The /todos page puts a route's ``detail`` straight into a toast
(``ToastMessages.error(..., { body: error.detail })``), so the four routes that look a
to-do up by id used to show ``To-do not found: <id>``. CXO's line (mail
01MAQ464WSM284Q1Z3671BKPMR): ``I couldn't find that to-do.`` The id goes to the log.
"""

import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from structlog.testing import capture_logs

from web.api.routes import todos
from web.api.routes.todos import (
    TODO_NOT_FOUND_LINE,
    complete_todo,
    delete_todo,
    get_todo,
    update_todo,
)

ROOT = Path(__file__).resolve().parents[5]
CLAIMS = SimpleNamespace(sub="user-abc")
TODO_ID = "5f0c1a9e-0000-4000-8000-00000000beef"


def _no_such_todo():
    return SimpleNamespace(get_todo_by_id=AsyncMock(return_value=None))


async def _call(route):
    repo = _no_such_todo()
    if route is update_todo:
        # Called directly, so the Query defaults must be given as plain values.
        return await route(
            todo_id=TODO_ID,
            title="New title",
            description=None,
            todo_status=None,
            priority=None,
            current_user=CLAIMS,
            todo_repo=repo,
        )
    return await route(todo_id=TODO_ID, current_user=CLAIMS, todo_repo=repo)


def test_the_line_is_cxos_words():
    assert TODO_NOT_FOUND_LINE == "I couldn't find that to-do."


@pytest.mark.parametrize("route", [get_todo, update_todo, delete_todo, complete_todo])
async def test_a_missing_todo_is_answered_without_its_id(route):
    with capture_logs() as logs:
        with pytest.raises(HTTPException) as raised:
            await _call(route)
    assert raised.value.status_code == 404
    assert raised.value.detail == "I couldn't find that to-do."
    assert TODO_ID not in str(raised.value.detail)
    # The id is still there for an operator, in the log.
    assert [
        entry
        for entry in logs
        if entry["event"] == "todo_not_found" and entry["todo_id"] == TODO_ID
    ], logs


def test_no_route_message_in_the_file_is_built_from_an_id():
    """A ``detail`` a person can read is a fixed line: no f-string with a name in it in
    any ``HTTPException(...)`` of the to-do routes."""
    tree = ast.parse((ROOT / "web/api/routes/todos.py").read_text(encoding="utf-8"))
    built = []
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", "").endswith("Exception")):
            continue
        for keyword in node.keywords:
            if keyword.arg == "detail" and isinstance(keyword.value, ast.JoinedStr):
                if any(
                    "id" in ast.unparse(part).lower()
                    for part in keyword.value.values
                    if isinstance(part, ast.FormattedValue)
                ):
                    built.append(node.lineno)
    assert built == []
    assert "To-do not found" not in (ROOT / "web/api/routes/todos.py").read_text(encoding="utf-8")


def test_the_page_shows_the_routes_line():
    """Why the words matter: the page prints ``detail``. If the page stops doing that,
    this pin's premise has changed and it should be re-read."""
    page = (ROOT / "templates/todos.html").read_text(encoding="utf-8")
    assert "body: error.detail" in page
    assert todos.TODO_NOT_FOUND_LINE
