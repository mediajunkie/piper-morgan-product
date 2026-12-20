"""2582 step 2: the server's lifespan owns the global engine, and ``session_scope_no_autocommit()`` never commits.

LAYER: the startup phase and the session factory, with the engine and the session replaced by
stand-ins. No database, no server.

Two things are pinned:

- **The engine is built first, on the serving loop, and disposed last.** A session asked for
  after start-up on that loop is not a loop mismatch (step 0's count).
- **``session_scope_no_autocommit()`` keeps ``session_scope_fresh()``'s commit behaviour:** it never commits. A
  call site moved off the per-call engine must not turn a silently discarded write into a write
  that lands (the plan's first hazard). ``session_scope()`` still commits (contract 1193).
"""

from __future__ import annotations

import ast
import asyncio
import inspect
from collections import Counter
from pathlib import Path

import pytest

import services.database.connection as connection
import services.database.session_factory as session_factory
import web.startup as startup
from services.database.session_factory import AsyncSessionFactory

# conftest's autouse fixture replaces ``session_scope`` and ``session_scope_no_autocommit`` on the class for every
# test. These are the real ones, taken at import, before any fixture has run.
_REAL_READ_SCOPE = AsyncSessionFactory.__dict__["session_scope_no_autocommit"].__func__
_REAL_SESSION_SCOPE = AsyncSessionFactory.__dict__["session_scope"].__func__
_REAL_FRESH_SCOPE = AsyncSessionFactory.__dict__["session_scope_fresh"].__func__


class _Session:
    def __init__(self):
        self.calls = []

    async def commit(self):
        self.calls.append("commit")

    async def rollback(self):
        self.calls.append("rollback")

    async def close(self):
        self.calls.append("close")


def _one_session(monkeypatch) -> _Session:
    session = _Session()

    async def _create_session():
        return session

    monkeypatch.setattr(AsyncSessionFactory, "create_session", staticmethod(_create_session))
    return session


# --------------------------------------------------------------------------- session_scope_no_autocommit


async def test_read_scope_never_commits_on_a_clean_exit(monkeypatch):
    session = _one_session(monkeypatch)
    async with _REAL_READ_SCOPE() as given:
        assert given is session
    assert session.calls == ["close"]


async def test_read_scope_rolls_back_and_reraises_on_an_error(monkeypatch):
    session = _one_session(monkeypatch)
    with pytest.raises(ValueError):
        async with _REAL_READ_SCOPE():
            raise ValueError("the caller failed")
    assert session.calls == ["rollback", "close"]


async def test_a_commit_the_caller_makes_itself_is_the_only_commit(monkeypatch):
    session = _one_session(monkeypatch)
    async with _REAL_READ_SCOPE() as given:
        await given.commit()
    assert session.calls == ["commit", "close"]


async def test_session_scope_still_commits(monkeypatch):
    session = _one_session(monkeypatch)
    async with _REAL_SESSION_SCOPE():
        pass
    assert session.calls == ["commit", "close"]


async def test_read_scope_and_the_fresh_scope_treat_the_session_the_same(monkeypatch):
    """The same calls on the session, clean and failing: the only difference is the engine."""

    def _fresh_with(session):
        class _Engine:
            async def dispose(self):
                return None

        monkeypatch.setattr(
            AsyncSessionFactory,
            "_create_fresh_engine_and_session",
            staticmethod(lambda: (_Engine(), session)),
        )

    for fails in (False, True):
        read, fresh = _Session(), _Session()

        async def _create_session(read=read):
            return read

        monkeypatch.setattr(AsyncSessionFactory, "create_session", staticmethod(_create_session))
        _fresh_with(fresh)
        for scope in (_REAL_READ_SCOPE, _REAL_FRESH_SCOPE):
            try:
                async with scope():
                    if fails:
                        raise ValueError("the caller failed")
            except ValueError:
                pass
        assert read.calls == fresh.calls, (fails, read.calls, fresh.calls)


def test_read_scope_source_has_no_commit():
    """A later edit that adds a commit here would bring back the hazard; the source is pinned."""
    source = Path(inspect.getsourcefile(session_factory)).read_text()
    tree = ast.parse(source)
    node = next(
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.AsyncFunctionDef) and n.name == "session_scope_no_autocommit"
    )
    called = {
        c.func.attr
        for c in ast.walk(node)
        if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
    }
    assert "commit" not in called
    assert {"rollback", "close", "create_session"} <= called


# --------------------------------------------------------------------------- the lifespan


def test_the_engine_phase_is_first_so_it_starts_first_and_stops_last():
    phases = startup.StartupManager(app=object()).phases
    assert phases[0] is startup.DatabaseEnginePhase
    assert phases.count(startup.DatabaseEnginePhase) == 1
    assert hasattr(startup.DatabaseEnginePhase, "shutdown")  # stopped in reverse: last


def _stand_in_connection(monkeypatch):
    class _Engine:
        disposed_on = None

        async def dispose(self):
            _Engine.disposed_on = asyncio.get_running_loop()

    monkeypatch.setattr(connection, "LOOP_MISMATCHES", Counter())
    monkeypatch.setattr(connection, "SESSION_CALLS", Counter())
    monkeypatch.setattr(connection, "create_async_engine", lambda *a, **k: _Engine())
    monkeypatch.setattr(connection, "async_sessionmaker", lambda *a, **k: lambda: "a-session")
    db = connection.DatabaseConnection()
    monkeypatch.setattr(connection, "db", db)
    return db, _Engine


async def test_startup_builds_the_engine_on_the_running_loop_and_shutdown_disposes_it_there(
    monkeypatch,
):
    db, engine = _stand_in_connection(monkeypatch)
    assert not db._initialized

    await startup.DatabaseEnginePhase.startup(app=object())
    assert db._initialized
    assert db._engine_loop_ref() is asyncio.get_running_loop()

    # A request's session on the serving loop: counted, and not a mismatch.
    assert await db.get_session() == "a-session"
    assert connection.SESSION_CALLS == {"get_session": 1}
    assert sum(connection.LOOP_MISMATCHES.values()) == 0

    await startup.DatabaseEnginePhase.shutdown(app=object())
    assert not db._initialized
    assert engine.disposed_on is asyncio.get_running_loop()


def test_an_engine_built_on_another_loop_before_the_lifespan_is_warned_about(monkeypatch):
    """Arch's condition: built in one ``asyncio.run``, then the phase runs on a new loop."""
    db, _ = _stand_in_connection(monkeypatch)
    events = []
    monkeypatch.setattr(
        startup.logger, "warning", lambda event, **kw: events.append(("warning", event, kw))
    )
    monkeypatch.setattr(
        startup.logger, "info", lambda event, **kw: events.append(("info", event, kw))
    )

    asyncio.run(db.initialize())  # built early, on a loop that has now ended
    built_on = db._engine_loop_id
    early_engine = db.engine

    async def _start():
        await startup.DatabaseEnginePhase.startup(app=object())
        return id(asyncio.get_running_loop())

    asyncio.run(_start())  # the start is not stopped

    assert db.engine is early_engine  # initialize() was a no-op: the fault, now said aloud
    assert [(level, event) for level, event, _ in events] == [
        ("warning", "database_engine_built_before_lifespan")
    ]
    fields = events[0][2]
    assert fields["engine_loop_id"] == built_on
    assert set(fields) == {"engine_loop_id", "serving_loop_id"}


async def test_an_engine_built_on_the_serving_loop_is_not_warned_about(monkeypatch):
    db, _ = _stand_in_connection(monkeypatch)
    events = []
    monkeypatch.setattr(startup.logger, "warning", lambda event, **kw: events.append(event))
    monkeypatch.setattr(startup.logger, "info", lambda event, **kw: events.append(event))

    await startup.DatabaseEnginePhase.startup(app=object())
    assert events == ["database_engine_owned_by_lifespan"]

    # Built earlier on this same loop (a second start in one process): still no warning.
    events.clear()
    await startup.DatabaseEnginePhase.startup(app=object())
    assert events == ["database_engine_owned_by_lifespan"]


async def test_a_second_initialize_after_startup_builds_nothing(monkeypatch):
    """The hand-written ``await db.initialize()`` calls left in routes stay harmless."""
    db, _ = _stand_in_connection(monkeypatch)
    await startup.DatabaseEnginePhase.startup(app=object())
    first = db.engine
    await db.initialize()
    assert db.engine is first


async def test_the_manager_runs_the_engine_phase_before_every_other_and_stops_it_after(
    monkeypatch,
):
    order = []

    def _phase(name):
        class _P:
            @staticmethod
            async def startup(app):
                order.append(("start", name))

            @staticmethod
            async def shutdown(app):
                order.append(("stop", name))

        return _P

    manager = startup.StartupManager(app=object())
    real_first = manager.phases[0]
    assert real_first is startup.DatabaseEnginePhase
    monkeypatch.setattr(real_first, "startup", staticmethod(_phase("engine").startup))
    monkeypatch.setattr(real_first, "shutdown", staticmethod(_phase("engine").shutdown))
    manager.phases = [real_first, _phase("a"), _phase("b")]

    for phase in manager.phases:  # startup()'s loop, without its log-filter tail
        await phase.startup(manager.app)
    await manager.shutdown()

    assert order[0] == ("start", "engine")
    assert order[-1] == ("stop", "engine")
    assert order == [
        ("start", "engine"),
        ("start", "a"),
        ("start", "b"),
        ("stop", "b"),
        ("stop", "a"),
        ("stop", "engine"),
    ]
