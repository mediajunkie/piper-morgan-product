"""Issue 2891: the migration drops ``personality_profiles`` only when it is empty.

LAYER: the migration's own ``upgrade()`` and ``downgrade()`` run through a real
alembic ``Operations`` context against the dev Postgres. ``upgrade`` runs against a
TEMP table of the same name, which shadows the real one on the session's search path;
``downgrade`` runs with a scratch schema first on the search path, so the table it
creates lands there. Every case is rolled back: the real table and schema are not
touched. DENOMINATOR: the two states the upgrade tells apart (rows, no rows) and the
shape the downgrade restores (columns, both foreign keys, seven indexes).
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest
import sqlalchemy as sa

from alembic.migration import MigrationContext
from alembic.operations import Operations

pytestmark = pytest.mark.integration

_MIGRATION = (
    Path(__file__).resolve().parents[2]
    / "alembic"
    / "versions"
    / "d2891dropprofiles_drop_personality_profiles.py"
)


def _sync_db_url() -> str:
    user = os.getenv("POSTGRES_USER", "piper")
    pw = os.getenv("POSTGRES_PASSWORD", "dev_changeme_in_production")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5433")
    db = os.getenv("POSTGRES_DB", "piper_morgan")
    return f"postgresql://{user}:{pw}@{host}:{port}/{db}"


@pytest.fixture(scope="module")
def migration():
    spec = importlib.util.spec_from_file_location("d2891dropprofiles", _MIGRATION)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def engine():
    eng = sa.create_engine(_sync_db_url())
    try:
        with eng.connect():
            pass
    except Exception as e:  # silent-ok: infra absence is a skip, not a verdict
        pytest.skip(f"dev Postgres not reachable: {e}")
    return eng


def _temp_table_exists(conn) -> bool:
    return (
        conn.execute(sa.text("SELECT to_regclass('pg_temp.personality_profiles')")).scalar()
        is not None
    )


def _upgrade_against_temp_table(engine, migration, rows: int) -> bool:
    """Run upgrade() against a shadowing TEMP table holding ``rows`` rows; say whether
    the TEMP table is still there afterwards. Rolled back either way."""
    with engine.connect() as conn:
        conn.execute(sa.text("CREATE TEMP TABLE personality_profiles (n integer)"))
        for n in range(rows):
            conn.execute(sa.text("INSERT INTO personality_profiles VALUES (:n)"), {"n": n})
        try:
            with Operations.context(MigrationContext.configure(conn)):
                migration.upgrade()
            return _temp_table_exists(conn)
        finally:
            conn.rollback()


def test_an_empty_table_is_dropped(engine, migration):
    assert _upgrade_against_temp_table(engine, migration, rows=0) is False


def test_a_table_with_rows_stops_the_migration_and_keeps_the_table(engine, migration):
    with engine.connect() as conn:
        conn.execute(sa.text("CREATE TEMP TABLE personality_profiles (n integer)"))
        conn.execute(sa.text("INSERT INTO personality_profiles VALUES (1), (2), (3)"))
        try:
            with pytest.raises(RuntimeError) as raised:
                with Operations.context(MigrationContext.configure(conn)):
                    migration.upgrade()
            assert _temp_table_exists(conn)
            kept = conn.execute(sa.text("SELECT count(*) FROM personality_profiles")).scalar()
            assert kept == 3
        finally:
            conn.rollback()
    message = str(raised.value)
    assert "holds 3 row(s)" in message
    assert "Nothing was changed" in message


def test_the_downgrade_restores_the_table_with_its_keys_and_indexes(engine, migration):
    with engine.connect() as conn:
        try:
            conn.execute(sa.text("CREATE SCHEMA scratch_2891"))
            conn.execute(sa.text("SET LOCAL search_path TO scratch_2891, public"))
            with Operations.context(MigrationContext.configure(conn)):
                migration.downgrade()
            columns = conn.execute(
                sa.text(
                    "SELECT column_name, is_nullable FROM information_schema.columns "
                    "WHERE table_schema = 'scratch_2891' AND table_name = 'personality_profiles'"
                )
            ).fetchall()
            indexes = conn.execute(
                sa.text(
                    "SELECT indexname FROM pg_indexes WHERE schemaname = 'scratch_2891' "
                    "AND tablename = 'personality_profiles'"
                )
            ).fetchall()
            foreign_keys = conn.execute(
                sa.text(
                    "SELECT count(*) FROM information_schema.table_constraints "
                    "WHERE table_schema = 'scratch_2891' AND table_name = 'personality_profiles' "
                    "AND constraint_type = 'FOREIGN KEY'"
                )
            ).scalar()
        finally:
            conn.rollback()
    assert dict(columns) == {
        "id": "NO",
        "user_id": "NO",
        "warmth_level": "NO",
        "confidence_style": "NO",
        "action_orientation": "NO",
        "technical_depth": "NO",
        "is_active": "NO",
        "created_at": "NO",
        "owner_id": "YES",
        "updated_at": "NO",
    }
    names = {row[0] for row in indexes}
    assert {
        "idx_personality_profiles_user_id",
        "idx_personality_profiles_active",
        "idx_personality_profiles_user_active",
        "idx_personality_profiles_warmth",
        "idx_personality_profiles_confidence",
        "idx_personality_profiles_action",
        "idx_personality_profiles_technical",
    } <= names
    assert foreign_keys == 2


def test_the_revision_follows_the_documents_migration(migration):
    assert migration.revision == "d2891dropprofiles"
    assert migration.down_revision == "c2813docrec"
