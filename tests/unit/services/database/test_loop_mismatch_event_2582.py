"""2582 step 0: a session asked for on another event loop is counted and logged, and nothing
else changes.

LAYER: ``DatabaseConnection`` with the engine and session factory replaced by stand-ins, driven on
two real event loops. No database. The measurement must never change behaviour: the session is
returned as before, on either loop.
"""

from __future__ import annotations

import asyncio
from collections import Counter

import services.database.connection as connection
from services.database.connection import DatabaseConnection


def _connection(monkeypatch) -> DatabaseConnection:
    # Each test counts into its own Counter, so a deliberate mismatch here never shows in the
    # suite's real count (the terminal summary line Arch's plan reads).
    monkeypatch.setattr(connection, "LOOP_MISMATCHES", Counter())
    monkeypatch.setattr(connection, "SESSION_CALLS", Counter())
    monkeypatch.setattr(connection, "create_async_engine", lambda *a, **k: object())
    monkeypatch.setattr(connection, "async_sessionmaker", lambda *a, **k: lambda: "a-session")
    return DatabaseConnection()


def _run(loop, coro):
    return loop.run_until_complete(coro)


def test_the_same_loop_counts_nothing(monkeypatch):
    db = _connection(monkeypatch)
    loop = asyncio.new_event_loop()
    try:
        assert _run(loop, db.get_session()) == "a-session"
        assert _run(loop, db.get_session()) == "a-session"
    finally:
        loop.close()
    assert sum(connection.LOOP_MISMATCHES.values()) == 0
    assert connection.SESSION_CALLS == {"get_session": 2}  # the denominator counts every ask


def test_another_loop_is_counted_by_entry_point_and_the_session_still_comes_back(monkeypatch):
    db = _connection(monkeypatch)
    events = []
    monkeypatch.setattr(
        connection.logger, "warning", lambda event, **kw: events.append((event, kw))
    )
    first, second = asyncio.new_event_loop(), asyncio.new_event_loop()
    try:
        _run(first, db.initialize())
        made_on = db._engine_loop_id
        assert _run(second, db.get_session()) == "a-session"  # behaviour unchanged
    finally:
        first.close()
        second.close()

    assert connection.LOOP_MISMATCHES == {__name__: 1}  # this test module is the entry point
    assert connection.SESSION_CALLS == {"get_session": 1}
    (event, fields) = events[0]
    assert event == "db_engine_loop_mismatch"
    assert fields["engine_loop_id"] == made_on and fields["current_loop_id"] != made_on
    assert fields["caller"] == __name__


def test_close_forgets_the_loop_so_a_fresh_engine_is_not_a_mismatch(monkeypatch):
    db = _connection(monkeypatch)

    class _Engine:
        async def dispose(self):
            return None

    monkeypatch.setattr(connection, "create_async_engine", lambda *a, **k: _Engine())
    first, second = asyncio.new_event_loop(), asyncio.new_event_loop()
    try:
        _run(first, db.initialize())
        _run(first, db.close())
        assert db._engine_loop_id is None
        assert _run(second, db.get_session()) == "a-session"  # re-initialised on the new loop
    finally:
        first.close()
        second.close()
    assert sum(connection.LOOP_MISMATCHES.values()) == 0


def test_a_dead_engine_loop_is_a_mismatch_even_when_the_new_loop_reuses_its_address(monkeypatch):
    """Arch's read (01M9KNPGH5): comparing ``id(loop)`` undercounts. CPython reuses a freed
    object's address and pytest-asyncio makes and closes a loop per test, so a new loop often
    sits where the dead engine loop sat and an id comparison reads "same loop". The engine's loop
    is held by weak reference instead: a dead reference is a mismatch.

    The engine is made on loop A; A is closed, dropped and collected; a session is asked for on
    loop B. That is one mismatch whatever B's address is. The test also looks for a B that does
    reuse A's address (other loops made on the way are kept alive so they can't take it), which
    is the case the id comparison read as "same loop"."""
    import gc

    db = _connection(monkeypatch)
    events = []
    monkeypatch.setattr(
        connection.logger, "warning", lambda event, **kw: events.append((event, kw))
    )
    loop_a = asyncio.new_event_loop()
    _run(loop_a, db.initialize())
    address_of_a = id(loop_a)
    loop_a.close()
    del loop_a
    gc.collect()
    assert db._engine_loop_ref is not None and db._engine_loop_ref() is None  # A is gone

    held = []
    loop_b = asyncio.new_event_loop()
    while id(loop_b) != address_of_a and len(held) < 50:
        held.append(loop_b)
        loop_b = asyncio.new_event_loop()
    try:
        assert _run(loop_b, db.get_session()) == "a-session"  # behaviour unchanged
    finally:
        loop_b.close()
        for other in held:
            other.close()

    assert connection.LOOP_MISMATCHES == {__name__: 1}
    (event, fields) = events[0]
    assert event == "db_engine_loop_mismatch"
    assert fields["engine_loop_alive"] is False
    assert fields["engine_loop_id"] == address_of_a
    if not held:  # B took A's address at once: the ids are equal and it is still a mismatch
        assert fields["current_loop_id"] == address_of_a


def test_session_counts_reports_both_numbers(monkeypatch):
    """What ``/health`` prints: the denominator and the mismatches, since process start."""
    db = _connection(monkeypatch)
    made_on, other = asyncio.new_event_loop(), asyncio.new_event_loop()
    try:
        assert connection.session_counts() == {
            "db_sessions_since_start": 0,
            "loop_mismatches_since_start": 0,
        }
        _run(made_on, db.get_session())
        _run(made_on, db.get_session())
        _run(other, db.get_session())
    finally:
        made_on.close()
        other.close()
    assert connection.session_counts() == {
        "db_sessions_since_start": 3,
        "loop_mismatches_since_start": 1,
    }


def test_health_carries_the_two_counts():
    """The health route spreads ``session_counts()`` into its services map (source pin: the
    route needs a live app and a database probe to call)."""
    import ast
    from pathlib import Path

    tree = ast.parse(Path("web/api/routes/admin.py").read_text())
    spreads = [
        ast.unparse(value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "services_status" for t in node.targets)
        and isinstance(node.value, ast.Dict)
        for key, value in zip(node.value.keys, node.value.values)
        if key is None
    ]
    assert spreads == ["session_counts()"]
