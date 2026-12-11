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
