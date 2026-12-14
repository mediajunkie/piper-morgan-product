"""Issue 2658: /health carries the database's alembic revision id, and nothing else
about the schema (HOST's bound). A failed read never changes the status."""

import asyncio
from contextlib import asynccontextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import web.api.routes.admin as admin_module
from web.api.routes.admin import router as admin_router


class _Result:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return self._rows


class _Connection:
    def __init__(self, revision):
        self._revision = revision
        self.statements = []

    async def execute(self, statement):
        self.statements.append(str(statement))
        if "alembic_version" not in str(statement):
            return _Result([(1,)])
        if isinstance(self._revision, Exception):
            raise self._revision
        if self._revision == "slow":
            await asyncio.sleep(5)
        return _Result(self._revision)


class _Engine:
    def __init__(self, revision, close_raises=False):
        self.connection = _Connection(revision)
        self._close_raises = close_raises

    @asynccontextmanager
    async def connect(self):
        yield self.connection
        if self._close_raises:
            raise RuntimeError("close failed: secret-table-name")

    async def dispose(self):
        return None


def _install(monkeypatch, revision, **kwargs):
    engine = _Engine(revision, **kwargs)
    monkeypatch.setattr(admin_module, "create_async_engine", lambda *a, **k: engine)
    monkeypatch.setenv("DATABASE_URL", "postgresql://piper:x@db.invalid:5432/piper")
    return engine


def _probe():
    return asyncio.run(admin_module._database_probe_and_revision())


def test_the_revision_is_the_one_row(monkeypatch):
    _install(monkeypatch, [("b2651split",)])
    assert _probe() == ("healthy", "b2651split")


def test_two_heads_are_both_given_in_order(monkeypatch):
    _install(monkeypatch, [("zz9",), ("aa1",)])
    assert _probe() == ("healthy", "aa1,zz9")


def test_an_empty_table_says_none(monkeypatch):
    _install(monkeypatch, [])
    assert _probe() == ("healthy", "none")


@pytest.mark.parametrize(
    "value",
    ["users; DROP", "a b", "x" * 33, "", "näme", "<script>", 'relation "users" does not exist'],
)
def test_a_value_not_shaped_like_an_id_is_never_printed(monkeypatch, value):
    _install(monkeypatch, [(value,)])
    assert _probe() == ("healthy", "unknown")


def test_a_failed_read_stays_healthy_and_prints_the_fixed_word(monkeypatch):
    _install(monkeypatch, RuntimeError('relation "alembic_version" does not exist'))
    assert _probe() == ("healthy", "unknown")


def test_a_slow_read_stays_healthy(monkeypatch):
    _install(monkeypatch, "slow")
    monkeypatch.setattr(admin_module, "DATABASE_PROBE_SECONDS", 0.05)
    assert _probe() == ("healthy", "unknown")


def test_a_failure_while_closing_after_the_read_stays_healthy(monkeypatch):
    _install(monkeypatch, [("b2651split",)], close_raises=True)
    assert _probe() == ("healthy", "b2651split")


def test_the_probe_asks_two_statements_and_no_more(monkeypatch):
    engine = _install(monkeypatch, [("b2651split",)])
    _probe()
    assert engine.connection.statements == [
        "SELECT 1",
        "SELECT version_num FROM alembic_version",
    ]


def test_the_old_probe_still_returns_the_status_word(monkeypatch):
    _install(monkeypatch, [("b2651split",)])
    assert asyncio.run(admin_module._database_probe()) == "healthy"


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(admin_router)
    return TestClient(app)


def test_health_carries_the_revision_at_the_top_level(monkeypatch):
    _install(monkeypatch, [("b2651split",)])
    body = _client().get("/health").json()
    assert body["alembic_revision"] == "b2651split"
    assert body["services"]["database"] == "healthy"


def test_health_prints_no_error_text_when_the_read_fails(monkeypatch):
    _install(monkeypatch, RuntimeError('relation "secret_table" does not exist'), close_raises=True)
    response = _client().get("/health")
    assert response.json()["alembic_revision"] == "unknown"
    assert response.json()["services"]["database"] == "healthy"
    assert "secret" not in response.text and "relation" not in response.text


def test_an_unreachable_database_gives_unknown(monkeypatch):
    class _Down:
        @asynccontextmanager
        async def connect(self):
            raise ConnectionError("no route to db.invalid")
            yield  # pragma: no cover

        async def dispose(self):
            return None

    monkeypatch.setattr(admin_module, "create_async_engine", lambda *a, **k: _Down())
    monkeypatch.setenv("DATABASE_URL", "postgresql://piper:x@db.invalid:5432/piper")
    body = _client().get("/health")
    assert body.json()["alembic_revision"] == "unknown"
    assert body.json()["services"]["database"] == "unreachable"
    assert "db.invalid" not in body.text


@pytest.mark.integration
def test_on_the_local_database_the_revision_equals_alembic_heads():
    """The real probe against the local Postgres: what /health prints is what
    ``alembic heads`` says the code expects."""
    from pathlib import Path

    from alembic.config import Config
    from alembic.script import ScriptDirectory

    root = Path(__file__).resolve().parents[5]
    config = Config(str(root / "alembic.ini"))
    config.set_main_option("script_location", str(root / "alembic"))
    heads = ",".join(sorted(ScriptDirectory.from_config(config).get_heads()))
    status, revision = _probe()
    assert status == "healthy"
    assert revision == heads
