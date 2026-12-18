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
    Step("artifacts", _own("owner_id"), why="no FK to users"),
    Step("ethics_audit_log", _own("user_id"), why="no FK to users; per-user boundary decisions"),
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
        "documents", _own("owner_id"), why="owner FK has no ondelete; ChromaDB chunks cleared first"
    ),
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
