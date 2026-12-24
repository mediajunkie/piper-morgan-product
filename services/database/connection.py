"""
Database Connection Management
Handles PostgreSQL connections using asyncpg and SQLAlchemy
"""

import asyncio
import os
import sys
import weakref
from collections import Counter
from types import FrameType
from typing import Dict, Optional

import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base


def _engine_echo() -> bool:
    """Whether the engine echoes its SQL: ``APP_DEBUG=true``, and never on the hosted app.

    2801: echoed statements print the row's values (a to-do title, a message),
    so the hosted app does not echo whatever ``APP_DEBUG`` says.
    """
    # Imported here: the encrypted column types sit above this module.
    from services.security.encrypted_types import is_production_env

    if is_production_env():
        return False
    return os.getenv("APP_DEBUG", "false").lower() == "true"


# #2403: no .env load here. Entry points load it (main.py, alembic/env.py, the guide's
# scripts); a library module that changes the process environment on import made every
# test run depend on a git-ignored file.

logger = structlog.get_logger()

# Base class for all models
Base = declarative_base()

# Issue 2582 step 0 (Arch's plan, plan-2582-one-event-loop-2026-12-09.md): MEASURE ONLY.
# The global engine's pool belongs to the event loop that created it. A session asked for on
# another loop is the fault the plan removes; this counts it, by the caller's module, and
# changes nothing. Expected: mismatches in tests, zero on a hosted server. The count is read
# by tests/conftest.py's terminal summary and by tests; on a server the event is in the log.
LOOP_MISMATCHES: Counter = Counter()
# The denominator (Arch, 01M9KQWEAA): how many sessions were asked of the global engine at all.
# Without it a small mismatch count can't be read: the suite's 1452 fixture sends every
# ``session_scope`` to a NullPool engine, so most tests never reach ``get_session``.
SESSION_CALLS: Counter = Counter()


def session_counts() -> Dict[str, int]:
    """The two numbers, since this process started, as ``/health`` reports them (2582).

    Arch and HOST, 2026-12-12: the gate for step 2 is read from these with a plain curl,
    not from a log window. ``db_sessions_since_start`` is the denominator: a zero in
    ``loop_mismatches_since_start`` means something only beside sessions that could have
    mismatched. Counts only; a restart sets both to zero.
    """
    return {
        "db_sessions_since_start": SESSION_CALLS["get_session"],
        "loop_mismatches_since_start": sum(LOOP_MISMATCHES.values()),
    }


_NOT_A_CALLER = ("services.database.", "contextlib", "asyncio.", "sqlalchemy.")


def _caller_outside_database() -> str:
    """The module of the first frame above this package: the entry point that asked for a
    session. ``db.get_session()`` itself is called only by ``session_factory``, so the direct
    caller would read the same on every event. Awaiting frames are on the stack while a
    coroutine runs, so walking ``f_back`` reaches them."""
    frame: Optional[FrameType] = sys._getframe(2)
    while frame is not None:
        name = frame.f_globals.get("__name__", "")
        if name and name != "contextlib" and not name.startswith(_NOT_A_CALLER):
            return name
        frame = frame.f_back
    return "unknown"


class DatabaseConnection:
    """Manages database connections and sessions"""

    def __init__(self):
        self.engine = None
        self.async_session = None
        self._initialized = False
        # 2582 step 0: the loop the engine was made on. A WEAK REFERENCE, not ``id(loop)``:
        # CPython reuses a freed object's address, and pytest-asyncio makes and closes a loop per
        # test, so a new loop often lands at the dead engine loop's address and an id comparison
        # reads "same loop" on exactly the fault being counted (Arch measured 20 loops made and
        # closed in a row: 2 distinct ids). The id is kept for the log event only.
        self._engine_loop_ref: Optional["weakref.ReferenceType[asyncio.AbstractEventLoop]"] = None
        self._engine_loop_id: Optional[int] = None

    async def initialize(self):
        """Initialize database connection"""
        if self._initialized:
            return

        # Build connection URL from environment
        db_url = self._build_database_url()

        # Create async engine with test-friendly settings (PM-058 optimized)
        self.engine = create_async_engine(
            db_url,
            echo=_engine_echo(),
            # 2801: a statement error never carries the row's values.
            hide_parameters=True,
            pool_size=10,  # PM-058: Increased for better concurrent test handling
            max_overflow=20,  # PM-058: Increased buffer for batch test execution
            # #2085 / #2101 (2026-10-19): Fly's proxy closes idle DB connections
            # without the pool knowing (client->server EOFs in the 14:53 flap);
            # a checkout then hands a request a dead socket. Pre-ping tests the
            # connection on checkout (SQLAlchemy 2.x runs it through the async
            # adapter; the old "event loop conflicts" note predates that) and a
            # shorter recycle keeps pooled connections younger than the proxy's
            # idle window.
            pool_pre_ping=True,
            pool_recycle=600,
            pool_timeout=30,  # PM-058: Add timeout to prevent hanging on pool exhaustion
        )

        # Create session factory
        self.async_session = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

        self._initialized = True
        engine_loop = asyncio.get_running_loop()
        self._engine_loop_ref = weakref.ref(engine_loop)
        self._engine_loop_id = id(engine_loop)
        logger.info("Database connection initialized")

    def _build_database_url(self) -> str:
        """Build PostgreSQL URL from environment variables with SSL support

        SSL Configuration (Issue #229 CORE-USERS-PROD):
        - POSTGRES_SSL_MODE: disable (dev), prefer (staging), require/verify-full (production)
        - POSTGRES_SSL_ROOT_CERT: Path to CA certificate (for verify-ca, verify-full)
        - POSTGRES_SSL_CERT: Path to client certificate (optional)
        - POSTGRES_SSL_KEY: Path to client key (optional)
        """
        # #1278: honor an explicit DATABASE_URL first (Fly-attach/12-factor),
        # normalized for asyncpg — the global engine served localhost defaults
        # on Fly while session_factory (fixed first) worked, splitting the app
        # into half-connected. ONE convention, both engines.
        explicit = os.getenv("DATABASE_URL")
        if explicit:
            from services.database.session_factory import _normalize_pg_url

            return _normalize_pg_url(explicit, driver="async")

        user = os.getenv("POSTGRES_USER", "piper")
        password = os.getenv("POSTGRES_PASSWORD", "dev_changeme_in_production")
        host = os.getenv("POSTGRES_HOST", "localhost")
        port = os.getenv("POSTGRES_PORT", "5433")
        database = os.getenv("POSTGRES_DB", "piper_morgan")

        # Build base URL
        base_url = f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{database}"

        # Add SSL parameters if configured (Issue #229)
        ssl_params = []
        ssl_mode = os.getenv("POSTGRES_SSL_MODE", "prefer")  # Default: prefer SSL if available

        # Add SSL mode
        ssl_params.append(f"ssl={ssl_mode}")

        # Add SSL certificate paths if provided
        ssl_root_cert = os.getenv("POSTGRES_SSL_ROOT_CERT")
        if ssl_root_cert:
            ssl_params.append(f"sslrootcert={ssl_root_cert}")

        ssl_cert = os.getenv("POSTGRES_SSL_CERT")
        if ssl_cert:
            ssl_params.append(f"sslcert={ssl_cert}")

        ssl_key = os.getenv("POSTGRES_SSL_KEY")
        if ssl_key:
            ssl_params.append(f"sslkey={ssl_key}")

        # Combine URL with SSL parameters
        if ssl_params:
            url = f"{base_url}?{'&'.join(ssl_params)}"
            logger.debug("Database URL built with SSL configuration", ssl_mode=ssl_mode)
            return url

        return base_url

    async def create_tables(self):
        """Create all tables in the database"""
        if not self._initialized:
            await self.initialize()

        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        logger.info("Database tables created")

    async def get_session(self) -> AsyncSession:
        """Get a new database session"""
        if not self._initialized:
            await self.initialize()

        # 2582 step 0: one structured event on a loop mismatch, then carry on as before.
        SESSION_CALLS["get_session"] += 1
        # The comparison is by identity through the weak reference. A dead reference (None) is a
        # mismatch too: the engine has outlived the loop its pool belongs to.
        current_loop = asyncio.get_running_loop()
        if self._engine_loop_ref is not None and self._engine_loop_ref() is not current_loop:
            caller = _caller_outside_database()
            LOOP_MISMATCHES[caller] += 1
            logger.warning(
                "db_engine_loop_mismatch",
                engine_loop_id=self._engine_loop_id,
                current_loop_id=id(current_loop),
                engine_loop_alive=self._engine_loop_ref() is not None,
                caller=caller,
            )

        return self.async_session()

    async def close(self):
        """Close database connection"""
        if self.engine:
            try:
                # Close all connections in the pool gracefully
                await self.engine.dispose()
                self._initialized = False
                self._engine_loop_ref = None
                self._engine_loop_id = None
                logger.info("Database connection closed")
            except Exception as e:
                # Log but don't raise errors during cleanup
                logger.warning(f"Error during database cleanup: {e}")
                self._initialized = False
                self._engine_loop_ref = None
                self._engine_loop_id = None


# Global database connection
db = DatabaseConnection()
