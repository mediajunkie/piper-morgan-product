"""Issue 2580: a handler moved out of the chat module leaves a true delegator behind.

``scripts/check_chat_move.py`` compares a move with its base ref when it lands. That comparison
needs the base, so it cannot run here for ever. These pins hold on any tree: every function in a
handlers module that was an ``IntentService`` method still has a method of that name on the class,
and that method does nothing but import the function and return a call that passes every parameter
through. A delegator that grew logic of its own would be chat-path code no source pin reads.
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HANDLERS = ROOT / "services" / "intent_service" / "handlers"

_spec = importlib.util.spec_from_file_location(
    "check_chat_move", ROOT / "scripts" / "check_chat_move.py"
)
ccm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ccm)


def _moved_pairs():
    """(handlers file, function, method on the class) for every moved method on this tree."""
    chat = ast.parse((ROOT / ccm.CHAT).read_text())
    methods = {n.name: n for n in ccm._service_class(chat).body if isinstance(n, ccm.FUNCS)}
    pairs = []
    for path in sorted(HANDLERS.glob("*.py")):
        if path.name == "__init__.py":
            continue
        rel = path.relative_to(ROOT).as_posix()
        for fn in ast.parse(path.read_text()).body:
            if not isinstance(fn, ccm.FUNCS):
                continue
            origin = next((m for m in methods if m == fn.name or m.lstrip("_") == fn.name), None)
            if origin is not None:
                pairs.append((rel, fn, methods[origin]))
    return pairs


def test_there_are_moved_handlers_to_check():
    """The denominator: step 1 moved 13 methods. A later step raises this; none lowers it."""
    assert len(_moved_pairs()) >= 13


def test_every_moved_method_is_a_pass_through_delegator():
    problems = []
    for rel, fn, method in _moved_pairs():
        why = ccm._delegator_problem(method, fn.name, rel[:-3].replace("/", "."))
        if why:
            problems.append(f"IntentService.{method.name}: {why}")
    assert problems == []


def test_no_moved_function_reads_self():
    for _rel, fn, method in _moved_pairs():
        names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
        assert "self" not in names, fn.name
        if not ccm._is_static(method):
            assert fn.args.args[0].arg == "svc", fn.name


def _fn(source: str) -> ast.AST:
    return ast.parse(source).body[0]


def test_the_comparison_reads_svc_as_self_and_ignores_layout():
    old = _fn(
        "async def _handle_x(self, a, b=1):\n    '''Doc.\n\n    More.\n    '''\n    return self.y(a, b)\n"
    )
    new = _fn(
        "async def handle_x(svc: 'IntentService', a, b=1):\n"
        "    '''Doc.\n\n        More.\n    '''\n"
        "    return svc.y(\n        a,\n        b,\n    )\n"
    )
    assert ccm._comparable(old, moved=False) == ccm._comparable(new, moved=True)


@pytest.mark.parametrize(
    "changed",
    [
        "async def handle_x(svc, a, b=1):\n    return svc.y(a, a)\n",  # an argument
        "async def handle_x(svc, a, b=2):\n    return svc.y(a, b)\n",  # a default
        "async def handle_x(svc, a, b=1):\n    return svc.z(a, b)\n",  # a name
        "def handle_x(svc, a, b=1):\n    return svc.y(a, b)\n",  # async dropped
        "async def handle_x(svc, a, b=1):\n    svc.y(a, b)\n    return svc.y(a, b)\n",  # a statement
    ],
)
def test_the_comparison_catches_a_change(changed):
    old = _fn("async def _handle_x(self, a, b=1):\n    return self.y(a, b)\n")
    assert ccm._comparable(old, moved=False) != ccm._comparable(_fn(changed), moved=True)


@pytest.mark.parametrize(
    "body,expected",
    [
        ("from m import handle_x\n        return await handle_x(self, a, k=k)", None),
        ("from m import handle_x\n        return await handle_x(self, a)", "return is not"),
        (
            "from m import handle_x\n        a = 1\n        return await handle_x(self, a, k=k)",
            "body has 3",
        ),
        (
            "from other import handle_x\n        return await handle_x(self, a, k=k)",
            "not the import",
        ),
    ],
)
def test_the_delegator_shape_is_strict(body, expected):
    cls = ast.parse(f"class C:\n    async def _handle_x(self, a, *, k=None):\n        {body}\n")
    why = ccm._delegator_problem(cls.body[0].body[0], "handle_x", "m")
    assert (why is None) if expected is None else (why is not None and expected in why)
