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


# --- every name a handlers module reads is bound (Arch, 2026-12-14) -------------------------------
# A method reads the chat module's top-level imports for free; a moved function does not. The
# syntax-tree comparison cannot see a missing import: the body is unchanged. On 2026-12-14 a moved
# handler read ``AsyncSessionFactory`` with no import in its new module, and its own ``except``
# turned the NameError into a polite reply, so only a behaviour test caught it.

_TODAYS_BUG = """
from __future__ import annotations

from typing import TYPE_CHECKING, Optional
{top_import}
if TYPE_CHECKING:
    from services.intent.intent_service import IntentService


async def persist_onboarding_projects(svc: "IntentService", user_id: str) -> None:
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as db_session:
        await db_session.commit()


async def handle_projects_query(svc: "IntentService", user_id: Optional[str] = None):
    try:
        async with AsyncSessionFactory.session_scope() as session:
            return [row for row in session if row]
    except Exception as e:
        svc.logger.error(f"Failed to list projects for user {{user_id}}: {{e}}")
        return None
"""


def test_the_name_check_catches_the_missing_import_of_2026_12_14():
    """The same shape: one function imports the name locally, the other reads it bare."""
    missing = ccm.undefined_names(_TODAYS_BUG.format(top_import=""))
    assert missing == ["handle_projects_query: `AsyncSessionFactory` (line 19)"]


def test_the_name_check_passes_once_the_module_imports_the_name():
    fixed = _TODAYS_BUG.format(
        top_import="from services.database.session_factory import AsyncSessionFactory\n"
    )
    assert ccm.undefined_names(fixed) == []


@pytest.mark.parametrize(
    "source, expected",
    [
        ("def f(a, *b, c=1, **d):\n    return a, b, c, d\n", []),
        ("def f():\n    x = [y for y in range(3)]\n    return x, len(x)\n", []),
        ("def f():\n    try:\n        pass\n    except Exception as e:\n        return e\n", []),
        ("def f():\n    import os\n    def g():\n        return os\n    return g\n", []),
        ("import os\nif os:\n    from a import B\ndef f():\n    return B\n", []),
        ("def f(svc: 'NotImported'):\n    return svc\n", []),  # a string annotation is not read
        ("def f():\n    return (lambda q: q + other)(1)\n", ["f: `other` (line 2)"]),
        ("X = 1\ndef f():\n    return X + Y\n", ["f: `Y` (line 3)"]),
        ("class K:\n    y = 1\n    def m(self):\n        return y\n", ["K: `y` (line 4)"]),
        ("print(nothing_binds_this)\n", ["module level: `nothing_binds_this` (line 1)"]),
    ],
)
def test_the_name_check_reads_scopes_as_python_does(source, expected):
    assert ccm.undefined_names(source) == expected


def _handler_modules():
    return sorted(p for p in HANDLERS.glob("*.py") if p.name != "__init__.py")


def test_every_handlers_module_binds_every_name_it_reads():
    """Holds on any tree, with no base ref: the durable half of the check."""
    modules = _handler_modules()
    assert len(modules) >= 5
    problems = {
        p.name: missing for p in modules if (missing := ccm.undefined_names(p.read_text(), p.name))
    }
    assert problems == {}


@pytest.mark.parametrize("path", _handler_modules(), ids=lambda p: p.name)
def test_dropping_a_used_top_level_import_is_caught_in_each_real_module(path):
    """The check can fail on the real files: remove one import a function reads, and it says so."""
    source = path.read_text()
    tree = ast.parse(source)
    # Names read when a function body runs. An annotation is not read (the modules use
    # ``from __future__ import annotations``), so a name used only in one is left out here.
    read_in_functions: set[str] = set()

    def runtime_loads(node: ast.AST) -> None:
        for field, value in ast.iter_fields(node):
            if field in ("annotation", "returns", "args", "decorator_list"):
                continue
            for child in value if isinstance(value, list) else [value]:
                if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
                    read_in_functions.add(child.id)
                if isinstance(child, ast.AST):
                    runtime_loads(child)

    for fn in tree.body:
        if isinstance(fn, ccm.FUNCS):
            for statement in fn.body:
                runtime_loads(statement)
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom) or node.module == "__future__":
            continue
        bound = [(a.asname or a.name) for a in node.names]
        used = [name for name in bound if name in read_in_functions]
        if not used:
            continue
        lines = source.splitlines(keepends=True)
        without = "".join(lines[: node.lineno - 1] + lines[node.end_lineno :])
        missing = ccm.undefined_names(without, path.name)
        assert any(f"`{used[0]}`" in line for line in missing), (path.name, used[0], missing)
        return
    pytest.fail(f"{path.name}: no top-level import is read by a function, so nothing was tried")


def test_the_real_projects_module_without_its_import_is_caught():
    """Arch's test, on the file the bug was in: drop the one import and the check must fail."""
    source = (HANDLERS / "projects.py").read_text()
    # At the start of a line: the other function's own copy of this import is indented.
    line = "\nfrom services.database.session_factory import AsyncSessionFactory\n"
    assert source.count(line) == 1, "the top-level import this test removes"
    missing = ccm.undefined_names(source.replace(line, "\n"), "projects.py")
    assert len(missing) == 1 and missing[0].startswith(
        "handle_projects_query: `AsyncSessionFactory` (line "
    ), missing
