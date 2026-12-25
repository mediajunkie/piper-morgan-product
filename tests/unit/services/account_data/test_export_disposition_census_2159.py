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
        assert not d.drop and not d.json_keys and not d.about_person
        assert table not in inv.JSON_NOT_YET_READ
        return
    assert not d.reason and not d.why
    columns = _columns(table)
    for name, kind in d.drop:
        assert name in columns, f"{table}.{name} is not a column"
        assert kind in inv.REASON_KINDS
    for name, keys in d.json_keys:
        assert name in columns and name not in d.dropped_columns()
        assert keys == tuple(sorted(keys))
    for name in inv.JSON_NOT_YET_READ.get(table, ()):
        assert name in columns, f"{table}.{name} is not a column"
        assert name not in d.dropped_columns(), f"{table}.{name} is excluded twice"
    assert set(inv.excluded_columns(table).values()) <= inv.REASON_KINDS
    assert set(columns) - set(inv.excluded_columns(table)), f"{table} would export no column"


def test_no_exported_table_exports_an_always_excluded_column():
    found = []
    for table in inv.export_tables():
        kept = set(_columns(table)) - set(inv.excluded_columns(table))
        found += [(table, c) for c in sorted(kept & inv.ALWAYS_EXCLUDED_COLUMNS)]
    assert found == []


def test_a_secret_shaped_column_name_is_dropped_or_explained():
    found = []
    for table in inv.export_tables():
        kept = set(_columns(table)) - set(inv.excluded_columns(table))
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


def _is_json(column):
    return "JSON" in str(column.type).upper()


def test_no_json_column_is_exported_on_trust():
    """Arch's condition A with HOST (2026-12-18). Every JSON column of an exported table
    is a list of kept keys, dropped, not yet read (so not exported), recorded as read, or
    (step 2, 2026-12-24) dropped as never written under the writer pin. Exactly one.
    There is no list of dropped keys anywhere: that fails open on every new writer."""
    assert not hasattr(inv.ExportDisposition(exported=True), "json_drop")
    unaccounted = []
    for table in inv.export_tables():
        d = inv.EXPORT[table]
        kept_by_keys = {name for name, _ in d.json_keys}
        for name, column in _columns(table).items():
            if not _is_json(column):
                continue
            places = [
                name in kept_by_keys,
                name in d.dropped_columns(),
                name in inv.JSON_NOT_YET_READ.get(table, ()),
                name in inv.JSON_NEVER_WRITTEN.get(table, ()),
                (table, name) in inv.FREE_JSON_READ,
            ]
            if sum(places) != 1:
                unaccounted.append((table, name, sum(places)))
    assert unaccounted == []


def test_the_json_maps_name_only_real_json_columns_of_exported_tables():
    exported = set(inv.export_tables())
    for listed in (inv.JSON_NOT_YET_READ, inv.JSON_NEVER_WRITTEN):
        for table, names in listed.items():
            assert table in exported, table
            for name in names:
                assert _is_json(_columns(table)[name]), f"{table}.{name}"
    for (table, name), who in inv.FREE_JSON_READ.items():
        assert table in exported and _is_json(_columns(table)[name])
        assert len(who) >= 20, "say who read the writers, and when"


def test_audit_details_is_left_out_whole():
    """HOST's condition (2026-12-18, 01MA4V2W6V): the column is excluded, and the README
    says so. A later delivery may export it by a list of kept keys per event."""
    assert inv.excluded_columns("audit_logs")["details"] == inv.INTERNAL


def test_a_bare_session_id_is_never_exported():
    for table in inv.export_tables():
        if "session_id" in _columns(table):
            assert inv.excluded_columns(table)["session_id"] == inv.INTERNAL


def test_rows_are_the_persons_own_wherever_the_table_has_an_owner_column():
    """Arch's condition B (2026-12-18): where a table has an owner column, export takes
    only the rows the person owns, even where the erase scope also reaches rows through
    a parent. The day lists are shared, another account's items in the person's list are
    not the person's data."""
    wrong = []
    for table in inv.export_tables():
        has_owner = any(
            inv.is_owner_column(name) and (table, name) not in inv.ACTOR_COLUMNS
            for name in _columns(table)
        )
        expected = inv.ROWS_OWNER if has_owner else inv.ROWS_SCOPE
        if inv.EXPORT[table].rows != expected:
            wrong.append((table, inv.EXPORT[table].rows, expected))
    assert wrong == []
    by_scope = sorted(t for t in inv.export_tables() if inv.EXPORT[t].rows == inv.ROWS_SCOPE)
    assert by_scope == [
        "conversation_links",
        "conversation_turns",
        "items",
        "project_repository_links",
        "users",
    ]


def test_a_column_naming_who_did_it_is_never_exported():
    """Arch (2026-12-18, 01MA4WRDCZ): a column that records who acted is not ownership.
    Every owner-named column ending in ``_by`` on an exported table is dropped."""
    kept = []
    for table in inv.export_tables():
        for name in _columns(table):
            if inv.is_owner_column(name) and name.endswith("_by"):
                if name not in inv.excluded_columns(table):
                    kept.append((table, name))
    assert kept == []
    assert inv.excluded_columns("list_items")["added_by"] == inv.NAMES_SOMEONE_ELSE
    assert inv.excluded_columns("user_api_keys")["created_by"] == inv.NAMES_SOMEONE_ELSE


def test_the_actor_columns_are_real_dropped_and_their_tables_export_by_scope():
    assert inv.ACTOR_COLUMNS == {
        ("conversation_links", "created_by"),
        ("project_repository_links", "linked_by"),
    }
    for table, name in inv.ACTOR_COLUMNS:
        assert name in _columns(table)
        assert inv.excluded_columns(table)[name] == inv.NAMES_SOMEONE_ELSE
        assert inv.EXPORT[table].rows == inv.ROWS_SCOPE
        # The erase plan reaches the table through a parent, never by this column.
        steps = [s for s in inv.PLAN if s.table == table]
        assert steps and all(":uid" not in s.where for s in steps)


def test_slack_identities_holds_no_token():
    assert sorted(_columns("slack_identities")) == [
        "id",
        "linked_at",
        "owner_id",
        "slack_team_id",
        "slack_user_id",
    ]


def test_the_columns_recorded_as_read_are_the_fifteen_of_2026_12_18_and_topics():
    """Arch's rulings on the first three writer reads (01MA50EDZX4H98F5KZDQTCQA75) and on
    the insight extractor read (01MA51M4SWNBGMJDSP66GGQPCD). A column joins this list
    only by a writer read and a ruling; each entry cites its read. Step 2 (2026-12-24)
    adds one: ``conversations.topics``, by Arch's own read."""
    assert sorted(inv.FREE_JSON_READ) == [
        ("conversations", "topics"),
        ("insights", "connected_insights"),
        ("insights", "context_tags"),
        ("insights", "learning"),
        ("knowledge_edges", "properties"),
        ("knowledge_nodes", "properties"),
        ("lists", "project_ids"),
        ("lists", "tags"),
        ("standup_conversations", "partial_capture"),
        ("standup_conversations", "preferences"),
        ("standup_conversations", "standup_versions"),
        ("todo_items", "related_todos"),
        ("todo_items", "tags"),
        ("user_grants", "evidence"),
        ("user_trust_profiles", "recent_events"),
        ("user_trust_profiles", "stage_history"),
    ]
    for key, who in inv.FREE_JSON_READ.items():
        if key == ("conversations", "topics"):
            assert "2026-12-24" in who and "01MAMXHGMTZ71HF9ARK4NDV3NJ" in who
        else:
            assert "2026-12-18" in who and "01MA5" in who
    # Counted 2026-12-24 and dropped as never written, under the writer pin (step 2).
    # Until then these waited in JSON_NOT_YET_READ.
    assert inv.JSON_NEVER_WRITTEN["todo_items"] == ("list_metadata", "external_refs")
    assert "insights" not in inv.JSON_NOT_YET_READ
    # The insights readings name their re-read trigger (HOST): the unwired bin hooks.
    for column in ("learning", "context_tags"):
        assert "issue 2706" in inv.FREE_JSON_READ[("insights", column)]
    assert inv.JSON_NEVER_WRITTEN["conversation_turns"] == (
        "entities",
        "references",
        "context_used",
    )


def test_turn_metadata_is_read_and_held_for_a_kept_keys_list():
    """Arch, 2026-12-18 (01MA541KWM4R2WJ0B2W0XBGED5). The column was read, so "not yet
    read" would be untrue; it holds some of the person's own repository titles, so
    "internal" would be untrue too. It is its own kind and it is not exported."""
    assert inv.HELD_FOR_KEPT_KEYS in inv.REASON_KINDS
    assert inv.excluded_columns("conversation_turns")["metadata"] == inv.HELD_FOR_KEPT_KEYS
    assert "metadata" not in inv.JSON_NOT_YET_READ.get("conversation_turns", ())
    assert "metadata" not in inv.JSON_NEVER_WRITTEN["conversation_turns"]
    assert ("conversation_turns", "metadata") not in inv.FREE_JSON_READ
    assert inv.EXPORT["conversation_turns"].json_keys == ()
    note = inv.EXPORT["conversation_turns"].note
    for said in ("reference_relations", "milestones", "context_entities_matched", "kept-keys"):
        assert said in note, said
    # The kind is used for exactly these columns, by name: a third needs its own ruling
    # (Arch 01MA57HECSP8SZTYWP1GYCWH3V).
    held = [
        (table, name)
        for table in inv.export_tables()
        for name, kind in inv.EXPORT[table].drop
        if kind == inv.HELD_FOR_KEPT_KEYS
    ]
    assert sorted(held) == [("conversation_turns", "metadata"), ("conversations", "context")]


def test_a_conversations_dialogue_state_is_held_and_topics_is_recorded_as_read():
    """Arch and HOST, 2026-12-18. ``conversations.context`` holds the person's words in
    two places, so it is neither internal nor unread. ``topics``: Arch corrected the
    12-18 line that tied it to ``conversation_turns.entities`` (2026-12-24,
    01MAMXHGMTZ71HF9ARK4NDV3NJ). Every turn save merges intent labels into it, so it has
    a live writer; it is recorded as read and exports, with its re-read trigger."""
    out = inv.excluded_columns("conversations")
    assert out["context"] == inv.HELD_FOR_KEPT_KEYS
    assert "topics" not in out
    assert "conversations" not in inv.JSON_NOT_YET_READ
    assert "conversations" not in inv.JSON_NEVER_WRITTEN
    read = inv.FREE_JSON_READ[("conversations", "topics")]
    assert "intent labels" in read
    assert "Re-read if conversation_turns.entities gains a writer" in read
    assert "entities" in inv.JSON_NEVER_WRITTEN["conversation_turns"]
    note = inv.EXPORT["conversations"].note
    for said in ("layer4_state", "interview answer", "pending offer", "shape by shape"):
        assert said in note, said


def test_a_to_dos_assignee_is_never_exported():
    """Arch, 2026-12-18: ``assigned_to`` names a person who need not be the owner. Same
    rule as ``created_by`` and ``linked_by``: no column naming who is exported."""
    assert "assigned_to" in _columns("todo_items")
    assert inv.excluded_columns("todo_items")["assigned_to"] == inv.NAMES_SOMEONE_ELSE
    assert inv.EXPORT["todo_items"].rows == inv.ROWS_OWNER
    assert "shared_with" not in _columns("todo_items")
    # No other exported table has an assignee column left in.
    kept = [
        (table, name)
        for table in inv.export_tables()
        for name in _columns(table)
        if name.startswith("assigned_") and name not in inv.excluded_columns(table)
    ]
    assert kept == []


def test_items_export_by_scope_and_name_their_re_read_trigger():
    """Arch, 2026-12-18: item writes are owner-only, so scope rows are the person's own
    writing. The note names what would change that."""
    d = inv.EXPORT["items"]
    assert d.rows == inv.ROWS_SCOPE
    assert "owner-only" in d.note and "user_can_write" in d.note


def test_the_insights_record_says_why_live_sharing_does_not_reach_a_lesson():
    """HOST's wording (01MA54EKE8ZV4T4E8E27D5VPFE): the record rests on the unwired bin
    hooks, and says in so many words that it does not rest on sharing being off."""
    said = inv.FREE_JSON_READ[("insights", "learning")]
    assert "while no code calls the two bin hooks" in said
    assert "sharing is live for lists and projects and is not what this rests on" in said


def test_the_standup_record_exports_what_the_person_chose_typed_and_was_shown():
    """Arch and HOST, 2026-12-18 (01MA56TSCEYMMWSSN2KQR36V86, 01MA56KTWZQH6XG5YDJ65QTJTF).
    Dialogue state is dropped as internal; the unwritten encrypted turns column was
    counted on 2026-12-24 and is dropped as never written, under the writer pin; earlier
    drafts export because the current draft does."""
    out = inv.excluded_columns("standup_conversations")
    assert out["context"] == inv.INTERNAL
    assert out["turns"] == inv.NEVER_WRITTEN
    assert inv.JSON_NEVER_WRITTEN["standup_conversations"] == ("turns",)
    for column in ("preferences", "partial_capture", "standup_versions", "current_standup"):
        assert column in _columns("standup_conversations") and column not in out, column
    assert "old rows" in inv.EXPORT["standup_conversations"].note
    assert "before delivery" in inv.FREE_JSON_READ[("standup_conversations", "standup_versions")]


def test_the_kept_keys_lists_are_the_nine_ruled_columns():
    """A JSON column exported by a list of keys is a ruling each time (Arch and HOST,
    2026-12-18, 01MA588S9T6409XAKREVD4ZM86 and 01MA5829MFGB3EDPASSHN1N8DT; Arch
    01MA59S1HBYBZTY8TNP13C2337 and 01MA59T1W7CC1GSQZ5CK20AWJK). A tenth column, or a key
    added to one of these, needs its writer read first."""
    kept = {
        (table, column): keys for table, d in inv.EXPORT.items() for column, keys in d.json_keys
    }
    assert kept == {
        ("artifacts", "payload"): ("tags", "title"),
        ("connector_configs", "config"): (
            "default_database",
            "default_repository",
            "default_repository_source",
            "default_response_channel",
            "monitored_channels",
            "notification_channel",
            "primary_calendar",
            "selected_calendars",
            "selected_databases",
            "selected_repositories",
        ),
        ("feedback", "context"): ("page_path",),
        ("knowledge_nodes", "node_metadata"): ("filter_reason", "is_filtered"),
        ("learned_patterns", "pattern_data"): ("action_type", "context", "timestamp"),
        ("personalization_contexts", "context"): ("Standing Priorities", "User Context"),
        ("project_integrations", "config"): (
            "channel",
            "project_key",
            "repository",
            "team_id",
            "url",
        ),
        ("uploaded_files", "file_metadata"): ("original_filename", "tags", "uploaded_at"),
        ("users", "preferences"): (
            "inference_verification_meta",
            "timezone",
            "upm",
            "verified_inferences",
            "working_mode",
        ),
    }
    # Who uploaded a file is a column-of-who-did-it inside the JSON: never a kept key.
    assert "uploaded_by" not in kept[("uploaded_files", "file_metadata")]
    assert "github_username" not in kept[("connector_configs", "config")]


def test_the_default_repository_keys_kept_are_the_ones_the_writer_stores():
    from services.connectors import config_service

    keys = dict(inv.EXPORT["connector_configs"].json_keys)["config"]
    assert config_service.DEFAULT_REPO_KEY in keys
    assert config_service.DEFAULT_REPO_SOURCE_KEY in keys


def test_feedback_exports_its_status_and_not_the_operators_triage():
    out = inv.excluded_columns("feedback")
    assert out["priority"] == inv.INTERNAL
    assert out["sentiment_score"] == inv.INTERNAL
    assert "status" in _columns("feedback") and "status" not in out
    assert "context" not in out
    for held in ("conversation_context", "categories", "tags"):
        assert out[held] == inv.NEVER_WRITTEN, held
    assert "operator triage" in inv.EXPORT["feedback"].note


def test_a_column_with_no_feeder_is_dropped_as_never_written():
    """Step 2, 2026-12-24. Until the counts read this asserted NOT_YET_READ."""
    assert inv.excluded_columns("connector_bindings")["capability_profile"] == inv.NEVER_WRITTEN
    for table in ("artifacts", "uploaded_files", "connector_configs"):
        assert table not in inv.JSON_NOT_YET_READ, table
        assert table not in inv.JSON_NEVER_WRITTEN, table


def test_the_operators_flag_is_not_a_kept_key_and_the_preference_map_names_its_condition():
    """HOST (01MA5A78E4FQNAYSTD9575KTHG): the connect flag is an operator's decision about
    the account. Arch (01MA5AX6ANM6T00N16CJ6F57D7): upm exports whole on the condition
    that the key-name count covers its inner keys."""
    kept = dict(inv.EXPORT["users"].json_keys)["preferences"]
    from services.mcp.server.allowlist import MCP_ALLOW_KEY

    assert MCP_ALLOW_KEY not in kept
    note = inv.EXPORT["users"].note
    assert "operator's access decision" in note
    assert "inner key names under upm" in note and "two-level list" in note


def test_the_personalization_keys_kept_are_the_ones_the_seed_writes():
    from services.configuration.neutral_context import NEUTRAL_DEFAULT_CONTEXT

    kept = dict(inv.EXPORT["personalization_contexts"].json_keys)["context"]
    assert sorted(kept) == sorted(NEUTRAL_DEFAULT_CONTEXT)


def test_a_learned_pattern_exports_the_chat_keys_and_never_the_slack_ones():
    kept = dict(inv.EXPORT["learned_patterns"].json_keys)["pattern_data"]
    for slack_key in ("name", "triggers", "attention_response"):
        assert slack_key not in kept, slack_key
    assert "re-read" in inv.EXPORT["learned_patterns"].note


def test_an_audit_rows_old_and_new_values_are_dropped_as_a_credential_reference():
    out = inv.excluded_columns("audit_logs")
    assert out["old_value"] == inv.CREDENTIAL
    assert out["new_value"] == inv.CREDENTIAL
    assert out["details"] == inv.INTERNAL


def test_readings_that_rest_on_a_guard_or_a_writer_name_their_re_read_trigger():
    assert "checked_evidence" in inv.FREE_JSON_READ[("user_grants", "evidence")]
    assert "checked_evidence" in inv.EXPORT["user_grants"].note
    for column in ("recent_events", "stage_history"):
        assert "Re-read if matched text" in inv.FREE_JSON_READ[("user_trust_profiles", column)]
    for table in ("knowledge_nodes", "knowledge_edges"):
        assert "issue 2712" in inv.EXPORT[table].note, table


def test_the_unwritten_objects_are_dropped_as_never_written():
    """Step 2, 2026-12-24 (Arch 01MAMXHGMTZ71HF9ARK4NDV3NJ, HOST
    01MAMXTY4CSBT7KJ42C0ZZS91K). Until the counts read, these five waited in
    JSON_NOT_YET_READ. They and nine more are now dropped as never written; the pin on
    their writers is ``test_never_written_columns_pin_2159.py``."""
    dropped = {
        "lists": ("metadata",),
        "todo_items": ("list_metadata", "external_refs"),
        "knowledge_edges": ("node_metadata",),
        "conversation_links": ("additional_types",),
        "conversational_memory_entries": ("entities_mentioned",),
    }
    for table, columns in dropped.items():
        assert inv.JSON_NEVER_WRITTEN[table] == columns, table
    for table in ("users", "audit_logs", "user_grants", "user_trust_profiles"):
        assert table not in inv.JSON_NOT_YET_READ, table
        assert table not in inv.JSON_NEVER_WRITTEN, table
    assert sum(len(c) for c in inv.JSON_NEVER_WRITTEN.values()) == 14
    assert len(inv.JSON_NEVER_WRITTEN) == 9
    # The one column still not read, and so still not exported.
    assert inv.JSON_NOT_YET_READ == {"ethics_audit_log": ("details",)}
    assert inv.NEVER_WRITTEN in inv.REASON_KINDS
    for table, columns in inv.JSON_NEVER_WRITTEN.items():
        for name in columns:
            assert inv.excluded_columns(table)[name] == inv.NEVER_WRITTEN, f"{table}.{name}"
