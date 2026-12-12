"""Issue 2582 step 1: the helper that keeps one test's global engine out of the next.

LAYER: the helper against the real ``DatabaseConnection`` class with a made-up engine (no
database), plus a source census of the test tree. The count that matters, ``loop
mismatches: 0`` in a full suite's summary, is read from a run, not asserted here.
"""

from __future__ import annotations

import ast
import asyncio
import weakref
from pathlib import Path

import pytest

from tests.utils import global_engine
from tests.utils.global_engine import close_or_forget_global_engine, forget_global_engine

TESTS = Path(__file__).resolve().parents[1]


class _Engine:
    def __init__(self):
        self.disposed = 0

    async def dispose(self):
        self.disposed += 1


@pytest.fixture
def connection(monkeypatch):
    """A fresh DatabaseConnection standing in for the global one, never initialized for real."""
    from services.database.connection import DatabaseConnection

    conn = DatabaseConnection()
    monkeypatch.setattr(global_engine, "_db", lambda: conn)
    return conn


def _built_on(conn, loop) -> _Engine:
    engine = _Engine()
    conn.engine = engine
    conn.async_session = object()
    conn._initialized = True
    conn._engine_loop_ref = weakref.ref(loop)
    conn._engine_loop_id = id(loop)
    return engine


def _is_forgotten(conn) -> bool:
    return (
        conn.engine is None
        and conn.async_session is None
        and conn._initialized is False
        and conn._engine_loop_ref is None
        and conn._engine_loop_id is None
    )


async def test_nothing_built_does_nothing(connection):
    assert await close_or_forget_global_engine() == "none"
    assert forget_global_engine() is False


async def test_an_engine_built_on_this_loop_is_closed_on_it(connection):
    engine = _built_on(connection, asyncio.get_running_loop())
    assert await close_or_forget_global_engine() == "closed"
    assert engine.disposed == 1
    assert connection._initialized is False and connection._engine_loop_ref is None


async def test_an_engine_whose_loop_is_closed_is_forgotten_and_never_disposed(connection):
    gone = asyncio.new_event_loop()
    gone.close()
    engine = _built_on(connection, gone)
    assert await close_or_forget_global_engine() == "forgotten"
    assert engine.disposed == 0  # a dispose from another loop is the fault itself
    assert _is_forgotten(connection)


async def test_an_engine_whose_loop_was_collected_is_forgotten(connection):
    gone = asyncio.new_event_loop()
    engine = _built_on(connection, gone)
    gone.close()
    del gone
    import gc

    gc.collect()
    assert connection._engine_loop_ref() is None
    assert await close_or_forget_global_engine() == "forgotten"
    assert engine.disposed == 0
    assert _is_forgotten(connection)


async def test_an_engine_on_another_open_loop_is_left_to_its_owner(connection):
    """A module-scoped ``TestClient(app)`` owns an engine on its own loop for many tests."""
    other = asyncio.new_event_loop()
    try:
        engine = _built_on(connection, other)
        assert await close_or_forget_global_engine() == "left"
        assert engine.disposed == 0
        assert connection._initialized is True and connection.engine is engine
    finally:
        other.close()


async def test_a_module_nobody_imported_has_built_nothing(monkeypatch):
    """The helper never imports: a test may have broken imports on purpose, and the rule runs
    around it (the full suite caught this as a teardown error in the 1306 backfill test)."""
    import builtins
    import sys

    monkeypatch.delitem(sys.modules, "services.database.connection", raising=False)

    def _refuse(name, *args, **kwargs):
        raise ImportError(f"import refused in this test: {name}")

    # only around the two calls: pytest itself imports between a test and its teardown
    with monkeypatch.context() as refused:
        refused.setattr(builtins, "__import__", _refuse)
        closed = await close_or_forget_global_engine()
        forgot = forget_global_engine()
    assert closed == "none"
    assert forgot is False


def test_forget_clears_every_field_step_0_reads(connection):
    loop = asyncio.new_event_loop()
    try:
        engine = _built_on(connection, loop)
        assert forget_global_engine() is True
        assert engine.disposed == 0
        assert _is_forgotten(connection)
    finally:
        loop.close()


def test_conftest_runs_the_rule_before_and_after_every_test():
    source = (TESTS / "conftest.py").read_text("utf-8")
    fixture = source.split("async def _2582_no_leftover_global_engine", 1)[1].split("\n\n\n", 1)[0]
    before, after = fixture.split("    yield\n")
    assert "await close_or_forget_global_engine()" in before
    assert "await close_or_forget_global_engine()" in after
    head = source.split("async def _2582_no_leftover_global_engine", 1)[0].rstrip().splitlines()[-1]
    assert head == "@pytest_asyncio.fixture(autouse=True)"


# --- the census: a fixture wider than one test that starts the app -------------------------

_WIDE = {"module", "session", "class", "package"}


def _fixture_scope(func: ast.AST) -> str | None:
    for dec in getattr(func, "decorator_list", []):
        if not isinstance(dec, ast.Call):
            continue
        name = ast.unparse(dec.func)
        if not name.endswith("fixture"):
            continue
        for kw in dec.keywords:
            if kw.arg == "scope" and isinstance(kw.value, ast.Constant):
                return kw.value.value
    return None


def _starts_the_app(func: ast.AST) -> list[ast.AST]:
    """``with TestClient(...)`` blocks: the context-manager form runs the app's lifespan."""
    found = []
    for node in ast.walk(func):
        if isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                call = item.context_expr
                if isinstance(call, ast.Call) and ast.unparse(call.func).endswith("TestClient"):
                    found.append(node)
    return found


def _wide_app_fixtures() -> list[tuple[str, ast.AST, ast.AST]]:
    out = []
    for path in sorted(TESTS.rglob("*.py")):
        try:
            tree = ast.parse(path.read_text("utf-8"))
        except SyntaxError:
            continue
        for func in ast.walk(tree):
            if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if _fixture_scope(func) not in _WIDE:
                continue
            for block in _starts_the_app(func):
                out.append((f"{path.relative_to(TESTS)}::{func.name}", func, block))
    return out


def test_the_census_finds_the_fixture_the_trace_named():
    names = [name for name, _, _ in _wide_app_fixtures()]
    assert "api/test_standup_api.py::client" in names


def test_every_wide_fixture_that_starts_the_app_forgets_a_leftover_engine_first():
    """Such a fixture sets up before any function-scoped teardown has run for it, so the
    conftest rule cannot protect it. It calls ``forget_global_engine()`` itself, on a line
    before its ``with TestClient(...)``. A new one written without that fails here, not as a
    stray ``loop mismatches`` count in the suite's summary."""
    missing = []
    for name, func, block in _wide_app_fixtures():
        calls = [
            node.lineno
            for node in ast.walk(func)
            if isinstance(node, ast.Call) and ast.unparse(node.func) == "forget_global_engine"
        ]
        if not any(line < block.lineno for line in calls):
            missing.append(name)
    assert missing == []
