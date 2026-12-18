"""Issue 2703: the data migration that brings stored project integration settings to the list.

Run here against an in-memory database: rows holding another key lose it, rows already in
shape are not written, no row is deleted, no other column changes, a row whose settings are not an object is left
alone and counted, and a second run writes 0.
"""

import importlib.util
import json
from pathlib import Path

import sqlalchemy as sa

from services.domain import models as domain

ROOT = Path(__file__).resolve().parents[5]
PATH = ROOT / "alembic/versions/c2703keys_project_integration_config_keys.py"
spec = importlib.util.spec_from_file_location("c2703keys", PATH)
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)

OTHER = "value-that-must-not-remain"
ROWS = [
    # id, type as stored, name, config
    ("a", "GITHUB", "kept as is", {"repository": "o/r"}),
    ("b", "LINEAR", "loses one", {"team_id": "t", "api_key": OTHER}),
    ("c", "SLACK", "loses one", {"channel": "#c", "webhook_url": OTHER}),
    ("d", "JIRA", "loses one", {"url": "https://x.invalid", "project_key": "P", "token": OTHER}),
    ("e", "slack", "value form of the type", {"channel": "#c", "webhook_url": OTHER}),
    ("f", "GITHUB", "not an object", [OTHER]),
    ("g", "UNKNOWN", "a type with no list", {"anything": OTHER}),
]


def _database():
    engine = sa.create_engine("sqlite://")
    with engine.begin() as conn:
        conn.execute(
            sa.text(
                "CREATE TABLE project_integrations "
                "(id TEXT PRIMARY KEY, type TEXT, name TEXT, config TEXT)"
            )
        )
        for row_id, type_text, name, config in ROWS:
            conn.execute(
                sa.text("INSERT INTO project_integrations VALUES (:i, :t, :n, :c)"),
                {"i": row_id, "t": type_text, "n": name, "c": json.dumps(config)},
            )
    return engine


def _read(conn):
    rows = conn.execute(
        sa.text("SELECT id, type, name, config FROM project_integrations ORDER BY id")
    ).fetchall()
    return [(r[0], r[1], r[2], json.loads(r[3])) for r in rows]


def test_the_revision_follows_the_current_head_and_changes_no_schema():
    source = PATH.read_text()
    assert migration.revision == "c2703keys" and migration.down_revision == "b2651split"
    for word in ("op.create_", "op.drop_", "op.add_column", "op.alter_column", "DELETE"):
        assert word not in source, word


def test_the_migration_list_equals_the_applications_list():
    app = {t.value: keys for t, keys in domain.PROJECT_INTEGRATION_CONFIG_KEYS.items()}
    assert migration.KEPT_KEYS == app


def test_rows_lose_only_the_other_keys_and_a_second_run_writes_nothing():
    engine = _database()
    with engine.begin() as conn:
        assert migration.scrub_rows(conn) == (5, 1)
        after = _read(conn)
        assert migration.scrub_rows(conn) == (0, 1)
        assert _read(conn) == after
    assert OTHER not in json.dumps([r for r in after if r[0] != "f"])
    assert [(r[0], r[1], r[2]) for r in after] == [(r[0], r[1], r[2]) for r in ROWS]
    assert {r[0]: r[3] for r in after} == {
        "a": {"repository": "o/r"},
        "b": {"team_id": "t"},
        "c": {"channel": "#c"},
        "d": {"url": "https://x.invalid", "project_key": "P"},
        "e": {"channel": "#c"},
        "f": [OTHER],  # not an object: left alone and counted
        "g": {},
    }


def test_no_row_is_left_holding_a_key_outside_its_list():
    engine = _database()
    with engine.begin() as conn:
        migration.scrub_rows(conn)
        for _, type_text, _, config in _read(conn):
            if not isinstance(config, dict):
                continue
            allowed = migration.KEPT_KEYS.get(type_text.lower(), frozenset())
            assert set(config) <= allowed


def test_the_upgrade_prints_a_count_and_nothing_else(monkeypatch, capsys):
    engine = _database()
    with engine.begin() as conn:
        monkeypatch.setattr(migration.op, "get_bind", lambda: conn)
        migration.upgrade()
    out = capsys.readouterr().out
    assert out.strip() == (
        "c2703keys: project_integrations rows rewritten: 5; " "left alone, config not an object: 1"
    )
    assert OTHER not in out
