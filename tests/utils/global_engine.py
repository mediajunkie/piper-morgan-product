"""Issue 2582 step 1: no test leaves the global database engine behind for the next one.

``services.database.connection.db`` is one engine for the process, and its pool belongs to
the event loop that built it. Tests run on many loops. An engine built in one test and still
there in the next is used from a loop it does not belong to, which is what step 0's
``db_engine_loop_mismatch`` counts. The suite read 2: one file's module-scoped
``TestClient(app)`` ran the app's real startup against an engine an earlier test had built.

The rule, written once here (Arch, mail 01M9KXAE6R):

- Nothing built: do nothing. A test that never touched ``db`` pays one attribute read.
- Built on the loop that is running now: ``await db.close()``. Disposing a pool is only safe
  from its own loop.
- Built on a loop that is gone (collected, or closed): forget it. Clear the state and let the
  connections go with the loop. Never await a dispose from another loop.
- Built on another loop that is still open: leave it. Something alive owns it, such as a
  module-scoped ``TestClient(app)`` whose requests all run on its own loop. Forgetting it
  after every test would make the app build a new pool per test and never dispose the old.

A fixture wider than one test that starts the app (``with TestClient(app)``) calls
``forget_global_engine()`` first, because it sets up before any function-scoped teardown has
run for it, and again after, because the client's loop closes with it.
``tests/unit/test_global_engine_2582.py`` pins that for every such fixture.
"""

from __future__ import annotations

import asyncio
import sys
from typing import Optional


def _db():
    """The global connection, or None when its module was never imported.

    Read from ``sys.modules``, not imported: this runs around every test, and a test may have
    made imports fail on purpose (``test_backfill_database_url_1306`` does). A module nobody
    imported has built no engine.
    """
    module = sys.modules.get("services.database.connection")
    return getattr(module, "db", None)


def _engine_loop(db) -> Optional[asyncio.AbstractEventLoop]:
    ref = db._engine_loop_ref
    return ref() if ref is not None else None


def forget_global_engine() -> bool:
    """Drop the global engine without disposing it. True when there was one."""
    db = _db()
    if db is None or not db._initialized:
        return False
    db.engine = None
    db.async_session = None
    db._initialized = False
    db._engine_loop_ref = None
    db._engine_loop_id = None
    return True


async def close_or_forget_global_engine() -> str:
    """Apply the rule above from inside a running loop.

    Returns what it did: ``"none"``, ``"closed"``, ``"forgotten"`` or ``"left"``.
    """
    db = _db()
    if db is None or not db._initialized:
        return "none"
    loop = _engine_loop(db)
    if loop is asyncio.get_running_loop():
        await db.close()
        return "closed"
    if loop is None or loop.is_closed():
        forget_global_engine()
        return "forgotten"
    return "left"
