"""The owner inventory: every table that holds a person's data, and how each is cleared.

Moved here from ``scripts/erase_user.py`` unchanged (issue 2159 step 1, shared with 2158; Arch's
order of 2026-12-04: the inventory move, then the disposition census, then the measurement, then
the delivery). ``scripts/erase_user.py`` is still the one erase path and reads this module; the
export build reads the same list, so anything erase purges, export accounts for.

This module imports nothing from the application and opens no connection: the erase script loads
it in the deployed image before any database work, and the census tests load it without one.

The census ratchet is ``tests/test_architecture_enforcement.py::TestEraseUserCensus2064``: every
user-owned table is in ``PLAN`` or in ``ALLOW_LIST`` with a written reason.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple

# ---------------------------------------------------------------------------
# The plan. ORDER IS THE DEPENDENCY ORDER: children before parents, users last.
# ``where`` is a SQL predicate over the step's table. It may use :uid (the
# user's id as text) and the scope arrays resolved once before any write
# (:conv_ids, :todo_ids, :list_ids, :project_ids, :repo_ids, :node_ids,
# :slack_ids). Every column is compared as ``::text`` so the predicate holds
# for UUID, CHAR(36) and VARCHAR owner columns alike (the #1621 lesson: the
# live schema's column types drifted from the model's).
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Step:
    table: str
    where: str
    action: str = "delete"  # "delete" | "detach" (UPDATE … SET <detach_column> = NULL)
    detach_column: Optional[str] = None
    why: str = ""


def _own(*cols: str) -> str:
    return " OR ".join(f"{c}::text = :uid" for c in cols)


def _in(col: str, scope: str) -> str:
    return f"{col}::text = ANY(CAST(:{scope} AS text[]))"


# Issue 2710: the same three conditions as the conversation purge's match
# (services/database/conversation_purge.py), against the person's own conversation ids.
ETHICS_OLD_ROWS_OF_CONVS = (
    "(session_id IS NULL AND event_type = 'ethics_decision' "
    "AND (details -> 'audit_data' ->> 'session_id') = ANY(CAST(:conv_ids AS text[])))"
)

PLAN: Tuple[Step, ...] = (
    # --- conversations and everything hanging off them (no FK to users) ---
    Step(
        "conversation_links",
        _in("conversation_id", "conv_ids"),
        why="links between the user's turns",
    ),
    Step(
        "conversation_turns",
        _in("conversation_id", "conv_ids"),
        why="the user's messages and Piper's replies",
    ),
    Step(
        "conversational_memory_entries",
        f"{_own('user_id', 'owner_id')} OR {_in('conversation_id', 'conv_ids')}",
        why="memory of the user's conversations (FK to conversations, no ondelete)",
    ),
    Step(
        "session_activity", _own("owner_id"), why="external artifacts the user's sessions created"
    ),
    Step("conversations", _own("user_id", "owner_id"), why="no FK to users"),
    Step("standup_conversations", _own("user_id", "owner_id"), why="no FK to users"),
    Step("insights", _own("user_id", "owner_id"), why="no FK to users"),
    # Issue 2813: a document's record links to its upload or saved output with RESTRICT,
    # so the records go before ``artifacts`` (next) and ``uploaded_files`` (below). The
    # person's records are found by owner, and also through the person's own saved
    # outputs and uploads, so neither delete can be refused by a record this step missed.
    Step(
        "documents",
        f"{_own('owner_id')} "
        "OR artifact_id IN (SELECT id FROM artifacts WHERE owner_id::text = :uid) "
        "OR uploaded_file_id IN (SELECT id FROM uploaded_files WHERE owner_id::text = :uid)",
        why="owner FK has no ondelete; ChromaDB chunks cleared first; deleted before the "
        "saved outputs and uploads its rows link to (RESTRICT)",
    ),
    Step("artifacts", _own("owner_id"), why="no FK to users"),
    Step(
        "ethics_audit_log",
        f"{_own('user_id')} OR {_in('session_id', 'conv_ids')} OR {ETHICS_OLD_ROWS_OF_CONVS}",
        why="no FK to users; per-user boundary decisions. A row is the person's by its "
        "account column, by its conversation column, or, for a decision row whose columns "
        "are empty, by the conversation id stored inside it (issue 2710)",
    ),
    Step("feedback", _own("user_id", "owner_id"), why="user_id FK has no ondelete"),
    # --- lists and todos (joined inheritance: todo_items.id -> items.id) ---
    Step(
        "list_memberships",
        f"{_own('owner_id')} OR {_in('todo_id', 'todo_ids')} OR {_in('list_id', 'list_ids')}",
        why="references todo_items and lists without ondelete",
    ),
    Step(
        "list_items",
        f"{_own('owner_id')} OR {_in('list_id', 'list_ids')}",
        why="list_id FK has no ondelete",
    ),
    Step(
        "todo_items",
        _own("owner_id"),
        why="owner FK has no ondelete; self-parent FK in one statement",
    ),
    Step(
        "items",
        f"{_in('id', 'todo_ids')} OR {_in('list_id', 'list_ids')}",
        why="base rows of the user's todos (no owner column of their own)",
    ),
    Step("lists", _own("owner_id"), why="owner FK has no ondelete"),
    # --- knowledge graph ---
    Step(
        "knowledge_edges",
        f"{_own('owner_id')} OR {_in('source_node_id', 'node_ids')} OR {_in('target_node_id', 'node_ids')}",
        why="node FKs have no ondelete",
    ),
    Step("knowledge_nodes", _own("owner_id")),
    # --- projects and repositories ---
    Step(
        "project_repository_links",
        f"{_in('project_id', 'project_ids')} OR {_in('repository_id', 'repo_ids')}",
        why="no owner column; FKs to projects and repositories have no ondelete",
    ),
    Step(
        "project_integrations",
        f"{_own('owner_id')} OR {_in('project_id', 'project_ids')}",
        why="owner and project FKs have no ondelete",
    ),
    Step("projects", _own("owner_id")),
    Step("repositories", _own("owner_id"), why="owner FK has no ondelete"),
    # --- content stores (their outside-Postgres halves are cleared before this) ---
    Step(
        "uploaded_files", _own("owner_id"), why="files on disk removed first via the storage seam"
    ),
    # --- connectors, personalization, learning ---
    Step("connector_bindings", _own("owner_id"), why="owner FK has no ondelete"),
    Step("connector_configs", _own("owner_id"), why="owner FK has no ondelete"),
    Step("personality_profiles", _own("user_id", "owner_id"), why="user_id FK has no ondelete"),
    Step("personalization_contexts", _own("owner_id"), why="owner FK has no ondelete"),
    Step("learned_patterns", _own("user_id")),
    Step("learning_settings", _own("user_id")),
    Step("user_trust_profiles", _own("user_id")),
    Step("user_grants", _own("user_id"), why="what the person said Piper may do (ADR-086)"),
    Step("account_spend", _own("user_id"), why="Piper's count of its spend on the person's key"),
    Step(
        "account_spend_split",
        _own("user_id"),
        why="where that count went today, by provider and model (issue 2651)",
    ),
    Step(
        "people",
        f"{_own('user_id')} OR lower(address) = "
        "(SELECT lower(email) FROM users WHERE id::text = :uid)",
        why="the person's entry on the people list: the linked row, and an unlinked one "
        "with the account's address (the link is only set when the page is read)",
    ),
    # --- identity, auth and Slack linking ---
    Step("password_reset_tokens", _own("user_id"), why="user FK has no ondelete"),
    Step("slack_link_codes", _own("user_id"), why="user FK has no ondelete"),
    Step(
        "slack_link_attempts",
        _in("slack_user_id", "slack_ids"),
        why="rate-limit ledger keyed by the user's Slack ids (no FK)",
    ),
    Step("slack_identities", _own("owner_id"), why="owner FK has no ondelete"),
    Step("mcp_oauth_codes", _own("user_id")),
    Step("mcp_oauth_refresh_tokens", _own("user_id")),
    Step("mcp_access_tokens", _own("user_id")),
    Step("token_blacklist", _own("user_id")),
    Step("audit_logs", _own("user_id")),
    Step("user_api_keys", _own("user_id"), why="the user's stored provider keys (#358)"),
    Step(
        "secure_credentials",
        "strpos(name, :uid) > 0",
        why="hosted keychain rows; names carry the user id ({uid}_{provider}_api_key)",
    ),
    Step(
        "invite_tokens",
        _own("used_by_user_id"),
        action="detach",
        detach_column="used_by_user_id",
        why="operator records of minted invites: unlink the user, keep the spent token",
    ),
    Step(
        "owner_setup_marker",
        _own("first_user_id"),
        action="detach",
        detach_column="first_user_id",
        why="issue 2474: the record that owner-first sign-up was used on this copy: "
        "unlink the account, KEEP the row, so the route never opens again",
    ),
    Step("users", "id::text = :uid", why="the account itself, last"),
)

# Tables that carry a user-owner column (or an FK to users / to a planned table)
# but are deliberately NOT in the plan. Each needs a written reason; the census
# ratchet (tests/test_architecture_enforcement.py::TestEraseUserCensus2064)
# fails on any user-owned table that is neither planned nor listed here.
ALLOW_LIST: Dict[str, str] = {}

# Column names that make a table user-owned for the census (plus any column
# ending in ``_user_id`` and any FK to users.id).
OWNER_COLUMN_NAMES = frozenset(
    {
        "user_id",
        "owner_id",
        "created_by",
        "added_by",
        "linked_by",
        "used_by_user_id",
        "principal",
        "principal_id",
    }
)

SCOPE_QUERIES: Dict[str, str] = {
    "conv_ids": "SELECT id::text FROM conversations WHERE " + _own("user_id", "owner_id"),
    "todo_ids": "SELECT id::text FROM todo_items WHERE " + _own("owner_id"),
    "list_ids": "SELECT id::text FROM lists WHERE " + _own("owner_id"),
    "project_ids": "SELECT id::text FROM projects WHERE " + _own("owner_id"),
    "repo_ids": "SELECT id::text FROM repositories WHERE " + _own("owner_id"),
    "node_ids": "SELECT id::text FROM knowledge_nodes WHERE " + _own("owner_id"),
    "slack_ids": "SELECT slack_user_id::text FROM slack_identities WHERE " + _own("owner_id"),
}


def plan_tables() -> List[str]:
    return [s.table for s in PLAN]


# ---------------------------------------------------------------------------
# The census (shared by the ratchet and the live-schema check)
# ---------------------------------------------------------------------------


def is_owner_column(name: str) -> bool:
    return name in OWNER_COLUMN_NAMES or name.endswith("_user_id")


def user_owned_tables(metadata) -> Dict[str, str]:
    """Every table in ``metadata`` that holds user data, with why it counts.

    A table counts when it has an owner-named column, an FK to users.id, or an
    FK to another table that counts (a child of user data is user data). The
    last rule runs to a fixed point, so grandchildren count too.
    """
    owned: Dict[str, str] = {}
    for t in metadata.tables.values():
        if t.name == "users":
            owned[t.name] = "the account"
            continue
        cols = [c.name for c in t.columns if is_owner_column(c.name)]
        fk_users = [fk.parent.name for fk in t.foreign_keys if fk.column.table.name == "users"]
        if cols or fk_users:
            owned[t.name] = f"owner columns {sorted(set(cols) | set(fk_users))}"
    changed = True
    while changed:
        changed = False
        for t in metadata.tables.values():
            if t.name in owned:
                continue
            parents = sorted({fk.column.table.name for fk in t.foreign_keys} & set(owned))
            if parents:
                owned[t.name] = f"FK to user-owned {parents}"
                changed = True
    return owned


def fk_census(metadata) -> Dict[str, int]:
    """Arch's 10-16 numbers, recomputed: FKs to users by ondelete, and owner
    columns with no FK to users at all."""
    cascade = no_action = 0
    no_fk_cols = 0
    for t in metadata.tables.values():
        fk_cols = set()
        for fk in t.foreign_keys:
            if fk.column.table.name == "users":
                fk_cols.add(fk.parent.name)
                if (fk.ondelete or "").upper() == "CASCADE":
                    cascade += 1
                else:
                    no_action += 1
        for c in t.columns:
            if is_owner_column(c.name) and c.name not in fk_cols and t.name != "users":
                no_fk_cols += 1
    return {"fk_cascade": cascade, "fk_no_ondelete": no_action, "owner_cols_without_fk": no_fk_cols}


def unplanned(owned: Iterable[str]) -> List[str]:
    planned = set(plan_tables()) | set(ALLOW_LIST)
    return sorted(set(owned) - planned)


# ---------------------------------------------------------------------------
# Export dispositions (issue 2159 step 2). Every table in ``PLAN`` has one: exported, or
# left out with a reason. Anything erase purges, export accounts for.
#
# Arch's ruling (decisions.log, 2026-12-04 09:00): credentials and ciphertext are never
# exported; session records and invite codes are left out; rows about the person
# (``about_person``) are exported only after the table is read for other accounts' data,
# with such fields dropped and named; vector chunks are derived and left out.
#
# This is the list the export build reads and the README is generated from. It names what
# is exported; it does not build anything.
# ---------------------------------------------------------------------------

# Why a table or a column is left out. The words a person reads are CXO's and live with
# the README; these are the kinds.
CREDENTIAL = "credential"  # a secret, a hash of one, or a reference to one
SESSION_RECORD = "session_record"  # sign-in tokens, link codes, reset codes, rate ledgers
OPERATOR_RECORD = "operator_record"  # the operator's record, not the account's data
DERIVED = "derived"  # made from something that is exported
INTERNAL = "internal"  # a server-side pointer that means nothing outside Piper
NAMES_SOMEONE_ELSE = "names_someone_else"  # a field that names another account or person
# A JSON column whose writers have not been read yet. It is not exported until they are
# (Arch and HOST, 2026-12-18): nothing leaves the account on trust.
NOT_YET_READ = "not_yet_read"
# A JSON column whose writers HAVE been read, and which holds a service record with some
# of the person's own content inside it. It is neither internal nor unread. It stays out
# until a list of kept keys is decided (CXO and PPM), then moves to ``json_keys``
# (Arch, 2026-12-18, 01MA541KWM4R2WJ0B2W0XBGED5).
HELD_FOR_KEPT_KEYS = "held_for_kept_keys"
# A JSON column that code stores from a field nothing fills, and that a counts read found
# holding only the empty value. It is dropped as internal, never written, and a pin fails
# the day something starts to fill it (Arch and HOST, 2026-12-24).
NEVER_WRITTEN = "never_written"

REASON_KINDS = frozenset(
    {
        CREDENTIAL,
        SESSION_RECORD,
        OPERATOR_RECORD,
        DERIVED,
        INTERNAL,
        NAMES_SOMEONE_ELSE,
        NOT_YET_READ,
        HELD_FOR_KEPT_KEYS,
        NEVER_WRITTEN,
    }
)

# Which rows of an exported table are the person's (Arch's condition B, 2026-12-18).
ROWS_OWNER = "owner"  # only rows whose owner column is the person, even where the erase
# scope also reaches rows through a parent (a list, a project, a conversation)
ROWS_SCOPE = "scope"  # the table has no owner column: the rows the erase scope finds


@dataclass(frozen=True)
class ExportDisposition:
    exported: bool
    # Left-out tables: one of REASON_KINDS, and a sentence saying why.
    reason: str = ""
    why: str = ""
    # Exported tables: columns never exported, each with its reason kind.
    drop: Tuple[Tuple[str, str], ...] = ()
    # Exported tables: for a JSON column, the only keys exported (issue 2703's list for
    # ``project_integrations.config``). Any other key in that column is never exported.
    json_keys: Tuple[Tuple[str, Tuple[str, ...]], ...] = ()
    # Exported tables: ROWS_OWNER or ROWS_SCOPE.
    rows: str = ROWS_OWNER
    # Arch, 2026-12-04: a table of rows about the person, read for other accounts' data.
    about_person: bool = False
    note: str = ""

    def dropped_columns(self) -> Tuple[str, ...]:
        return tuple(name for name, _ in self.drop)


def _out(reason: str, why: str) -> ExportDisposition:
    return ExportDisposition(exported=False, reason=reason, why=why)


def _in_full(note: str = "", rows: str = ROWS_OWNER) -> ExportDisposition:
    return ExportDisposition(exported=True, note=note, rows=rows)


EXPORT: Dict[str, ExportDisposition] = {
    # --- conversations ---
    "conversation_links": ExportDisposition(
        exported=True,
        rows=ROWS_SCOPE,
        drop=(("created_by", NAMES_SOMEONE_ELSE),),
        note="created_by records who or what made the link (a user or the system), not "
        "whose the row is. The row is the person's through their conversation",
    ),
    "conversation_turns": ExportDisposition(
        exported=True,
        rows=ROWS_SCOPE,
        drop=(("metadata", HELD_FOR_KEPT_KEYS),),
        note="encrypted at rest; exported as readable text. metadata was read 2026-12-18 "
        "(Lead 01MA503JS0VN7J1KH0SG5F8392 and 01MA53G8R733JSAT5R1SE301BV; Arch "
        "01MA541KWM4R2WJ0B2W0XBGED5): a service record of how each reply was made. Six "
        "of the keys under record_references hold labels, record numbers and counts; the "
        "seventh, reference_relations, holds the titles of the person's own repository "
        "milestones. The push record's context_entities_matched is empty only while the "
        "push step passes empty context lists; if it is ever given real ones it holds "
        "entity names. Held until CXO and PPM decide a kept-keys list",
    ),
    "conversational_memory_entries": _in_full(),
    "session_activity": _in_full(),
    "conversations": ExportDisposition(
        exported=True,
        drop=(("context", HELD_FOR_KEPT_KEYS),),
        note="encrypted at rest; exported as readable text. context was read 2026-12-18 "
        "(Lead 01MA575N2YKY4D0S3Y8RXRC2K4; Arch 01MA57HECSP8SZTYWP1GYCWH3V; HOST "
        "01MA57ACE6CN56RZDYZ9KJ3JW4): dialogue state kept across a restart under one key, "
        "layer4_state. It holds the person's words in two places: the first-contact "
        "interview answer (also in the turn that carried it, which is exported) and a "
        "pending offer record. Before this column is ever moved to a kept-keys list, the "
        "offer record is read shape by shape, and a record that holds what the person "
        "asked stays on the held side",
    ),
    "standup_conversations": ExportDisposition(
        exported=True,
        drop=(("context", INTERNAL),),
        note="encrypted at rest; exported as readable text. context is dialogue state: on "
        "today's writers, two flags and one of three fixed sentences of Piper's (Lead "
        "01MA56JBG4E09ZXGECN9T8JTD0; Arch 01MA56TSCEYMMWSSN2KQR36V86; HOST "
        "01MA56KTWZQH6XG5YDJ65QTJTF). The drop rests on the current writers: old rows may "
        "hold keys from earlier code. standup_versions exports like current_standup, the "
        "same content; a rule about names in generated text would apply to both columns "
        "together, never to one",
    ),
    "insights": _in_full("rows the person removed are still held until erase, so they export"),
    "artifacts": ExportDisposition(
        exported=True,
        json_keys=(("payload", ("tags", "title")),),
        note="encrypted at rest; exported as readable text. payload is written by merge, "
        "one key at a time: the person's title (save and rename) and their tags, which "
        "only the owner can set on an artifact (Lead 01MA57VRV4CVA6M6M7CW30H4DF; Arch "
        "01MA588S9T6409XAKREVD4ZM86; HOST 01MA5829MFGB3EDPASSHN1N8DT). A new key stays "
        "out until its writer is read",
    ),
    "feedback": ExportDisposition(
        exported=True,
        drop=(("priority", INTERNAL), ("sentiment_score", INTERNAL)),
        json_keys=(("context", ("page_path",)),),
        note="priority and sentiment_score are operator triage, not the person's. status "
        "is exported: what happened to their feedback is fair for a person to see. "
        "context is the path of the page the feedback was sent from, the one key the "
        "route writes (Lead 01MA57JVXQC47Q35G1NYBPE054; Arch 01MA588S9T6409XAKREVD4ZM86; "
        "HOST 01MA5829MFGB3EDPASSHN1N8DT; CXO 01MA58AFASBGMJZM1HRRD03J9D)",
    ),
    # --- lists and todos ---
    "list_memberships": ExportDisposition(
        exported=True,
        drop=(("added_by", NAMES_SOMEONE_ELSE),),
        note="added_by may be another account once lists are shared",
    ),
    "list_items": ExportDisposition(
        exported=True,
        drop=(("added_by", NAMES_SOMEONE_ELSE),),
        note="added_by may be another account once lists are shared (Arch, 2026-12-18)",
    ),
    "todo_items": ExportDisposition(
        exported=True,
        drop=(("assigned_to", NAMES_SOMEONE_ELSE),),
        note="assigned_to names a person who need not be the owner; nothing writes it "
        "(Arch, 2026-12-18, 01MA541KWM4R2WJ0B2W0XBGED5). The to-do share routes could not "
        "work (the table has no shared_with column) and were removed (issue 2707), "
        "so every row is the owner's",
    ),
    "items": _in_full(
        "item writes are owner-only: the add, update and delete routes each look the list "
        "up by its owner (Lead 01MA53N64XAPSBKBBP6V7JTZR3; Arch 01MA541KWM4R2WJ0B2W0XBGED5), "
        "so the items of a person's own lists are their own writing. Re-read this row "
        "scope if any shared role is ever allowed to write items (the trigger: a caller "
        "of user_can_write appears)",
        rows=ROWS_SCOPE,
    ),
    "lists": ExportDisposition(
        exported=True,
        drop=(("shared_with", NAMES_SOMEONE_ELSE),),
        note="shared_with holds other accounts' ids. tags and project_ids are lists of the "
        "person's own words and their own project ids; metadata is never written and is "
        "dropped (counts read 2026-12-24)",
    ),
    # --- knowledge graph ---
    "knowledge_edges": _in_full(
        note="properties is whatever the person sent to the edge route: their own data. "
        "That route is removed (issue 2712, PPM 2026-12-18); a row already stored "
        "stays the person's. node_metadata is never written and is dropped (counts read "
        "2026-12-24)",
    ),
    "knowledge_nodes": ExportDisposition(
        exported=True,
        drop=(("embedding_vector", DERIVED),),
        json_keys=(("node_metadata", ("filter_reason", "is_filtered")),),
        note="properties is whatever the person sent to the node route: their own data. "
        "That route is removed (issue 2712, PPM 2026-12-18); a row already stored "
        "stays the person's. node_metadata "
        "exports only the two keys the privacy filter writes; a key from a path that no "
        "longer runs stays out until a count of key names is read",
    ),
    # --- projects and repositories ---
    "project_repository_links": ExportDisposition(
        exported=True,
        rows=ROWS_SCOPE,
        drop=(("linked_by", NAMES_SOMEONE_ELSE),),
        note="linked_by records who made the link, not whose the row is. The row is the "
        "person's through their project",
    ),
    "project_integrations": ExportDisposition(
        exported=True,
        json_keys=(("config", ("channel", "project_key", "repository", "team_id", "url")),),
        note="settings export only the keys the routes accept (issue 2703)",
    ),
    "projects": ExportDisposition(
        exported=True,
        drop=(("shared_with", NAMES_SOMEONE_ELSE),),
        note="shared_with holds other accounts' ids",
    ),
    "repositories": _in_full(),
    # --- content stores ---
    "documents": ExportDisposition(
        exported=True,
        drop=(
            ("chromadb_base_id", INTERNAL),
            ("content_sha256", INTERNAL),
        ),
        note="the index chunks are derived from the uploads and are not exported. Since "
        "issue 2813 every upload and saved output has a row here, so an upload appears "
        "twice in a bundle: as its uploaded_files row and as this record of it. The "
        "record carries no name and no content of its own: source_kind, the link "
        "(uploaded_file_id or artifact_id, ids the same bundle already holds), and for a "
        "connector's document its connector, external_item_id and external_version, "
        "which nothing writes yet. content_sha256 is a fingerprint of the file's bytes, "
        "derived from the file the bundle carries, and is left out",
    ),
    "uploaded_files": ExportDisposition(
        exported=True,
        drop=(("storage_path", INTERNAL),),
        json_keys=(("file_metadata", ("original_filename", "tags", "uploaded_at")),),
        note="the files themselves are in the bundle, decrypted only into the stream. "
        "file_metadata exports the file's name, upload time and tags. uploaded_by is left "
        "out (it names who did it). An admin may have written a file's tags; they export "
        "because the owner sees them on their own Files page, and that ruling rests on "
        "the tags being shown to the owner (Lead 01MA57VRV4CVA6M6M7CW30H4DF; Arch "
        "01MA588S9T6409XAKREVD4ZM86; HOST 01MA5829MFGB3EDPASSHN1N8DT)",
    ),
    # --- connectors, personalization, learning ---
    "connector_bindings": _in_full("which apps are connected; no token is in this table"),
    "connector_configs": ExportDisposition(
        exported=True,
        json_keys=(
            (
                "config",
                (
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
            ),
        ),
        note="channel, calendar, database and repository choices: the ten keys the "
        "settings routes and the default-repository writer store. They are the person's "
        "own picks, shown on their Settings page; a calendar id that is someone's email "
        "address is there because the person chose that calendar. github_username and any "
        "key an old preferences file brought stay out until a count of key names (Lead "
        "01MA58126BHTK4FKMM0AM9APGM; Arch 01MA588S9T6409XAKREVD4ZM86; HOST "
        "01MA5829MFGB3EDPASSHN1N8DT). If a picker ever stores what the person cannot see "
        "on that page, this is read again",
    ),
    "personality_profiles": _in_full(),
    "personalization_contexts": ExportDisposition(
        exported=True,
        json_keys=(("context", ("Standing Priorities", "User Context")),),
        note="context is what Piper is told about the person. The one writer seeds the same "
        "neutral default for every account, under these two keys (Lead "
        "01MA59BB2SEBA4515JB6EMKYKY; Arch 01MA59S1HBYBZTY8TNP13C2337; HOST "
        "01MA59EQGC404CKE90175BHH03). The README says it is a general starting description "
        "and not something the person told Piper, while the stored value is that default "
        "(CXO 01MA59QPYG73KACHRAVWX24BD7)",
    ),
    "learned_patterns": ExportDisposition(
        exported=True,
        about_person=True,
        json_keys=(("pattern_data", ("action_type", "context", "timestamp")),),
        note="encrypted at rest. pattern_data exports only the three keys the chat writer "
        "stores. context exports whole, one level down: it has one writer and two keys, the "
        "intent label and the first 100 characters of the person's own message. A new "
        "writer of context, or set_user_context gaining a caller, is a re-read. A Slack "
        "attention pattern names the Slack person who triggered it; its keys are not in "
        "the list, so it stays out whole (Lead 01MA59G4YHKDW5Q2RS1DF8JM5M; Arch "
        "01MA59S1HBYBZTY8TNP13C2337; HOST 01MA5A78E4FQNAYSTD9575KTHG)",
    ),
    "learning_settings": _in_full(),
    "user_trust_profiles": ExportDisposition(
        exported=True,
        about_person=True,
        note="recent_events and stage_history are Piper's own notes on how conversations "
        "went, in fixed sentences and signal names; they export as stored (CXO "
        "01MA59QPYG73KACHRAVWX24BD7). Re-read if anything ever stores matched text in an "
        "event's context or a stage's reason",
    ),
    "user_grants": _in_full(
        note="evidence rests on the checked_evidence guard, which bounds what can ever be "
        "stored. If that guard is loosened, re-read",
    ),
    "account_spend": _in_full(),
    "account_spend_split": _in_full(),
    "people": _out(
        OPERATOR_RECORD,
        "the operator's invitation list: the operator's note about the person and a hash "
        "of an invite code",
    ),
    # --- identity, auth and Slack linking ---
    "password_reset_tokens": _out(SESSION_RECORD, "reset codes act as the account"),
    "slack_link_codes": _out(SESSION_RECORD, "link codes act as the account"),
    "slack_link_attempts": _out(SESSION_RECORD, "a rate-limit ledger of link attempts"),
    "slack_identities": _in_full(
        "the person's own linked Slack ids. Its columns are an id, the owner, the Slack "
        "user and team ids and the link time: no workspace or bot token is in this table"
    ),
    "mcp_oauth_codes": _out(SESSION_RECORD, "sign-in codes for connected assistants"),
    "mcp_oauth_refresh_tokens": _out(SESSION_RECORD, "sign-in tokens for connected assistants"),
    "mcp_access_tokens": _out(SESSION_RECORD, "sign-in tokens for connected assistants"),
    "token_blacklist": _out(SESSION_RECORD, "ended sessions, kept so they stay ended"),
    "audit_logs": ExportDisposition(
        exported=True,
        about_person=True,
        drop=(
            ("details", INTERNAL),
            ("old_value", CREDENTIAL),
            ("new_value", CREDENTIAL),
        ),
        note="rows are keyed by who acted. old_value and new_value are written only by the "
        "key deleted and key rotated events, and hold the stored reference name of a key, "
        "the value the keys table also drops (Arch 01MA59T1W7CC1GSQZ5CK20AWJK; HOST "
        "01MA5A7EM1R8ME5W0JWCVQ0QC3). HOST, 2026-12-18 (01MA4V2W6V): details is left "
        "out of the first delivery and the README says so. A later delivery may export it "
        "by a list of kept keys per event, written from a read of each writer, and never "
        "by a list of dropped keys",
    ),
    "ethics_audit_log": ExportDisposition(
        exported=True,
        about_person=True,
        note="delivery reach for this table is under review (issue 2710)",
    ),
    "user_api_keys": ExportDisposition(
        exported=True,
        drop=(
            ("key_reference", CREDENTIAL),
            ("encrypted_secret", CREDENTIAL),
            ("previous_key_reference", CREDENTIAL),
            ("created_by", NAMES_SOMEONE_ELSE),
        ),
        note="which providers have a key and when; never the key",
    ),
    "secure_credentials": _out(CREDENTIAL, "stored keys and connected-app grants, encrypted"),
    "invite_tokens": _out(
        OPERATOR_RECORD, "an invite code creates an account and is not part of one"
    ),
    "owner_setup_marker": _out(
        OPERATOR_RECORD, "the record that this copy of Piper was set up, not account data"
    ),
    "users": ExportDisposition(
        exported=True,
        rows=ROWS_SCOPE,
        drop=(("password_hash", CREDENTIAL),),
        json_keys=(
            (
                "preferences",
                (
                    "inference_verification_meta",
                    "timezone",
                    "upm",
                    "verified_inferences",
                    "working_mode",
                ),
            ),
        ),
        note="the account row without its password hash. preferences is written by merge "
        "and exports five of the person's own settings (Lead 01MA59P6C6BHHYDSQAZ08JC0V7; "
        "Arch 01MA59S1HBYBZTY8TNP13C2337; HOST 01MA5A78E4FQNAYSTD9575KTHG). upm, the "
        "preference manager's map, exports whole: that manager writes only this person's "
        "preferences, so an inner key nobody has read is still theirs (Arch "
        "01MA5AX6ANM6T00N16CJ6F57D7). Condition: the key-name count also counts the inner "
        "key names under upm, and an inner key nobody has read brings a two-level list "
        "before delivery. Re-read if any of the nine uncalled setters gains a caller. "
        "The MCP connect flag (its key is named in services/mcp/server/allowlist.py, its "
        "one home) is an operator's access decision about the account, not the "
        "person's setting (HOST). The questionnaire keys and anything else wait for a "
        "count of key names",
    ),
}

# Columns never exported from any table, whatever its disposition says. The column census
# fails if an exported table has one of these and does not drop it.
ALWAYS_EXCLUDED_COLUMNS = frozenset(
    {
        "code",
        "code_challenge",
        "code_hash",
        "encrypted_secret",
        "encrypted_value",
        "invite_code_masked",
        "invite_code_sha256",
        "key_reference",
        "password_hash",
        "previous_key_reference",
        "token",
        "token_hash",
    }
)

# A column of an exported table whose NAME reads like a secret must be dropped, or be
# listed here with why it is not one.
SECRET_SHAPED_NAME_PARTS = ("password", "secret", "token", "credential", "hash", "_key")
NOT_A_SECRET: Dict[Tuple[str, str], str] = {
    ("account_spend", "period_key"): "a date label for the counting period",
    ("account_spend_split", "period_key"): "a date label for the counting period",
}


# Arch's condition A with HOST (2026-12-18): no JSON column is exported on trust. Every
# JSON column of an exported table is one of: named in its disposition's ``json_keys`` (a
# list of kept keys), dropped, listed in ``FREE_JSON_READ`` (its writers were read: who
# read them and when), listed in ``JSON_NEVER_WRITTEN``, or listed here. A column listed
# here is NOT exported. Reading its writers moves it to ``FREE_JSON_READ`` or to a
# ``json_keys`` list. The census fails on a JSON column that is in none of the five.
JSON_NOT_YET_READ: Dict[str, Tuple[str, ...]] = {
    # Stays out of the first delivery, with the README saying so (HOST, 2026-12-18; Arch
    # 01MAMXHGMTZ71HF9ARK4NDV3NJ: outside step 2's close).
    "ethics_audit_log": ("details",),
}

# Issue 2159 step 2 (counts read 2026-12-24; Arch 01MAMXHGMTZ71HF9ARK4NDV3NJ, HOST
# 01MAMXTY4CSBT7KJ42C0ZZS91K). Each column below is stored by code on main from a field
# nothing fills, and the counts read found only the empty value in it (or no rows at all).
# So it is internal, never written, and NOT exported: dropping a column that is empty in
# every row loses the person nothing. "Nothing fills it" is a fact about today's code, so
# it is pinned, in two layers (Arch 01MAMY9XGWXSFW1BR6T09NXBMX):
# ``tests/unit/services/account_data/test_never_written_columns_pin_2159.py`` freezes every
# site that stores one of these columns, and every feeder that could put a value in one.
# The day a feeder appears the pin fails, and that is the day the column gets its read:
# it leaves this map for ``FREE_JSON_READ``, a ``json_keys`` list or a drop with a reason.
JSON_NEVER_WRITTEN: Dict[str, Tuple[str, ...]] = {
    # Free-form objects with no feeder.
    "todo_items": ("list_metadata", "external_refs"),
    "lists": ("metadata",),
    # No caller passes a capability profile.
    "connector_bindings": ("capability_profile",),
    # The route never passes conversation_context or tags; categories and tags are also
    # set by an update nothing calls.
    "feedback": ("conversation_context", "categories", "tags"),
    # Tables with no rows: an empty table holds only the empty value.
    "conversation_links": ("additional_types",),
    "knowledge_edges": ("node_metadata",),
    # Encrypted, at the empty length in every row. The one turn save that could carry
    # entities is never passed any; references and context_used have no feeder at all.
    # context_used could carry retrieved context once written, and sharing is live for
    # lists and projects, so it is never exported unread (Arch).
    "conversation_turns": ("entities", "references", "context_used"),
    # The only append is the standup manager's add_turn, which nothing outside tests calls
    # (trace: Lead 01MAN5J5G1RMAZ5KA4F9Y6BCWS).
    "standup_conversations": ("turns",),
    # Its one writer is reachable only through session hooks nothing calls. Pinned on
    # record_conversation_end gaining a caller outside services/memory/ (Arch).
    "conversational_memory_entries": ("entities_mentioned",),
}

# (table, column) -> who read every writer of the column, and the date. Empty until the
# reads are done.
FREE_JSON_READ: Dict[Tuple[str, str], str] = {
    # Arch's rule for a column nothing on main writes (2026-12-18, 01MA50EDZX4H98F5KZDQTCQA75):
    # "nothing writes it" is a fact about today's code, not about the rows, so it is never
    # a reason to drop a column as internal. A list of the person's own words or their own
    # ids exports (an empty list costs nothing, an old value is theirs). A free-form object
    # or an encrypted column with no writer stays not yet read until a counts read says
    # whether any row holds a value.
    ("todo_items", "tags"): (
        "Lead read every writer 2026-12-18 (01MA501QAXY3K4NAH685RG1SMW): none on main; "
        "a list of the person's own words"
    ),
    ("todo_items", "related_todos"): (
        "Lead read every writer 2026-12-18 (01MA501QAXY3K4NAH685RG1SMW): none on main; "
        "a list of the person's own to-do ids"
    ),
    ("standup_conversations", "preferences"): (
        "Lead read the one writer 2026-12-18 (01MA56JBG4E09ZXGECN9T8JTD0; Arch "
        "01MA56TSCEYMMWSSN2KQR36V86): two labels set by code from the person's choice, "
        "focus and length"
    ),
    ("standup_conversations", "partial_capture"): (
        "Lead read the writers 2026-12-18 (01MA56JBG4E09ZXGECN9T8JTD0; Arch "
        "01MA56TSCEYMMWSSN2KQR36V86): the lines the person typed for yesterday, today and "
        "blockers"
    ),
    ("standup_conversations", "standup_versions"): (
        "Lead read the one writer 2026-12-18 (01MA56JBG4E09ZXGECN9T8JTD0; Arch "
        "01MA56TSCEYMMWSSN2KQR36V86; HOST 01MA56KTWZQH6XG5YDJ65QTJTF): earlier drafts of "
        "the person's standup, the same content as current_standup. HOST wants the read "
        "of what the generator puts in a draft before delivery"
    ),
    # Arch's correction of the 12-18 line that tied topics to entities
    # (01MAMXHGMTZ71HF9ARK4NDV3NJ): every turn save merges intent labels into it, so it has
    # a live writer and holds code-chosen labels today.
    ("conversations", "topics"): (
        "Arch read the writer 2026-12-24 (01MAMXHGMTZ71HF9ARK4NDV3NJ): up to five lowercased "
        "intent labels, plus any entity strings from the person's own turns. Re-read if "
        "conversation_turns.entities gains a writer"
    ),
    ("lists", "tags"): (
        "Lead read every writer 2026-12-18 (01MA595D7N91D67CQWKPEA9QMN; Arch "
        "01MA59S1HBYBZTY8TNP13C2337): none on main; a list of the person's own words"
    ),
    ("lists", "project_ids"): (
        "Lead read every writer 2026-12-18 (01MA595D7N91D67CQWKPEA9QMN; Arch "
        "01MA59S1HBYBZTY8TNP13C2337): none on main; a list of the person's own project ids"
    ),
    ("user_grants", "evidence"): (
        "Lead read the writers 2026-12-18 (01MA59BB2SEBA4515JB6EMKYKY; Arch "
        "01MA59S1HBYBZTY8TNP13C2337; HOST 01MA59EQGC404CKE90175BHH03): rests on the "
        "checked_evidence guard, which bounds what can be stored. If the guard is "
        "loosened, re-read"
    ),
    ("user_trust_profiles", "recent_events"): (
        "Lead read the writers 2026-12-18 (01MA59BB2SEBA4515JB6EMKYKY; Arch "
        "01MA59S1HBYBZTY8TNP13C2337): fixed sentences and joined signal names, no matched "
        "text. Re-read if matched text is ever stored in an event's context"
    ),
    ("user_trust_profiles", "stage_history"): (
        "Lead read the writers 2026-12-18 (01MA59BB2SEBA4515JB6EMKYKY; Arch "
        "01MA59S1HBYBZTY8TNP13C2337): stage names, times and fixed reasons. Re-read if "
        "matched text is ever stored in a reason"
    ),
    ("knowledge_nodes", "properties"): (
        "Lead read the writers 2026-12-18 (01MA59Q6CWVZ9C5H0T9GNHRZQR; Arch "
        "01MA59T1W7CC1GSQZ5CK20AWJK; HOST 01MA5A7EM1R8ME5W0JWCVQ0QC3): the object the "
        "signed-in person sent to the node route (removed since, issue 2712); their own data"
    ),
    ("knowledge_edges", "properties"): (
        "Lead read the writers 2026-12-18 (01MA59Q6CWVZ9C5H0T9GNHRZQR; Arch "
        "01MA59T1W7CC1GSQZ5CK20AWJK; HOST 01MA5A7EM1R8ME5W0JWCVQ0QC3): the object the "
        "signed-in person sent to the edge route (removed since, issue 2712); their own data"
    ),
    ("insights", "connected_insights"): (
        "Lead read the one writer path 2026-12-18 (01MA504TFQEWEXXTN2HJ7BD6TQ): never "
        "set; a list of the person's own insight ids"
    ),
    # Re-read trigger (HOST 01MA51P1B9P0NZDY4YG60FZ0XE): the two readings below hold only
    # while no code in services/ or web/ calls the compost-bin hooks. One shared bin files
    # every object's lessons under one account per run (issue 2706); if a hook is wired
    # before that is fixed, an exported insight could be another person's.
    # Arch, 2026-12-18 (01MA541KWM4R2WJ0B2W0XBGED5): sharing is live for lists and projects
    # (Lead 01MA53KTZAYP0CA3VZBRR78D4W); not relevant while a lesson carries no object
    # text; re-read if the extractor ever copies object text or the bin hooks are wired
    # (2706).
    # HOST, 2026-12-18 (01MA54EKE8ZV4T4E8E27D5VPFE): valid while no code calls the two bin
    # hooks; sharing is live for lists and projects and is not what this rests on.
    ("insights", "learning"): (
        "Lead read the extractor and the scheduler's input 2026-12-18 "
        "(01MA510PTKYFB0K7DYQ1M72VH5; Arch 01MA51M4SWNBGMJDSP66GGQPCD): a fixed sentence, "
        "numbers, tags from type and category, and object ids; issue 2706 is the re-read "
        "trigger. Valid while no code calls the two bin hooks; sharing is live for lists and "
        "projects and is not what this rests on"
    ),
    ("insights", "context_tags"): (
        "Lead read the extractor 2026-12-18 (01MA510PTKYFB0K7DYQ1M72VH5; Arch "
        "01MA51M4SWNBGMJDSP66GGQPCD): the object's type and category, lowercased; issue "
        "2706 is the re-read trigger"
    ),
}

# Columns that record who ACTED, on a table the erase plan reaches only through a parent
# (Arch, 2026-12-18, 01MA4WRDCZ). They are owner-named to the erase inventory, but they
# are not ownership: the row is the person's through its parent, so the rows export by
# scope and the column is dropped.
ACTOR_COLUMNS = frozenset(
    {("conversation_links", "created_by"), ("project_repository_links", "linked_by")}
)

# A bare session id is an internal pointer and is never exported (Arch, 2026-12-18).
NEVER_EXPORTED_COLUMN_NAMES = frozenset({"session_id"})


def excluded_columns(table: str) -> Dict[str, str]:
    """Every column of an exported ``table`` that is not exported, with its reason kind:
    the disposition's drops, its JSON columns not yet read or never written, and a bare
    session id."""
    out = {name: kind for name, kind in EXPORT[table].drop}
    for name in JSON_NOT_YET_READ.get(table, ()):
        out.setdefault(name, NOT_YET_READ)
    for name in JSON_NEVER_WRITTEN.get(table, ()):
        out.setdefault(name, NEVER_WRITTEN)
    for name in NEVER_EXPORTED_COLUMN_NAMES:
        out.setdefault(name, INTERNAL)
    return out


def export_tables() -> List[str]:
    return [table for table in plan_tables() if EXPORT[table].exported]


def without_export_disposition() -> List[str]:
    """Plan tables with no disposition, and dispositions for tables not in the plan."""
    planned = set(plan_tables())
    return sorted(planned ^ set(EXPORT))
