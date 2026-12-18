"""Issue 2159 step 2: the export disposition census.

Every table the erase plan purges has an export disposition: exported, or left out with a
reason. The census reads the models' real columns, so a new table or a new secret-shaped
column fails here until someone decides what export does with it.
"""

import pytest

import services.database.models  # noqa: F401  (registers every table on Base.metadata)
from services.account_data import owner_inventory as inv
from services.database.models import Base
from services.domain import models as domain

TABLES = Base.metadata.tables


def _columns(table):
    return {c.name: c for c in TABLES[table].columns}


def test_every_plan_table_has_a_disposition_and_nothing_else_does():
    assert inv.without_export_disposition() == []
    assert len(inv.EXPORT) == len(inv.plan_tables())


def test_every_owned_table_in_the_models_has_a_disposition():
    owned = set(inv.user_owned_tables(Base.metadata))
    assert owned - set(inv.EXPORT) == set()


@pytest.mark.parametrize("table", sorted(inv.EXPORT))
def test_a_left_out_table_says_why_and_an_exported_one_names_real_columns(table):
    d = inv.EXPORT[table]
    if not d.exported:
        assert d.reason in inv.REASON_KINDS
        assert len(d.why) >= 20
        assert not d.drop and not d.json_keys and not d.json_drop and not d.about_person
        return
    assert not d.reason and not d.why
    columns = _columns(table)
    for name, kind in d.drop:
        assert name in columns, f"{table}.{name} is not a column"
        assert kind in inv.REASON_KINDS
    for name, keys in d.json_keys:
        assert name in columns and name not in d.dropped_columns()
        assert keys == tuple(sorted(keys))
    for name, _key, kind in d.json_drop:
        assert name in columns and name not in d.dropped_columns()
        assert kind in inv.REASON_KINDS
    assert set(columns) - set(d.dropped_columns()), f"{table} would export no column"


def test_no_exported_table_exports_an_always_excluded_column():
    found = []
    for table in inv.export_tables():
        kept = set(_columns(table)) - set(inv.EXPORT[table].dropped_columns())
        found += [(table, c) for c in sorted(kept & inv.ALWAYS_EXCLUDED_COLUMNS)]
    assert found == []


def test_a_secret_shaped_column_name_is_dropped_or_explained():
    found = []
    for table in inv.export_tables():
        kept = set(_columns(table)) - set(inv.EXPORT[table].dropped_columns())
        for column in sorted(kept):
            shaped = any(part in column.lower() for part in inv.SECRET_SHAPED_NAME_PARTS)
            if shaped and (table, column) not in inv.NOT_A_SECRET:
                found.append((table, column))
    assert found == []
    for table, column in inv.NOT_A_SECRET:
        assert column in _columns(table), f"{table}.{column} is not a column"


def test_every_always_excluded_column_exists_somewhere_in_the_plan():
    every = set()
    for table in inv.plan_tables():
        every |= set(_columns(table))
    assert inv.ALWAYS_EXCLUDED_COLUMNS - every == set()


def test_the_credential_and_session_tables_are_left_out():
    for table in (
        "secure_credentials",
        "password_reset_tokens",
        "slack_link_codes",
        "mcp_oauth_codes",
        "mcp_oauth_refresh_tokens",
        "mcp_access_tokens",
        "token_blacklist",
        "invite_tokens",
    ):
        assert not inv.EXPORT[table].exported, table


def test_the_tables_about_the_person_are_the_four_arch_named():
    about = sorted(t for t, d in inv.EXPORT.items() if d.about_person)
    assert about == ["audit_logs", "ethics_audit_log", "learned_patterns", "user_trust_profiles"]


def test_project_integration_settings_export_only_the_keys_the_routes_accept():
    ((column, keys),) = inv.EXPORT["project_integrations"].json_keys
    assert column == "config"
    listed = getattr(domain, "PROJECT_INTEGRATION_CONFIG_KEYS", None)
    if listed is None:
        pytest.skip("issue 2703's list is not on this branch yet")
    assert set(keys) == set().union(*listed.values())


def test_the_inventory_module_still_imports_only_the_standard_library():
    import ast
    from pathlib import Path

    tree = ast.parse(Path(inv.__file__).read_text())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names <= {"dataclasses", "typing", "__future__"}


def test_audit_details_is_left_out_whole_and_never_by_a_list_of_dropped_keys():
    """HOST's condition (2026-12-18, 01MA4V2W6V): a list of dropped keys fails open on
    every new writer of ``details``. The column is excluded; no table exports a JSON
    column minus some keys unless its writers were read (each such entry is named here)."""
    audit = inv.EXPORT["audit_logs"]
    assert "details" in audit.dropped_columns()
    assert audit.json_drop == () and audit.json_keys == ()
    by_dropped_keys = sorted(t for t, d in inv.EXPORT.items() if d.json_drop)
    assert by_dropped_keys == ["knowledge_nodes", "learned_patterns"]
