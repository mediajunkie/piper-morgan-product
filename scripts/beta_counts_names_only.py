"""Names-only counts on beta for HOST's custody record. Read-only: it selects counts, never a value.

Concept: docs/internal/operations/encryption-backfills.md

HOST asked (01M9K25Q6X, 12-11) for one command xian runs on beta instead of hand-typed database
commands. Every line it prints is a name and a number. It writes nothing and prints no value: the
one value it selects, each upload's stored path, is used only to open the file and is never printed.
On any error it prints the error's class only (a message can echo a value), like the 2621 backfill.

    fly ssh console -a piper-morgan -C "python -m scripts.beta_counts_names_only"

Counts:
- ``repositories.deactivated``: rows with ``is_active = false`` (2619: these are rows someone once
  asked the API to delete; since 2619 nothing writes that flag).
- ``work_items.rows`` and ``work_items.naming_a_project``: the closed work-items table (12-09).
- ``secure_credentials.uuid_not_a_current_user``: credential rows whose name holds a UUID that
  is no row in ``users`` (a row left by an erased account would read here; Arch, 12-11).
- ``secure_credentials.no_uuid_in_name``: rows whose name holds no UUID at all (a shared or
  system credential). Per-person names are ``<account id>_<provider>_api_key``. Until 12-11 the two
  were one line, ``without_an_account_id``.
- ``secure_credentials.name``: the names of the rows in those two counts, reduced to their kind
  (HOST, 12-11): every UUID reads ``<uuid>``; of the other parts, only known provider and generic
  words print (``KNOWN_WORDS``); a run of digits reads ``<number>`` and anything else ``<other>``,
  so a username or an email address never prints. Identical lines print once with their number.
  The name is the row's label, never its value: no other column is selected. At most 25 lines.
- ``<table>.<column>.holding_markup`` (HOST and Exec, 12-12, after issue 2632 closed): for each
  stored name, title or description a page shows, how many rows hold something a browser could
  read as markup: a tag opening (``<`` then a letter, ``/`` or ``!``), a handler (a word starting
  ``on``, then ``=``), or ``javascript:``. A bare ``<`` or ``&`` does not count ("a < b"). A count
  above 0 is a lead, not proof of misuse. The counts cover every row ever stored, not a window.
  No value, row id or owner is selected. Standup text is not counted: it is encrypted at rest,
  and a count would mean decrypting it.
- ``mcp_oauth_clients.client_name.holding_hidden_character`` (HOST, 12-12, issue 2642): how many
  registered apps have a name holding a control or formatting character (a right-to-left
  override, a zero-width character, a soft hyphen, a newline). Registration refuses those since
  2642; this counts names stored before. The one column is selected and each name is tested in
  this process by the function registration itself uses, so the count and the refusal cannot
  disagree. No name is printed or kept past the loop. Every row ever stored, not a window.

- ``uploaded_files.rows``, ``artifacts.rows`` and ``artifacts.owner_not_a_user`` (Exec, 12-25,
  issues 2813 and 2814): how many uploads and saved outputs there are, and how many saved
  outputs have an owner that is no row in ``users``. Migration c2813docrec adds one document
  record per upload and one per saved output whose owner is a user, and logs those numbers;
  these three, taken before the snapshot, are what its log is read against. A table and a
  number; no id, owner, name or path is selected.
- ``documents.by_kind`` (Arch and HOST, 12-25): the document records grouped by their kind,
  for the exact check once the migration is served (``uploaded`` equals ``uploaded_files.rows``;
  ``generated`` equals ``artifacts.rows`` less ``artifacts.owner_not_a_user``). The kind is the
  one column value selected: a fixed list of labels code writes (``DOCUMENT_KINDS``), never a
  person's word. Each known kind prints with its number; a label outside the list is counted
  on one ``<other>`` line and never printed; rows with no kind read ``no_value``. Before the
  migration the column does not exist and the line reads ``column absent``, which is not a 0.
- ``account_spend_split.rows`` (HOST, 12-12, issue 2651): how many rows the split of the spend
  count holds. An account keeps the rows of its last day of use only (earlier days go when it
  next spends), one row per provider and model, so this can exceed ``users.rows``. The table
  and a number; no provider, model, amount or owner is selected.

The export counts (issue 2159 step 2; Exec, 12-23, so xian runs one line and not twenty). The
export leaves a JSON column out until a count from beta says what its rows hold:
- ``<table>.rows`` and ``<table>.<column>.set``: how many rows the table has, and how many hold
  something in the column other than null and the empty value (``EXPORT_SET_FIELDS`` names the
  empty value of each). A number only.
- ``<table>.<column>.kind_and_length``: for an encrypted JSON column, how many rows hold each
  JSON kind in each length bucket (``0``, ``1-9``, ``10-99``, ``100-999``, ``1000+`` characters
  as stored). An encrypted value is stored as one JSON string, so anything that is not a string
  was stored before encryption. The kind is one of six fixed JSON words. The length is bucketed
  in the query (HOST, 12-23: an exact length can single out a row), so no exact length, value,
  row id or owner reaches this process.
- ``<table>.<column>.at_the_length_of_an_encrypted_empty_value`` (HOST and Arch, 12-23): for the
  same five columns, how many rows hold a stored string of the one length an encrypted empty
  list or empty object has. The buckets cannot say this: that length sits inside one of them
  with short real content. The length is worked out from the encryption scheme in code and a
  test pins it against what the column type produces; it is never printed. The scheme is
  AES-GCM, so the stored length follows the content's length, in steps of three bytes. That
  means the count is "empty or equally short": any other JSON value of one or two characters
  (an empty string, a number from -9 to 99) is stored at the same length and is counted too.
  What the export does with these columns stays Arch's decision. A number only.
- ``<table>.<column>.key``: which key names the column's objects hold, with the number of rows.
  A key name can hold a person's word, so one prints as itself only if code names it: it is in
  the export's own list of kept keys for that column (``services/account_data``), or, for the
  inner keys under ``users.preferences.upm``, it is one of the preference manager's key
  constants. Every other key name is counted on one ``<other>`` line with how many distinct
  names it stands for, and is never printed. Key names only: no value is selected. The sets
  hold 10 names (``connector_configs.config``), 2 (``personalization_contexts.context``), 5
  (``users.preferences``), 13 (``users.preferences.upm``) and 2 (``knowledge_nodes.node_metadata``,
  read last: ingested content can name keys there). A test pins those sizes.

The personality settings counts (issues 1735, 2905 and 2909; Arch and HOST, 12-30):
- ``users.preferences.upm.personality_dimension_key.present``: how many accounts hold at least
  one of the four keys the preference suggestion's "Apply" wrote, and that code also wrote on
  its own until issue 2909. The four names are fixed in this file and are what code writes
  (``personality_`` then each ``PreferenceDimension`` value). The two kinds of write share the
  name, so this counts both and cannot tell them apart. A number only.
- ``users.preferences.communication_style.other_than_detailed``: how many accounts hold a
  top-level ``communication_style`` that is not the one word onboarding writes (``detailed``).
  A stored null counts as "not the default". The comparison is made inside the database
  against that one fixed word; the stored style is not selected. A number only.
  Beta has few accounts, so either number, when small, points at a person: the results go by
  private mail only (HOST's counts rule), never onto an issue, a log or a commit.

The 2580 group D count (Exec and HOST, 12-23; Lead's statement of 12-18, custody-passed then):
- ``conversation_turns.intent_action.<action>.last_30_days``: for each of fifteen action names
  the chat module's group D code answers to, how many turns in the last 30 days carried that
  action. The names are a fixed list in this file (``GROUP_D_ACTIONS``), compared with the
  turn's stored intent label, which code writes; nothing a person typed is selected or
  printed. Seven of the numbers decide whether that code is moved or deleted; the other eight
  are for the record.

Every transaction on the script's connection is read-only (HOST, 12-23): the server refuses a
write, whatever the query text.

Each count stands alone: an error prints ``<name>: error <class>`` and the rest still run.
"""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import create_async_engine

from services.database.session_factory import _get_database_url
from services.security.encrypted_types import MARKER
from services.security.field_encryption import _NONCE_LEN

UUID_SQL = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
NO_CURRENT_USER = (
    "NOT EXISTS (SELECT 1 FROM users u WHERE strpos(lower(c.name), lower(u.id::text)) > 0)"
)
# The names behind the two credential counts. One column, the label; never a value.
CREDENTIAL_NAMES = f"SELECT c.name FROM secure_credentials c WHERE {NO_CURRENT_USER}"
MAX_NAME_LINES = 25

_UUID = re.compile(UUID_SQL, re.IGNORECASE)
# HOST, 12-11: a name shows its kind and never a username. Only these words are printed as they
# are: the provider words the code builds names from, and the generic ones around them. Any other
# part of a name prints as a placeholder for what it looks like.
KNOWN_WORDS = frozenset(
    "access anthropic api app bot calendar cli client fly gemini github google id installation "
    "key mcp mux notion oauth openai perplexity platform refresh secret session shared slack "
    "system token webhook".split()
)


def masked_name(name: str) -> str:
    """A credential row's label reduced to its kind: known words kept, everything else replaced.

    Each UUID reads ``<uuid>``. The rest is split on ``_``: a known word stays, a run of digits
    reads ``<number>``, anything else reads ``<other>``. Repeats of one placeholder collapse, so a
    username or an email address, however many parts it has, prints as a single ``<other>``.
    """
    parts: list[str] = []
    for token in _UUID.sub("\x00", str(name)).split("_"):
        for piece in re.split("(\x00)", token):
            if piece == "":
                continue
            if piece == "\x00":
                shown = "<uuid>"
            elif piece.lower() in KNOWN_WORDS:
                shown = piece.lower()
            elif piece.isdigit():
                shown = "<number>"
            else:
                shown = "<other>"
            if not (shown.startswith("<") and parts and parts[-1] == shown):
                parts.append(shown)
    return "_".join(parts)


def masked_name_lines(names: list[str]) -> list[str]:
    """One line per distinct masked name with its number, sorted; capped, with the remainder said."""
    counts: dict[str, int] = {}
    for name in names:
        key = masked_name(str(name))
        counts[key] = counts.get(key, 0) + 1
    lines = [f"secure_credentials.name: {k} x{n}" for k, n in sorted(counts.items())]
    if len(lines) > MAX_NAME_LINES:
        rest = len(lines) - MAX_NAME_LINES
        lines = lines[:MAX_NAME_LINES] + [f"secure_credentials.name: ...and {rest} more"]
    return lines


QUERIES = [
    ("repositories.deactivated", "SELECT count(*) FROM repositories WHERE is_active = false"),
    ("work_items.rows", "SELECT count(*) FROM work_items"),
    (
        "work_items.naming_a_project",
        "SELECT count(*) FROM work_items WHERE project_id IS NOT NULL AND project_id <> ''",
    ),
    (
        "secure_credentials.uuid_not_a_current_user",
        f"SELECT count(*) FROM secure_credentials c WHERE c.name ~* '{UUID_SQL}' AND {NO_CURRENT_USER}",
    ),
    (
        "secure_credentials.no_uuid_in_name",
        f"SELECT count(*) FROM secure_credentials c WHERE c.name !~* '{UUID_SQL}'",
    ),
    (
        "feedback.conversation_context_not_empty",
        "SELECT count(*) FROM feedback WHERE conversation_context IS NOT NULL "
        "AND conversation_context::text NOT IN ('{}', 'null')",
    ),
    # HOST, 12-24 (issue 2553, the documents census): the number of index anchor rows, and
    # nothing about any of them. It says whether the pre-12-12 rows' backfill is real work.
    ("documents.rows", "SELECT count(*) FROM documents"),
    # Exec, Arch and HOST, 12-25 (issues 2813 and 2814): the three numbers migration
    # c2813docrec's backfill is read against, taken before the snapshot. It adds one record
    # per upload and one per saved output whose owner is a user; the third count is the saved
    # outputs it skips, by the migration's own condition. Numbers only: no id, owner, name or
    # path is selected. (``uploaded_files.encrypted`` and ``.plain`` below count only uploads
    # that have a stored path.)
    ("uploaded_files.rows", "SELECT count(*) FROM uploaded_files"),
    ("artifacts.rows", "SELECT count(*) FROM artifacts"),
    (
        "artifacts.owner_not_a_user",
        "SELECT count(*) FROM artifacts a WHERE NOT EXISTS "
        "(SELECT 1 FROM users u WHERE u.id::text = a.owner_id)",
    ),
    ("account_spend_split.rows", "SELECT count(*) FROM account_spend_split"),
    # HOST, 12-13: the number of accounts, to read the split's row count against.
    ("users.rows", "SELECT count(*) FROM users"),
    # Arch and HOST, 12-13: two numbers on the split that can be read against a rule. An account
    # keeps one day's rows, so the first is expected to read 0, with one exception: a turn that
    # began before midnight and settled after the account's first spend of the new day leaves
    # that account two days until it next spends. The second is at most users.rows.
    (
        "account_spend_split.accounts_holding_more_than_one_day",
        "SELECT count(*) FROM (SELECT user_id FROM account_spend_split GROUP BY user_id "
        "HAVING count(DISTINCT period_key) > 1) s",
    ),
    (
        "account_spend_split.distinct_accounts",
        "SELECT count(*) FROM (SELECT DISTINCT user_id FROM account_spend_split) s",
    ),
    # Issue 2643 (HOST, 12-12): numbers only, to compare with the prune job's dry-run count.
    ("mcp_oauth_clients.rows", "SELECT count(*) FROM mcp_oauth_clients"),
    (
        "mcp_oauth_clients.never_connected",
        "SELECT count(*) FROM mcp_oauth_clients c WHERE NOT EXISTS "
        "(SELECT 1 FROM mcp_oauth_codes k WHERE k.client_id = c.client_id) AND NOT EXISTS "
        "(SELECT 1 FROM mcp_oauth_refresh_tokens t WHERE t.client_id = c.client_id)",
    ),
    (
        "mcp_oauth_clients.never_connected_older_than_2_days",
        "SELECT count(*) FROM mcp_oauth_clients c WHERE NOT EXISTS "
        "(SELECT 1 FROM mcp_oauth_codes k WHERE k.client_id = c.client_id) AND NOT EXISTS "
        "(SELECT 1 FROM mcp_oauth_refresh_tokens t WHERE t.client_id = c.client_id) "
        "AND c.created_at < now() - interval '2 days'",
    ),
    # HOST, 12-13: /privacy says the safety-check record is deleted after 90 days. A number that
    # stays large the day after the daily cleanup means the cleanup is not running.
    (
        "ethics_audit_log.older_than_90_days",
        "SELECT count(*) FROM ethics_audit_log WHERE timestamp < now() - interval '90 days'",
    ),
]
# HOST, 12-13: the age in whole days of a table's oldest row, a number only ("none" when the
# table is empty). It says whether 90 days have passed on this database at all.
OLDEST_ROW_AGES = [
    (
        "ethics_audit_log.oldest_row_age_days",
        "SELECT floor(extract(epoch FROM now() - min(timestamp)) / 86400)::int FROM ethics_audit_log",
    ),
]
# HOST, 12-12: the narrow match. Postgres regular expression, case-insensitive (``~*``);
# ``\m`` is the start of a word, so "decision = yes" and "option=1" do not count.
MARKUP_SQL = r"(<[a-z/!]|\mon[a-z]+\s*=|javascript\s*:)"
# (table, column): the stored text that issues 2632 and 2636 made pages show as text.
MARKUP_FIELDS = [
    ("lists", "name"),
    ("lists", "description"),
    ("projects", "name"),
    ("projects", "description"),
    ("items", "text"),  # to-do titles and list item text
    ("todo_items", "description"),
    ("mcp_oauth_clients", "client_name"),
    ("project_integrations", "name"),
    ("repositories", "full_name"),
    ("repositories", "display_name"),
    ("repositories", "description"),
]
QUERIES += [
    (
        f"{table}.{column}.holding_markup",
        f"SELECT count(*) FROM {table} WHERE {column} ~* '{MARKUP_SQL}'",
    )
    for table, column in MARKUP_FIELDS
]
# --- Issue 2580, group D: was any of this code's actions used in the last 30 days? -------------
# A turn's intent label is ``<category>:<action>`` or the action alone; the action is compared.
GROUP_D_ACTIONS = [
    "analyze_repository",
    "analyze_commits",
    "analyze_code",
    "analyze_data",
    "evaluate_metrics",
    "generate_report",
    "create_report",
    "generate_content",
    "create_content",
    "strategic_planning",
    "create_plan",
    "prioritize",
    "set_priorities",
    "learn_pattern",
    "detect_pattern",
]
_TURN_ACTION = (
    "CASE WHEN position(':' IN intent) > 0 THEN split_part(intent, ':', 2) ELSE intent END"
)
QUERIES += [
    (
        f"conversation_turns.intent_action.{action}.last_30_days",
        "SELECT count(*) FROM conversation_turns WHERE created_at >= now() - interval "
        f"'30 days' AND ({_TURN_ACTION}) = '{action}'",
    )
    for action in GROUP_D_ACTIONS
]

# --- Issue 2159, export step 2: what the JSON columns the export leaves out hold on beta ---------
# Exec, 12-23 (01MAHKJ2X9WFHMAHRNJBXJACTA): the lines of the hand-run card, as counts here.
EXPORT_ROW_TABLES = [
    "todo_items",
    "insights",
    "feedback",
    "connector_bindings",
    "lists",
    "conversation_links",
    "knowledge_nodes",
    "knowledge_edges",
]
_OBJECT = ("{}", "null")
_LIST = ("[]", "null")
_EITHER = ("[]", "{}", "null")
# (table, column, the values that count as empty). feedback.conversation_context has its own
# line above (2622). A JSON column is cast to jsonb so one comparison serves both column types.
EXPORT_SET_FIELDS = [
    ("todo_items", "external_refs", _OBJECT),
    ("todo_items", "list_metadata", _OBJECT),
    ("todo_items", "tags", _LIST),
    ("todo_items", "related_todos", _LIST),
    ("lists", "shared_with", _EITHER),
    ("lists", "metadata", _OBJECT),
    ("projects", "shared_with", _EITHER),
    ("feedback", "categories", _EITHER),
    ("feedback", "tags", _EITHER),
    ("connector_bindings", "capability_profile", _OBJECT),
    ("conversation_links", "additional_types", _LIST),
    ("knowledge_edges", "node_metadata", _OBJECT),
]


def _set_sql(table: str, column: str, empties: tuple[str, ...]) -> str:
    listed = ", ".join(f"'{e}'::jsonb" for e in empties)
    return (
        f'SELECT count(*) FROM {table} WHERE "{column}" IS NOT NULL '
        f'AND "{column}"::jsonb NOT IN ({listed})'
    )


QUERIES += [(f"{table}.rows", f"SELECT count(*) FROM {table}") for table in EXPORT_ROW_TABLES]
QUERIES += [
    (f"{table}.{column}.set", _set_sql(table, column, empties))
    for table, column, empties in EXPORT_SET_FIELDS
]

# Encrypted JSON columns: the kind and the length of what is stored, never the value.
KIND_AND_LENGTH_FIELDS = [
    ("conversation_turns", "entities"),
    ("conversation_turns", "references"),
    ("conversation_turns", "context_used"),
    ("conversation_turns", "metadata"),
    ("standup_conversations", "turns"),
]
JSON_KINDS = frozenset({"object", "array", "string", "number", "boolean", "null"})
# The stored length of an encrypted empty list or object, from the scheme and not from data:
# the marker, then base64 of the nonce, the two characters and AES-GCM's 16-byte tag. A value
# of one character is stored at the same length (base64 moves in steps of three bytes).
_GCM_TAG_LEN = 16
ENCRYPTED_EMPTY_VALUE_LENGTH = len(MARKER) + 4 * -(-(_NONCE_LEN + 2 + _GCM_TAG_LEN) // 3)
QUERIES += [
    (
        f"{table}.{column}.at_the_length_of_an_encrypted_empty_value",
        f"SELECT count(*) FROM {table} WHERE jsonb_typeof(\"{column}\"::jsonb) = 'string' "
        f"AND length(\"{column}\"::jsonb #>> '{{}}') = {ENCRYPTED_EMPTY_VALUE_LENGTH}",
    )
    for table, column in KIND_AND_LENGTH_FIELDS
]

# --- Issues 1735, 2905 and 2909: two numbers about stored personality settings -------------------
# Query text passed by Arch (01MB3QK8PYM88PDEE0FRHNV7Y8) and HOST (01MB3QXA49DNAGB0DRQ64Z1TB3) on
# 12-30. HOST's conditions: counts only (no value, id, owner or group-by is ever added here), and
# any change to this text goes back to HOST before it is built. Beta has few accounts, so a
# result of 1 points at one person: the numbers go xian to Exec to HOST by private mail only.
# The four names are what code writes: "personality_" then each ``PreferenceDimension`` value (a
# test holds the two equal). The line cannot tell a write the code made on its own from one a
# person accepted, since both use the same name; it counts both.
PERSONALITY_DIMENSION_KEYS = (
    "personality_warmth_level",
    "personality_confidence_style",
    "personality_action_orientation",
    "personality_technical_depth",
)
QUERIES += [
    (
        "users.preferences.upm.personality_dimension_key.present",
        "SELECT count(*) FROM users WHERE jsonb_typeof(preferences::jsonb -> 'upm') = 'object' "
        "AND jsonb_exists_any(preferences::jsonb -> 'upm', array["
        + ", ".join(f"'{key}'" for key in PERSONALITY_DIMENSION_KEYS)
        + "])",
    ),
    # The comparison with the one default word is made inside the database; the stored style is
    # never selected. IS DISTINCT FROM (Arch): a stored null is "not the default" and is counted.
    (
        "users.preferences.communication_style.other_than_detailed",
        "SELECT count(*) FROM users WHERE jsonb_typeof(preferences::jsonb) = 'object' "
        "AND jsonb_exists(preferences::jsonb, 'communication_style') "
        "AND preferences::jsonb ->> 'communication_style' IS DISTINCT FROM 'detailed'",
    ),
]
MAX_GROUP_LINES = 25


# HOST, 12-23 (01MAHKTP195KJJD8TV0TCGXRPA): a length prints as a bucket, never exactly, because
# one row's exact stored length can single that row out. The bucketing is done in the query, so
# an exact length never reaches this process. (lower bound in the query, words printed)
LENGTH_BUCKETS = [(0, "0"), (1, "1-9"), (10, "10-99"), (100, "100-999"), (1000, "1000+")]


def kind_and_length_sql(table: str, column: str) -> str:
    """Per group: the JSON kind, the length's bucket (its lower bound), the number of rows."""
    return (
        "SELECT kind, CASE WHEN len IS NULL THEN NULL WHEN len = 0 THEN 0 WHEN len < 10 THEN 1 "
        "WHEN len < 100 THEN 10 WHEN len < 1000 THEN 100 ELSE 1000 END, count(*) FROM "
        f'(SELECT jsonb_typeof("{column}"::jsonb) AS kind, '
        f"length(\"{column}\"::jsonb #>> '{{}}') AS len FROM {table}) s GROUP BY 1, 2"
    )


def kind_and_length_lines(name: str, rows) -> list[str]:
    """One line per kind and length bucket: a fixed kind word, a fixed bucket, a number."""
    buckets = dict(LENGTH_BUCKETS)
    shown: list[tuple[str, int, int]] = []
    for kind, lower, n in rows:
        if kind is None:
            word = "no_value"  # the column is null in these rows
        else:
            word = kind if kind in JSON_KINDS else "<other>"
        shown.append((word, -1 if lower is None else int(lower), int(n)))
    shown.sort()
    lines = [
        f"{name}: {word} x{n}"
        if lower < 0
        else f"{name}: {word} len={buckets.get(lower, '<other>')} x{n}"
        for word, lower, n in shown
    ]
    return lines or [f"{name}: none"]


# Key names: (name printed, table, the jsonb expression whose keys are counted, where the
# known key names come from). A key name is a label, not a value, but a label can be a
# person's word, so only a name code itself uses is printed (HOST's known-words rule, 12-11).
KEY_NAME_FIELDS = [
    (
        "connector_configs.config",
        "connector_configs",
        "config::jsonb",
        ("connector_configs", "config"),
    ),
    (
        "personalization_contexts.context",
        "personalization_contexts",
        "context::jsonb",
        ("personalization_contexts", "context"),
    ),
    ("users.preferences", "users", "preferences::jsonb", ("users", "preferences")),
    ("users.preferences.upm", "users", "preferences::jsonb -> 'upm'", "upm"),
    # HOST: the most at risk (ingested content can name keys), so it is read last.
    (
        "knowledge_nodes.node_metadata",
        "knowledge_nodes",
        "node_metadata::jsonb",
        ("knowledge_nodes", "node_metadata"),
    ),
]


def key_names_sql(table: str, expression: str) -> str:
    """The key names of the column's objects and the rows holding each. No value is selected."""
    return (
        f"SELECT k, count(*) FROM {table}, LATERAL jsonb_object_keys(CASE WHEN "
        f"jsonb_typeof({expression}) = 'object' THEN {expression} ELSE '{{}}'::jsonb END) "
        "AS k GROUP BY k"
    )


def known_key_names(source) -> frozenset[str]:
    """The key names code itself uses for one column: the only ones that may print.

    ``(table, column)``: the export's list of kept keys for that column. ``"upm"``: the
    preference manager's key constants (its upper-case module names holding a string).
    """
    if source == "upm":
        import services.domain.user_preference_manager as upm

        return frozenset(
            value
            for constant, value in vars(upm).items()
            if constant.isupper() and not constant.startswith("_") and isinstance(value, str)
        )
    from services.account_data.owner_inventory import EXPORT

    table, column = source
    return frozenset(key for col, keys in EXPORT[table].json_keys if col == column for key in keys)


def key_name_lines(name: str, rows, known: frozenset[str]) -> list[str]:
    """A known key name with its rows; every other name on one ``<other>`` line, never printed."""
    printed: dict[str, int] = {}
    other_rows = 0
    other_names = 0
    for key, n in rows:
        if str(key) in known:
            printed[str(key)] = printed.get(str(key), 0) + int(n)
        else:
            other_rows += int(n)
            other_names += 1
    lines = [f"{name}.key: {key} x{n}" for key, n in sorted(printed.items())]
    if len(lines) > MAX_GROUP_LINES:
        rest = len(lines) - MAX_GROUP_LINES
        lines = lines[:MAX_GROUP_LINES] + [f"{name}.key: ...and {rest} more known names"]
    if other_names:
        lines.append(f"{name}.key: <other> x{other_rows} ({other_names} distinct)")
    if not lines:
        lines.append(f"{name}.key: none")
    return lines


async def export_group_lines(conn) -> list[str]:
    """The grouped export counts, each standing alone: an error reads as its class only."""
    lines: list[str] = []
    for table, column in KIND_AND_LENGTH_FIELDS:
        name = f"{table}.{column}.kind_and_length"
        try:
            rows = (await conn.execute(text(kind_and_length_sql(table, column)))).fetchall()
            lines += kind_and_length_lines(name, rows)
        except Exception as exc:  # the class only
            lines.append(f"{name}: error {type(exc).__name__}")
            await conn.rollback()
    for name, table, expression, source in KEY_NAME_FIELDS:
        try:
            known = known_key_names(source)
            rows = (await conn.execute(text(key_names_sql(table, expression)))).fetchall()
            lines += key_name_lines(name, rows, known)
        except Exception as exc:  # the class only
            lines.append(f"{name}.key: error {type(exc).__name__}")
            await conn.rollback()
    return lines


# Arch and HOST, 12-25 (issues 2813, 2814): the document records by kind, for the exact check
# after migration c2813docrec is served. The labels are the migration's check constraint's.
DOCUMENT_KINDS = ("uploaded", "generated", "federated", "operator")
DOCUMENTS_HAS_KIND = (
    "SELECT count(*) FROM information_schema.columns WHERE table_schema = current_schema() "
    "AND table_name = 'documents' AND column_name = 'source_kind'"
)
DOCUMENTS_BY_KIND = "SELECT source_kind, count(*) FROM documents GROUP BY source_kind"
BY_KIND = "documents.by_kind"


def by_kind_lines(rows) -> list[str]:
    """Every known kind with its number (0 when no row has it); any other label counted on
    one ``<other>`` line and never printed; rows with no kind on a ``no_value`` line."""
    known = dict.fromkeys(DOCUMENT_KINDS, 0)
    other = 0
    no_value = 0
    for kind, n in rows:
        if kind is None:
            no_value += int(n)
        elif str(kind) in known:
            known[str(kind)] += int(n)
        else:
            other += int(n)
    lines = [f"{BY_KIND}: {kind} x{n}" for kind, n in known.items()]
    if no_value:
        lines.append(f"{BY_KIND}: no_value x{no_value}")
    if other:
        lines.append(f"{BY_KIND}: <other> x{other}")
    return lines


async def documents_by_kind_lines(conn) -> list[str]:
    """The by-kind lines, or ``column absent`` before the migration (not measured, never 0).
    An error reads as its class only."""
    try:
        if not (await conn.execute(text(DOCUMENTS_HAS_KIND))).scalar_one():
            return [f"{BY_KIND}: column absent"]
        return by_kind_lines((await conn.execute(text(DOCUMENTS_BY_KIND))).fetchall())
    except Exception as exc:  # the class only
        await conn.rollback()
        return [f"{BY_KIND}: error {type(exc).__name__}"]


STORAGE_PATHS = "SELECT storage_path FROM uploaded_files WHERE storage_path IS NOT NULL"
CLIENT_NAMES = "SELECT client_name FROM mcp_oauth_clients WHERE client_name IS NOT NULL"


def hidden_character_count(names) -> int:
    """How many of the names registration would now refuse for a control or format character.

    HOST, 12-12: registration's own function, so there is one rule and no second copy of it.
    Takes any iterable and keeps nothing.
    """
    from services.mcp.server.oauth_provider import _has_control_or_format_character

    return sum(1 for name in names if _has_control_or_format_character(str(name)))


async def database_counts(conn) -> dict[str, int | str]:
    out: dict[str, int | str] = {}
    for name, sql in QUERIES:
        try:
            out[name] = (await conn.execute(text(sql))).scalar_one()
        except Exception as exc:  # the class only
            out[name] = f"error {type(exc).__name__}"
            await conn.rollback()
    return out


async def oldest_row_ages(conn) -> dict[str, int | str]:
    """Each listed table's oldest row, as an age in whole days; "none" for an empty table."""
    out: dict[str, int | str] = {}
    for name, sql in OLDEST_ROW_AGES:
        try:
            age = (await conn.execute(text(sql))).scalar_one()
            out[name] = "none" if age is None else int(age)
        except Exception as exc:  # the class only
            out[name] = f"error {type(exc).__name__}"
            await conn.rollback()
    return out


def file_marker_counts(paths: list[str]) -> dict[str, int]:
    """Per stored path: starts with the marker, does not, or is missing. Paths are never printed."""
    marker = MARKER.encode("ascii")
    out = {
        "uploaded_files.encrypted": 0,
        "uploaded_files.plain": 0,
        "uploaded_files.missing_on_disk": 0,
    }
    for raw in paths:
        path = Path(raw)
        if not path.is_file():
            out["uploaded_files.missing_on_disk"] += 1
            continue
        with path.open("rb") as fh:
            key = (
                "uploaded_files.encrypted"
                if fh.read(len(marker)) == marker
                else "uploaded_files.plain"
            )
        out[key] += 1
    return out


def chroma_count(store: Path) -> int | str:
    """``pm_knowledge``'s item count without reading a document; "absent" if there is none.

    HOST: no client is opened unless Chroma's database file is already there, since opening one
    on an empty folder creates a store (a write on beta's volume). chromadb 0.4.22 names that file
    ``chroma.sqlite3`` (chromadb/db/impl/sqlite.py). Arch: only a missing collection (chromadb's
    ValueError) reads "absent"; any other failure reaches the caller and prints as an error.
    """
    if not (store / "chroma.sqlite3").is_file():
        return "absent"
    import chromadb

    client = chromadb.PersistentClient(
        path=str(store), settings=chromadb.config.Settings(anonymized_telemetry=False)
    )
    try:
        collection = client.get_collection("pm_knowledge")
    except ValueError:  # chromadb 0.4.22: the collection does not exist
        return "absent"
    return collection.count()


def read_only_engine():
    """The script's one connection: every transaction on it is read-only (HOST, 12-23).

    The server refuses a write on it, so "it writes nothing" does not rest on the query text.
    Set by a statement as each connection opens, not as a startup parameter, which a
    connection pooler in front of the database can refuse.
    """
    engine = create_async_engine(
        _get_database_url(), pool_size=1, max_overflow=0, hide_parameters=True
    )

    @event.listens_for(engine.sync_engine, "connect")
    def _read_only(dbapi_connection, _record):
        cursor = dbapi_connection.cursor()
        cursor.execute("SET default_transaction_read_only = on")
        cursor.close()
        # A SET is undone by a rollback, and the pool rolls back as it hands a connection
        # out, so the setting is committed here. Nothing else is in this transaction.
        dbapi_connection.commit()

    return engine


async def _main() -> int:
    engine = read_only_engine()
    try:
        async with engine.connect() as conn:
            for name, n in (await database_counts(conn)).items():
                print(f"{name}: {n}")
            for name, n in (await oldest_row_ages(conn)).items():
                print(f"{name}: {n}")
            for line in await documents_by_kind_lines(conn):
                print(line)
            for line in await export_group_lines(conn):
                print(line)
            try:
                rows = (await conn.execute(text(CREDENTIAL_NAMES))).fetchall()
                for line in masked_name_lines([r[0] for r in rows]):
                    print(line)
            except Exception as exc:  # the class only
                print(f"secure_credentials.name: error {type(exc).__name__}")
                await conn.rollback()
            hidden = "mcp_oauth_clients.client_name.holding_hidden_character"
            try:
                result = await conn.execute(text(CLIENT_NAMES))
                print(f"{hidden}: {hidden_character_count(r[0] for r in result)}")
            except Exception as exc:  # the class only
                print(f"{hidden}: error {type(exc).__name__}")
                await conn.rollback()
            try:
                paths = [r[0] for r in (await conn.execute(text(STORAGE_PATHS))).fetchall()]
                counts: dict[str, int | str] = dict(file_marker_counts(paths))
            except Exception as exc:  # the class only
                counts = {"uploaded_files": f"error {type(exc).__name__}"}
            for name, n in counts.items():
                print(f"{name}: {n}")
    finally:
        await engine.dispose()
    try:
        from services.infrastructure.data_paths import document_index_path

        print(f"chroma.pm_knowledge: {chroma_count(Path(document_index_path()))}")
    except Exception as exc:  # the class only
        print(f"chroma.pm_knowledge: error {type(exc).__name__}")
    return 0


if __name__ == "__main__":
    argparse.ArgumentParser(description="Names-only counts on beta (read-only)").parse_args()
    try:
        sys.exit(asyncio.run(_main()))
    except Exception as exc:  # the class only; a message can echo a value
        print(f"STOPPED: {type(exc).__name__}", file=sys.stderr)
        sys.exit(1)
