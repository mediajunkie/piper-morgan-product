"""Issue 2844: the to-dos page's Remove question names the to-do.

Served on beta b08a72ade0 (Web, 2026-12-25): pressing Remove opened ``Remove this
to-do?`` with nothing saying which row. The Documents page's question names its row.

CXO's ruling on the issue: the heading reads ``Remove "<title>"?``; the body is
unchanged; a long title is cut (Lead picks the cut: 60 characters and an ellipsis).

Layer: the page's own function, taken from the template's source and run in node
against a stand-in for the loaded list, plus source pins. Not a rendered page.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
TEMPLATE = REPO_ROOT / "templates" / "todos.html"
BODY = "I'll remove this from your list. This can't be undone."


def _source() -> str:
    return TEMPLATE.read_text()


def _heading_function() -> str:
    src = _source()
    start = src.index("const REMOVE_TITLE_MAX")
    end = src.index("// Delete todo", start)
    return src[start:end]


def _headings(todos, ids):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed; the source pins in this file still ran")
    script = (
        "const window = {_allTodos: "
        + json.dumps(todos)
        + "};\n"
        + _heading_function()
        + "\nconsole.log(JSON.stringify("
        + json.dumps(ids)
        + ".map(removeTodoHeading)));\n"
    )
    out = subprocess.run([node, "-e", script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_the_dialog_takes_its_heading_from_the_row_and_keeps_the_body():
    src = _source()
    assert "title: removeTodoHeading(todoId)," in src
    assert "title: 'Remove this to-do?'" not in src  # the fixed heading is the fallback only
    assert src.count(f'message: "{BODY}"') == 1


def test_the_loaded_list_is_kept_for_the_lookup():
    src = _source()
    assert "window._allTodos = todos;" in src
    # The title is found by id; it never enters the onclick string (as #1581 for files).
    assert re.search(r"onclick=\"deleteTodo\('\$\{escapeAttr\(todo\.id\)\}'\)\"", src)


def test_the_heading_names_the_to_do():
    todos = [
        {"id": "a1", "text": "tune the brass compass"},
        {"id": "b2", "text": "  oil the weather vane  "},
        {"id": 7, "text": "file the tide tables"},
    ]
    assert _headings(todos, ["a1", "b2", "7"]) == [
        'Remove "tune the brass compass"?',
        'Remove "oil the weather vane"?',
        'Remove "file the tide tables"?',
    ]


def test_a_long_title_is_cut_at_sixty_characters():
    long = "x" * 61
    exact = "y" * 60
    spaced = ("word " * 12) + "tail that goes past the cut"
    got = _headings(
        [{"id": "1", "text": long}, {"id": "2", "text": exact}, {"id": "3", "text": spaced}],
        ["1", "2", "3"],
    )
    assert got[0] == 'Remove "' + "x" * 60 + '…"?'
    assert got[1] == 'Remove "' + exact + '"?'  # exactly sixty is not cut
    assert got[2] == 'Remove "' + spaced[:60].rstrip() + '…"?'  # no space before the ellipsis


def test_a_row_that_is_not_in_the_list_or_has_no_text_keeps_the_plain_question():
    todos = [{"id": "1", "text": ""}, {"id": "2", "text": "   "}, {"id": "3"}]
    assert _headings(todos, ["1", "2", "3", "missing"]) == ["Remove this to-do?"] * 4


def test_a_title_with_markup_is_passed_as_text():
    # The dialog draws its title with textContent (web/static/js/dialog.js), so the
    # heading function returns the title as it is and nothing here builds markup.
    got = _headings([{"id": "1", "text": '<img src=x onerror="alert(1)">'}], ["1"])
    assert got == ['Remove "<img src=x onerror="alert(1)">"?']
    dialog = (REPO_ROOT / "web" / "static" / "js" / "dialog.js").read_text()
    assert "title.textContent = config.title" in dialog
