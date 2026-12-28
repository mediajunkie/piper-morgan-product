"""Issue 2852: the zone getter has one seam, so a test's stand-in cannot leak.

Concept: a function a test replaces is looked up where it lives, at the moment of use.

Six modules bound ``user_timezone_name`` by name at import. A test that replaced the
getter on ``datetime_utils`` while one of them was imported for the first time left its
stand-in bound there for the rest of the process, and a test that replaced it later
was not seen. Arch's ruling (mail 01MAYJCJVKNNEVCBWA6BVE51YH): every module reads
``datetime_utils.user_timezone_name`` at call time, pinned by a walk of the syntax
tree. An import inside a function reads the getter at call time and is allowed.

Layer: source (the walk) and ``_resolve_user_today`` called directly. No model, no store.
"""

import ast
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

ROOT = Path(__file__).resolve().parents[4]
GETTER = "user_timezone_name"
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)


def _bound_at_import(tree: ast.AST) -> list:
    """Line numbers of imports that bind the getter when the module is imported: any
    ``from …datetime_utils import user_timezone_name`` (under any alias) that is not
    inside a function. A class body or a module-level ``if`` or ``try`` counts."""
    found = []

    def walk(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, _FUNCTIONS):
                continue
            if (
                isinstance(child, ast.ImportFrom)
                and (child.module or "").split(".")[-1] == "datetime_utils"
                and any(alias.name == GETTER for alias in child.names)
            ):
                found.append(child.lineno)
            walk(child)

    walk(tree)
    return found


def _python_files():
    for top in ("services", "web"):
        yield from sorted((ROOT / top).rglob("*.py"))


def test_no_module_binds_the_zone_getter_at_import():
    offenders = []
    files = 0
    for path in _python_files():
        files += 1
        for line in _bound_at_import(ast.parse(path.read_text())):
            offenders.append(f"{path.relative_to(ROOT)}:{line}")

    assert files > 500, files
    assert offenders == [], (
        "Read the getter as datetime_utils.user_timezone_name(...) at call time, or "
        f"import it inside the function that uses it: {offenders}"
    )


@pytest.mark.parametrize(
    "source, expected",
    [
        ("from services.utils.datetime_utils import user_timezone_name\n", [1]),
        (
            "from services.utils.datetime_utils import (\n    utc_now,\n    user_timezone_name as tz,\n)\n",
            [1],
        ),
        ("class A:\n    from services.utils.datetime_utils import user_timezone_name\n", [2]),
        (
            "try:\n    from .datetime_utils import user_timezone_name\nexcept ImportError:\n    pass\n",
            [2],
        ),
        ("def f():\n    from services.utils.datetime_utils import user_timezone_name\n", []),
        ("async def f():\n    from services.utils.datetime_utils import user_timezone_name\n", []),
        ("from services.utils import datetime_utils\n", []),
        ("from services.utils.datetime_utils import utc_now\n", []),
    ],
    ids=[
        "plain",
        "multi-line with an alias",
        "class body",
        "module-level try",
        "in a function",
        "in an async function",
        "the module itself",
        "another name",
    ],
)
def test_the_walk_finds_what_it_should(source, expected):
    assert _bound_at_import(ast.parse(source)) == expected


@pytest.mark.asyncio
async def test_a_later_stand_in_is_seen_and_does_not_outlive_its_test(monkeypatch):
    """The fault as the issue met it: ``context_assembler`` is already imported, and a
    stand-in put on ``datetime_utils`` afterwards must still reach
    ``_resolve_user_today``; a second stand-in must replace the first."""
    from services.intent_service import context_assembler
    from services.utils import datetime_utils

    monkeypatch.setattr(datetime_utils, GETTER, AsyncMock(return_value="Asia/Tokyo"))
    _, zone = await context_assembler._resolve_user_today(str(uuid4()))
    assert zone == ZoneInfo("Asia/Tokyo")

    monkeypatch.setattr(datetime_utils, GETTER, AsyncMock(return_value="America/Los_Angeles"))
    _, zone = await context_assembler._resolve_user_today(str(uuid4()))
    assert zone == ZoneInfo("America/Los_Angeles")

    assert not hasattr(context_assembler, GETTER)
