"""Issue 2643: the bounds on registered applications (HOST's numbers, Arch's shape).

In-memory SQLite for the rule, the cap, the prune and the job; one test at the end runs
the prune's statements on the real local Postgres inside a transaction that is rolled
back.
"""

import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from services.database.models import (
    MCPAccessToken,
    MCPOAuthClient,
    MCPOAuthCode,
    MCPOAuthRefreshToken,
    User,
)
from services.mcp.server import client_bounds
from services.scheduler import mcp_client_prune_job
from services.scheduler.mcp_client_prune_job import McpClientPruneJob

NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
OLD = NOW - timedelta(days=3)
YOUNG = NOW - timedelta(hours=47)


def _client(name: str, created_at: datetime) -> MCPOAuthClient:
    return MCPOAuthClient(
        client_id=f"{name}-{uuid.uuid4().hex[:8]}",
        client_secret=None,
        redirect_uris=["https://app.example/callback"],
        client_name=name,
        token_endpoint_auth_method="none",
        grant_types=["authorization_code"],
        response_types=["code"],
        scope=None,
        created_at=created_at,
    )


def _code(client_id: str) -> MCPOAuthCode:
    return MCPOAuthCode(
        code_hash=uuid.uuid4().hex,
        client_id=client_id,
        user_id=uuid.uuid4(),
        redirect_uri="https://app.example/callback",
        code_challenge="x" * 43,
        scopes=["read"],
        expires_at=NOW,
    )


def _refresh(client_id: str, revoked: bool = False) -> MCPOAuthRefreshToken:
    return MCPOAuthRefreshToken(
        token_hash=uuid.uuid4().hex,
        client_id=client_id,
        user_id=uuid.uuid4(),
        scopes=["read"],
        revoked_at=NOW if revoked else None,
    )


@pytest_asyncio.fixture
async def factory():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        for model in (MCPAccessToken, MCPOAuthClient, MCPOAuthCode, MCPOAuthRefreshToken):
            await conn.run_sync(lambda c, m=model: m.__table__.create(c, checkfirst=True))
    yield async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    await engine.dispose()


async def _names(session) -> set:
    rows = await session.execute(select(MCPOAuthClient.client_name))
    return {r[0] for r in rows}


def test_the_numbers_are_hosts():
    assert client_bounds.NEVER_CONNECTED_CAP == 200
    assert client_bounds.MAX_AGE == timedelta(days=2)
    # HOST, 2026-12-24: 20 for the first real runs, so the ceiling binds on a small table.
    assert client_bounds.PRUNE_CEILING == 20
    assert client_bounds.REGISTRATION_RETRY_AFTER_SECONDS == 86400


def test_the_job_ships_with_the_dry_run_off():
    """HOST (2026-12-24): the count was read and the dry run is off. Until then this
    pinned ``DRY_RUN is True``; a caller can still ask for a dry run."""
    assert mcp_client_prune_job.DRY_RUN is False
    assert McpClientPruneJob().dry_run is False
    assert McpClientPruneJob(dry_run=True).dry_run is True


@pytest.mark.asyncio
async def test_only_the_old_never_connected_application_goes(factory):
    """HOST's test, with Arch's fourth application."""
    async with factory() as session:
        connected = _client("connected", OLD)
        revoked = _client("revoked", OLD)
        token_only = _client("refresh-token-and-no-code", OLD)
        never = _client("never-connected-old", OLD)
        young = _client("never-connected-young", YOUNG)
        session.add_all([connected, revoked, token_only, never, young])
        session.add_all(
            [
                _code(connected.client_id),
                _refresh(connected.client_id),
                _code(revoked.client_id),
                _refresh(revoked.client_id, revoked=True),
                _refresh(token_only.client_id),
            ]
        )
        await session.commit()

        assert await client_bounds.count_never_connected(session) == 2
        assert await client_bounds.count_prunable(session, NOW) == 1
        eligible, deleted = await client_bounds.prune(session, NOW, dry_run=False)
        await session.commit()

        assert (eligible, deleted) == (1, 1)
        assert await _names(session) == {
            "connected",
            "revoked",
            "refresh-token-and-no-code",
            "never-connected-young",
        }


@pytest.mark.asyncio
async def test_a_dry_run_counts_and_deletes_nothing(factory):
    async with factory() as session:
        session.add_all([_client("a", OLD), _client("b", OLD)])
        await session.commit()
        assert await client_bounds.prune(session, NOW, dry_run=True) == (2, 0)
        assert await client_bounds.prune(session, NOW) == (2, 0)  # dry run is the default
        await session.commit()
        assert await _names(session) == {"a", "b"}


@pytest.mark.asyncio
async def test_exactly_two_days_old_stays_and_a_second_older_goes(factory):
    async with factory() as session:
        session.add_all(
            [
                _client("at-the-age", NOW - client_bounds.MAX_AGE),
                _client("past-the-age", NOW - client_bounds.MAX_AGE - timedelta(seconds=1)),
            ]
        )
        await session.commit()
        assert await client_bounds.prune(session, NOW, dry_run=False) == (1, 1)
        await session.commit()
        assert await _names(session) == {"at-the-age"}


@pytest.mark.asyncio
async def test_one_run_deletes_at_most_the_ceiling_oldest_first(factory, monkeypatch):
    monkeypatch.setattr(client_bounds, "PRUNE_CEILING", 3)
    async with factory() as session:
        session.add_all([_client(f"n{i}", OLD - timedelta(minutes=i)) for i in range(5)])
        await session.commit()
        assert await client_bounds.prune(session, NOW, dry_run=False) == (5, 3)
        await session.commit()
        assert await _names(session) == {"n0", "n1"}  # the two newest of the old ones
        assert await client_bounds.prune(session, NOW, dry_run=False) == (2, 2)


@pytest.mark.asyncio
async def test_nothing_to_prune_runs_no_delete(factory):
    async with factory() as session:
        session.add(_client("young", YOUNG))
        await session.commit()
        assert await client_bounds.prune(session, NOW, dry_run=False) == (0, 0)


@pytest.mark.asyncio
async def test_the_cap_counts_never_connected_applications_only(factory, monkeypatch):
    monkeypatch.setattr(client_bounds, "NEVER_CONNECTED_CAP", 2)
    async with factory() as session:
        connected = [_client(f"c{i}", OLD) for i in range(5)]
        session.add_all(connected)
        session.add_all([_code(c.client_id) for c in connected])
        session.add(_client("n1", YOUNG))
        await session.commit()
        assert await client_bounds.registration_is_full(session) is False
        session.add(_client("n2", YOUNG))
        await session.commit()
        assert await client_bounds.registration_is_full(session) is True


# --- the job ----------------------------------------------------------------------


@pytest.fixture
def job_scope(factory, monkeypatch):
    from services.database.session_factory import AsyncSessionFactory

    @asynccontextmanager
    async def _scope():
        async with factory() as session:
            yield session

    monkeypatch.setattr(AsyncSessionFactory, "session_scope", _scope)
    return factory


@pytest.mark.asyncio
async def test_the_job_in_dry_run_logs_the_count_and_deletes_nothing(job_scope):
    async with job_scope() as session:
        session.add_all(
            [_client("secret-app-name", datetime.now(timezone.utc) - timedelta(days=5))]
        )
        await session.commit()
    with structlog.testing.capture_logs() as logs:
        result = await McpClientPruneJob(dry_run=True).execute_prune()
    assert result == {"success": True, "eligible": 1, "deleted": 0}
    async with job_scope() as session:
        assert await _names(session) == {"secret-app-name"}
    events = [entry["event"] for entry in logs]
    assert events == ["mcp_client_prune_counted", "mcp_client_prune_done"]
    for entry in logs:
        assert "secret-app-name" not in repr(entry) and "app.example" not in repr(entry)
        assert set(entry) <= {
            "event",
            "log_level",
            "eligible",
            "ceiling",
            "deleted",
            "left_for_next_run",
            "dry_run",
        }


@pytest.mark.asyncio
async def test_the_job_with_dry_run_off_deletes_and_logs_what_is_left(job_scope, monkeypatch):
    monkeypatch.setattr(client_bounds, "PRUNE_CEILING", 1)
    old = datetime.now(timezone.utc) - timedelta(days=5)
    async with job_scope() as session:
        session.add_all([_client("a", old), _client("b", old - timedelta(hours=1))])
        await session.commit()
    with structlog.testing.capture_logs() as logs:
        result = await McpClientPruneJob(dry_run=False).execute_prune()
    assert result == {"success": True, "eligible": 2, "deleted": 1}
    assert logs[-1]["left_for_next_run"] == 1
    async with job_scope() as session:
        assert await _names(session) == {"a"}


@pytest.mark.asyncio
async def test_the_job_never_raises(monkeypatch):
    from services.database.session_factory import AsyncSessionFactory

    def _boom():
        raise RuntimeError("no database")

    monkeypatch.setattr(AsyncSessionFactory, "session_scope", _boom)
    assert (await McpClientPruneJob().execute_prune())["success"] is False


# --- the registration route -------------------------------------------------------


class _Provider:
    def __init__(self, full):
        self.full = full

    async def registration_is_full(self):
        return self.full


async def _call(wrapper, method="POST"):
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    await wrapper({"type": "http", "method": method, "headers": [], "path": "/x"}, receive, send)
    return sent


@pytest.mark.asyncio
async def test_a_registration_at_the_cap_is_refused_with_429_and_a_day(monkeypatch):
    from web.routers.mcp_oauth import RegistrationCap

    reached = []

    async def endpoint(scope, receive, send):
        reached.append(scope["method"])

    sent = await _call(RegistrationCap(endpoint, _Provider(full=True)))
    assert reached == []
    assert sent[0]["status"] == 429
    headers = {k.decode().lower(): v.decode() for k, v in sent[0]["headers"]}
    assert headers["retry-after"] == "86400"
    assert headers["access-control-allow-origin"] == "*"
    assert b"Try again in a day." in sent[1]["body"]
    assert b"too_many_registrations" in sent[1]["body"]


@pytest.mark.asyncio
async def test_under_the_cap_the_sdk_endpoint_runs_untouched():
    from web.routers.mcp_oauth import RegistrationCap

    reached = []

    async def endpoint(scope, receive, send):
        reached.append(scope["method"])

    assert await _call(RegistrationCap(endpoint, _Provider(full=False))) == []
    assert await _call(RegistrationCap(endpoint, _Provider(full=True)), method="OPTIONS") == []
    assert reached == ["POST", "OPTIONS"]


def test_the_mounted_register_route_is_the_capped_one():
    from web.routers.mcp_oauth import REGISTER_PATH, RegistrationCap, build_mcp_oauth_routes

    (route,) = [r for r in build_mcp_oauth_routes() if r.path == REGISTER_PATH]
    assert isinstance(route.endpoint, RegistrationCap)


def test_the_cap_and_the_prune_share_the_one_rule():
    import inspect

    source = inspect.getsource(client_bounds)
    assert source.count("MCPOAuthCode.client_id ==") == 1
    assert source.count("MCPOAuthRefreshToken.client_id ==") == 1
    assert "never_connected()" in inspect.getsource(client_bounds.count_never_connected)
    assert "never_connected()" in inspect.getsource(client_bounds._prunable)


# --- the same statements on Postgres ----------------------------------------------


@pytest.mark.integration
@pytest.mark.asyncio
async def test_the_prune_statements_run_on_postgres_and_spare_a_connected_application(db_session):
    """Rolled back at the end: nothing this test adds or deletes is kept."""
    never = _client("pg-never-2643", OLD)
    token_only = _client("pg-token-only-2643", OLD)
    # 2026-12-24: the token row was missing, so this test's "connected application" was a
    # second never-connected one and nothing here showed a connected one being spared.
    # The token table has a foreign key to users on Postgres, so the row needs a real user.
    tag = uuid.uuid4().hex[:8]
    owner = User(username=f"pg-2643-{tag}", email=f"pg-2643-{tag}@example.com", password_hash="x")
    db_session.add(owner)
    await db_session.flush()
    token = _refresh(token_only.client_id)
    token.user_id = owner.id
    db_session.add_all([never, token_only, token])
    await db_session.flush()
    try:
        before = await db_session.scalar(select(func.count()).select_from(MCPOAuthClient))
        eligible, deleted = await client_bounds.prune(db_session, NOW, dry_run=False)
        assert eligible >= 1 and deleted == min(eligible, client_bounds.PRUNE_CEILING)
        names = await _names(db_session)
        assert "pg-never-2643" not in names
        # The application with a refresh-token row is never removed, whatever else is.
        assert "pg-token-only-2643" in names
        after = await db_session.scalar(select(func.count()).select_from(MCPOAuthClient))
        assert after == before - deleted
    finally:
        await db_session.rollback()
