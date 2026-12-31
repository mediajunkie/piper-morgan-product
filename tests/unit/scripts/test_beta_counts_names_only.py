"""The names-only counts script HOST asked for (12-11): counts only, no values, read-only.

LAYER: the file counter on a temporary directory; the database counts on real Postgres (the shared
``db_session`` fixture), with the query text checked for writes and value selects.
"""

from __future__ import annotations

import re

import pytest

from scripts.beta_counts_names_only import (
    CREDENTIAL_NAMES,
    KNOWN_WORDS,
    MARKUP_FIELDS,
    MARKUP_SQL,
    MAX_NAME_LINES,
    OLDEST_ROW_AGES,
    QUERIES,
    chroma_count,
    database_counts,
    file_marker_counts,
    masked_name,
    masked_name_lines,
    oldest_row_ages,
)
from services.security.encrypted_types import MARKER


def test_every_query_selects_a_count_and_writes_nothing():
    for name, sql in QUERIES:
        assert sql.upper().startswith("SELECT COUNT(*) FROM"), name
        assert not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", sql.upper()), name


def test_the_documents_count_is_the_bare_table_count():
    """HOST, 12-24: a name and a number, with no title, owner, id or path selected and no
    condition, in the shape of the other ``.rows`` counts."""
    assert dict(QUERIES)["documents.rows"] == "SELECT count(*) FROM documents"


BACKFILL_COUNTS = {
    "uploaded_files.rows": "SELECT count(*) FROM uploaded_files",
    "artifacts.rows": "SELECT count(*) FROM artifacts",
    "artifacts.owner_not_a_user": (
        "SELECT count(*) FROM artifacts a WHERE NOT EXISTS "
        "(SELECT 1 FROM users u WHERE u.id::text = a.owner_id)"
    ),
}


@pytest.mark.parametrize("name", sorted(BACKFILL_COUNTS))
def test_a_count_the_documents_backfill_is_read_against(name):
    """Exec, Arch and HOST, 12-25 (issues 2813, 2814): bare counts of uploads and saved
    outputs, and the saved outputs migration c2813docrec skips, by the migration's own
    condition (its COUNT_SKIPPED_SAVED_OUTPUTS: an owner text that is no user's id). The
    statement is pinned word for word: it selects a count and names no column but the two
    ids inside the skipped count's condition."""
    sql = dict(QUERIES)[name]
    assert sql == BACKFILL_COUNTS[name]
    assert sql.split(" FROM ", 1)[0] == "SELECT count(*)"
    for column in ("filename", "storage_path", "title", "name", "content", "email"):
        assert column not in sql, (name, column)


def test_the_by_kind_statements_select_the_kind_and_a_count_and_nothing_else():
    """HOST, 12-25: the one column value this count may select is ``source_kind``, a fixed
    list of labels code writes. No id, owner, name or path."""
    from scripts.beta_counts_names_only import (
        DOCUMENT_KINDS,
        DOCUMENTS_BY_KIND,
        DOCUMENTS_HAS_KIND,
    )

    assert DOCUMENTS_BY_KIND == "SELECT source_kind, count(*) FROM documents GROUP BY source_kind"
    assert DOCUMENTS_HAS_KIND.startswith("SELECT count(*) FROM information_schema.columns ")
    assert DOCUMENT_KINDS == ("uploaded", "generated", "federated", "operator")
    for sql in (DOCUMENTS_BY_KIND, DOCUMENTS_HAS_KIND):
        assert not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", sql.upper())
        for column in ("owner_id", "title", "filename", "storage_path", "uploaded_file_id"):
            assert column not in sql, column


def test_by_kind_lines_print_known_kinds_and_never_an_unknown_label():
    from scripts.beta_counts_names_only import by_kind_lines

    rows = [("uploaded", 5), ("operator", 2), ("a person's words", 3), ("x", 1), (None, 4)]
    lines = by_kind_lines(rows)
    assert lines == [
        "documents.by_kind: uploaded x5",
        "documents.by_kind: generated x0",
        "documents.by_kind: federated x0",
        "documents.by_kind: operator x2",
        "documents.by_kind: no_value x4",
        "documents.by_kind: <other> x4",
    ]
    assert "a person's words" not in "\n".join(lines)
    # nothing unusual: the four kinds and no extra line
    assert len(by_kind_lines([("generated", 1)])) == 4


async def test_by_kind_reads_column_absent_before_the_migration_and_never_zero():
    """HOST, 12-25: not measured is never 0. Before migration c2813docrec the column does
    not exist; the line says so and the grouped query is not run."""
    from scripts.beta_counts_names_only import documents_by_kind_lines

    ran = []

    class _Result:
        def scalar_one(self):
            return 0

    class _Conn:
        async def execute(self, sql):
            ran.append(str(sql))
            return _Result()

    assert await documents_by_kind_lines(_Conn()) == ["documents.by_kind: column absent"]
    assert len(ran) == 1 and "information_schema.columns" in ran[0]


async def test_by_kind_counts_when_the_column_is_there():
    from scripts.beta_counts_names_only import documents_by_kind_lines

    class _Result:
        def __init__(self, value):
            self.value = value

        def scalar_one(self):
            return self.value

        def fetchall(self):
            return self.value

    class _Conn:
        async def execute(self, sql):
            if "information_schema" in str(sql):
                return _Result(1)
            return _Result([("uploaded", 22), ("operator", 1)])

    assert await documents_by_kind_lines(_Conn()) == [
        "documents.by_kind: uploaded x22",
        "documents.by_kind: generated x0",
        "documents.by_kind: federated x0",
        "documents.by_kind: operator x1",
    ]


async def test_a_failed_by_kind_query_reads_its_class_only():
    from scripts.beta_counts_names_only import documents_by_kind_lines

    class _Conn:
        async def execute(self, _sql):
            raise RuntimeError("a message that could echo a value")

        async def rollback(self):
            return None

    assert await documents_by_kind_lines(_Conn()) == ["documents.by_kind: error RuntimeError"]


async def test_the_column_check_runs_on_postgres(db_session):
    """The schema question is valid SQL on the real database and answers 0 or 1."""
    from sqlalchemy import text

    from scripts.beta_counts_names_only import DOCUMENTS_HAS_KIND

    conn = await db_session.connection()
    assert (await conn.execute(text(DOCUMENTS_HAS_KIND))).scalar_one() in (0, 1)


def test_file_marker_counts_by_stored_path(tmp_path):
    enc = tmp_path / "enc.bin"
    enc.write_bytes(MARKER.encode() + b"ciphertext")
    plain = tmp_path / "plain.txt"
    plain.write_bytes(b"plain words")
    empty = tmp_path / "empty"
    empty.write_bytes(b"")
    paths = [str(enc), str(plain), str(empty), str(tmp_path / "gone.pdf")]

    assert file_marker_counts(paths) == {
        "uploaded_files.encrypted": 1,
        "uploaded_files.plain": 2,
        "uploaded_files.missing_on_disk": 1,
    }


def test_chroma_count_never_creates_a_store_or_a_collection(tmp_path):
    missing = tmp_path / "no-store"
    assert chroma_count(missing) == "absent"
    assert not missing.exists()  # no client was opened on it

    import chromadb

    store = tmp_path / "store"
    store.mkdir()
    assert chroma_count(store) == "absent"  # an empty folder: no client opened (HOST)
    assert list(store.iterdir()) == []  # nothing was created in it

    client = chromadb.PersistentClient(
        path=str(store), settings=chromadb.config.Settings(anonymized_telemetry=False)
    )
    assert chroma_count(store) == "absent"  # a store now, but no pm_knowledge collection
    assert "pm_knowledge" not in [c.name for c in client.list_collections()]

    client.create_collection("pm_knowledge").add(
        ids=["a", "b"], embeddings=[[0.0, 1.0], [1.0, 0.0]]
    )
    assert chroma_count(store) == 2


async def test_database_counts_run_and_return_numbers_only(db_session):
    conn = await db_session.connection()
    counts = await database_counts(conn)
    assert set(counts) == {name for name, _ in QUERIES}
    assert all(isinstance(n, int) and n >= 0 for n in counts.values())


async def test_feedback_context_count_sees_a_row_that_holds_something_2622(db_session):
    """2622: ``{}`` (what the service writes) and null are not counted; a stored context is."""
    import json
    import uuid

    from sqlalchemy import text

    from services.auth.password_service import PasswordService
    from services.database.models import User

    name = "feedback.conversation_context_not_empty"
    sql = dict(QUERIES)[name]
    try:
        username = f"fb2622_{uuid.uuid4().hex[:10]}"
        user = User(
            id=uuid.uuid4(),
            username=username,
            email=f"{username}@test.invalid",
            password_hash=PasswordService().hash_password("Xx-test-pass-1!"),
            is_active=True,
        )
        db_session.add(user)
        await db_session.flush()
        before = (await db_session.execute(text(sql))).scalar_one()
        for context in ({}, None, {"last_message": "something a person said"}):
            await db_session.execute(
                text(
                    "INSERT INTO feedback (id, session_id, user_id, feedback_type, comment, "
                    "conversation_context, created_at, updated_at) VALUES "
                    "(:id, :sid, :uid, 'general', 'c', CAST(:ctx AS jsonb), now(), now())"
                ),
                {
                    "id": str(uuid.uuid4()),
                    "sid": f"api-2622-{uuid.uuid4().hex[:8]}",
                    "uid": user.id,
                    "ctx": None if context is None else json.dumps(context),
                },
            )
        assert (await db_session.execute(text(sql))).scalar_one() == before + 1
    finally:
        await db_session.rollback()


# --- the credential count, split in two, and the masked names (Arch and HOST, 12-11) ---------

_U1 = "5a2c9d10-0810-4b00-9e00-00000000aaaa"


def test_a_masked_name_keeps_the_provider_word_and_no_identifier():
    assert masked_name(f"{_U1}_openai_api_key") == "<uuid>_openai_api_key"
    assert masked_name(f"{_U1.upper()}_anthropic_api_key") == "<uuid>_anthropic_api_key"
    assert masked_name(f"github_app_{_U1}_{_U1}") == "github_app_<uuid>"
    assert masked_name("github_installation_48211937_token") == "github_installation_<number>_token"
    assert masked_name("platform_anthropic_api_key") == "platform_anthropic_api_key"
    assert masked_name("slack_3f9a1c2b7d4e5f60_bot") == "slack_<other>_bot"
    assert masked_name(f"{_U1}x_openai_api_key") == "<uuid>_<other>_openai_api_key"


def test_a_username_or_an_email_never_prints():
    """HOST's change, 12-11: only known words print; a person's handle is one ``<other>``."""
    for name, shown in [
        ("test-user-123_slack_bot_api_key", "<other>_slack_bot_api_key"),
        ("first_last_openai_api_key", "<other>_openai_api_key"),
        ("someone.else+x@example.org_notion_api_key", "<other>_notion_api_key"),
        ("first_last@example.co.uk_github_token_api_key", "<other>_github_token_api_key"),
        ("Jordan_slack_client_secret_api_key", "<other>_slack_client_secret_api_key"),
        ("12345_google_calendar_client_id_api_key", "<number>_google_calendar_client_id_api_key"),
        ("justaname", "<other>"),
    ]:
        assert masked_name(name) == shown
    printed = set(
        re.findall(r"[A-Za-z0-9.@+-]+", masked_name("a.b@c.io_zed-9_first_last_slack_key"))
    )
    assert printed <= {"other", "slack", "key"}


def test_every_printed_word_is_a_known_word_or_a_placeholder():
    for name in ("x_y_z", f"{_U1}_cli_session_api_key", "A_B@c.d_77_mux_webhook_secret"):
        for part in masked_name(name).split("_"):
            assert part in KNOWN_WORDS or part in {"<uuid>", "<number>", "<other>"}, part


def test_masked_names_collapse_sort_and_cap():
    lines = masked_name_lines([f"{_U1}_openai_api_key", "slack", f"{_U1[:-1]}b_openai_api_key"])
    assert lines == [
        "secure_credentials.name: <uuid>_openai_api_key x2",
        "secure_credentials.name: slack x1",
    ]
    words = sorted(KNOWN_WORDS)
    many = masked_name_lines(
        [f"{words[i // 6]}_{words[6 + i % 6]}" for i in range(36)] + ["api", "key", "bot", "cli"]
    )
    assert len(many) == MAX_NAME_LINES + 1
    assert many[-1] == f"secure_credentials.name: ...and {40 - MAX_NAME_LINES} more"
    assert masked_name_lines([]) == []


def test_the_names_query_selects_the_label_only():
    """One column, ``name``. Never ``encrypted_value`` or ``*``."""
    sql = CREDENTIAL_NAMES.upper()
    assert sql.startswith("SELECT C.NAME FROM SECURE_CREDENTIALS C WHERE")
    assert "ENCRYPTED_VALUE" not in sql and "*" not in sql.split("FROM")[0]
    assert not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", sql)


async def test_the_two_credential_counts_split_by_whether_the_name_holds_a_uuid(db_session):
    """A current user's row is in neither count; an unknown UUID is in the first; none, the second."""
    import uuid

    from sqlalchemy import text

    from services.auth.password_service import PasswordService
    from services.database.models import SecureCredentialDB, User

    gone = dict(QUERIES)["secure_credentials.uuid_not_a_current_user"]
    none_sql = dict(QUERIES)["secure_credentials.no_uuid_in_name"]
    assert "secure_credentials.without_an_account_id" not in dict(QUERIES)
    username = f"cred_{uuid.uuid4().hex[:10]}"
    user = User(
        id=uuid.uuid4(),
        username=username,
        email=f"{username}@test.invalid",
        password_hash=PasswordService().hash_password("Xx-test-pass-1!"),
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    before = (
        (await db_session.execute(text(gone))).scalar_one(),
        (await db_session.execute(text(none_sql))).scalar_one(),
    )
    tag = uuid.uuid4().hex[:6]
    orphan = f"{uuid.uuid4()}_openai_api_key"
    shared = f"zz{tag[:2]}_shared_slot"  # no run of eight hex characters
    for name in (f"{user.id}_openai_api_key", str(orphan).upper(), shared):
        db_session.add(SecureCredentialDB(name=name, encrypted_value="not-a-real-value"))
    await db_session.flush()
    after = (
        (await db_session.execute(text(gone))).scalar_one(),
        (await db_session.execute(text(none_sql))).scalar_one(),
    )
    assert (after[0] - before[0], after[1] - before[1]) == (1, 1)
    names = [r[0] for r in (await db_session.execute(text(CREDENTIAL_NAMES))).fetchall()]
    assert str(orphan).upper() in names and shared in names
    assert f"{user.id}_openai_api_key" not in names
    shown = "\n".join(masked_name_lines(names))
    assert "not-a-real-value" not in shown and str(user.id) not in shown
    assert orphan.split("_")[0] not in shown.lower()


def test_the_markup_counts_select_no_value_and_cover_the_listed_fields():
    """HOST, 12-12: one count per field; no value, row id or owner is selected."""
    names = [name for name, _ in QUERIES if name.endswith(".holding_markup")]
    assert names == [f"{table}.{column}.holding_markup" for table, column in MARKUP_FIELDS]
    assert len(names) == 11
    for name, sql in QUERIES:
        if name.endswith(".holding_markup"):
            assert re.fullmatch(r"SELECT count\(\*\) FROM \w+ WHERE \w+ ~\* '[^']+'", sql), name
            # no bind parameter hides in the pattern (SQLAlchemy reads ``:word`` as one)
            assert not re.search(r":\w", sql), name


async def test_the_markup_count_is_narrow_a_tag_a_handler_or_a_script_address(db_session):
    """Counted against real Postgres: three names count, four ordinary ones do not."""
    import uuid

    from sqlalchemy import text

    from services.auth.password_service import PasswordService
    from services.database.models import ListDB, User

    sql = dict(QUERIES)["lists.name.holding_markup"]
    assert MARKUP_SQL in sql
    username = f"mark_{uuid.uuid4().hex[:10]}"
    user = User(
        id=uuid.uuid4(),
        username=username,
        email=f"{username}@test.invalid",
        password_hash=PasswordService().hash_password("Xx-test-pass-1!"),
        is_active=True,
    )
    db_session.add(user)
    await db_session.flush()
    before = (await db_session.execute(text(sql))).scalar_one()

    async def add(names):
        for name in names:
            db_session.add(ListDB(id=str(uuid.uuid4()), name=name, owner_id=str(user.id)))
        await db_session.flush()
        return (await db_session.execute(text(sql))).scalar_one()

    ordinary = ["a < b", "Research & plans", "option=1", "decision = yes"]
    assert await add(ordinary) == before
    counted = ["<B>bold</b>", "x ONERROR = y", "JavaScript :run"]
    assert await add(counted) == before + 3


def test_the_client_names_query_selects_the_one_column_and_writes_nothing():
    """Issue 2642, HOST: one column, no id, no secret, no write."""
    from scripts.beta_counts_names_only import CLIENT_NAMES

    sql = CLIENT_NAMES.upper()
    assert sql.startswith("SELECT CLIENT_NAME FROM MCP_OAUTH_CLIENTS")
    assert "SECRET" not in sql and "*" not in sql and "CLIENT_ID" not in sql
    assert not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", sql)


def test_the_hidden_character_count_is_registrations_own_rule():
    """Four hidden characters count; accents, other scripts, quotes and markup do not."""
    from scripts.beta_counts_names_only import hidden_character_count
    from services.mcp.server import oauth_provider

    hidden = ["My\u202eApp", "My\u200dApp", "My\u00adApp", "My\nApp"]
    plain = ["Caf\u00e9 Notes", "\u65e5\u672c\u8a9e", 'A & B\'s "tool"', "<b>x</b>", "", "ChatGPT"]
    assert hidden_character_count(hidden + plain) == 4
    assert hidden_character_count(iter(plain)) == 0
    assert hidden_character_count([]) == 0
    for name in hidden + plain:
        assert hidden_character_count([name]) == int(
            oauth_provider._has_control_or_format_character(name)
        )


async def test_the_hidden_character_count_reads_stored_app_names(db_session):
    """Against real Postgres: the query returns the stored names and the count sees two of three."""
    import uuid

    from sqlalchemy import text

    from scripts.beta_counts_names_only import CLIENT_NAMES, hidden_character_count
    from services.database.models import MCPOAuthClient

    before = hidden_character_count(
        r[0] for r in (await db_session.execute(text(CLIENT_NAMES))).fetchall()
    )
    for name in ["Plain App", "Hid\u200bden", "Over\u202eride", None]:
        db_session.add(
            MCPOAuthClient(
                client_id=f"t-{uuid.uuid4().hex}",
                redirect_uris=["https://app.test/cb"],
                client_name=name,
                token_endpoint_auth_method="none",
                grant_types=["authorization_code"],
                response_types=["code"],
            )
        )
    await db_session.flush()
    rows = (await db_session.execute(text(CLIENT_NAMES))).fetchall()
    assert all(len(r) == 1 and r[0] is not None for r in rows)
    assert hidden_character_count(r[0] for r in rows) == before + 2


# --- the safety-check record's 90 days (HOST, 12-13) ------------------------------------------


def test_an_age_query_selects_one_number_and_writes_nothing():
    for name, sql in OLDEST_ROW_AGES:
        upper = sql.upper()
        assert upper.startswith("SELECT FLOOR(EXTRACT(EPOCH FROM NOW() - MIN("), name
        assert upper.count("SELECT") == 1 and "," not in sql, name
        assert not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", upper), name


async def test_the_safety_record_numbers_count_old_rows_and_age_the_oldest(db_session):
    """A row 100 days old raises the over-90 count by one and the oldest age is at least 100;
    a row 10 days old raises nothing."""
    import uuid

    from sqlalchemy import text

    count_sql = dict(QUERIES)["ethics_audit_log.older_than_90_days"]
    name = "ethics_audit_log.oldest_row_age_days"
    try:
        before = (await db_session.execute(text(count_sql))).scalar_one()
        for days in (10, 100):
            await db_session.execute(
                text(
                    "INSERT INTO ethics_audit_log (entry_id, event_type, timestamp, details, "
                    "redacted, created_at, updated_at) VALUES (:id, 'ethics_decision', "
                    "now() - make_interval(days => :days), CAST('{}' AS jsonb), true, now(), now())"
                ),
                {"id": uuid.uuid4().hex, "days": days},
            )
        assert (await db_session.execute(text(count_sql))).scalar_one() == before + 1
        ages = await oldest_row_ages(await db_session.connection())
        assert set(ages) == {n for n, _ in OLDEST_ROW_AGES}
        assert isinstance(ages[name], int) and ages[name] >= 100
    finally:
        await db_session.rollback()


async def test_an_empty_table_reads_none_and_a_failed_query_reads_its_class_only(monkeypatch):
    import scripts.beta_counts_names_only as mod

    class _Result:
        def scalar_one(self):
            return None

    class _Conn:
        def __init__(self, fail):
            self.fail = fail

        async def execute(self, _sql):
            if self.fail:
                raise RuntimeError("a message that could echo a value")
            return _Result()

        async def rollback(self):
            return None

    name = OLDEST_ROW_AGES[0][0]
    assert (await mod.oldest_row_ages(_Conn(False)))[name] == "none"
    assert (await mod.oldest_row_ages(_Conn(True)))[name] == "error RuntimeError"


# --- the export counts (issue 2159 step 2; Exec, 12-23) ---------------------------------------

_WRITES = r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b"
_LINE = re.compile(
    r"^[a-z_.]+: ("
    r"(object|array|string|number|boolean|null|<other>) len=(0|1-9|10-99|100-999|1000\+) x\d+"
    r"|no_value x\d+"
    r"|none"
    r"|\.\.\.and \d+ more known names"
    r"|<other> x\d+ \(\d+ distinct\)"
    r"|[A-Za-z_ ]+ x\d+"
    r")$"
)


def test_the_export_counts_cover_the_listed_tables_and_columns():
    from scripts.beta_counts_names_only import EXPORT_ROW_TABLES, EXPORT_SET_FIELDS

    names = {name for name, _ in QUERIES}
    assert {f"{t}.rows" for t in EXPORT_ROW_TABLES} <= names
    assert {f"{t}.{c}.set" for t, c, _ in EXPORT_SET_FIELDS} <= names
    assert len(EXPORT_ROW_TABLES) == 8 and len(EXPORT_SET_FIELDS) == 12
    assert len(names) == len(QUERIES)  # no name printed twice


def test_a_grouped_export_query_selects_a_kind_a_length_or_a_key_name_and_no_value():
    from scripts.beta_counts_names_only import (
        KEY_NAME_FIELDS,
        KIND_AND_LENGTH_FIELDS,
        key_names_sql,
        kind_and_length_sql,
    )

    assert len(KIND_AND_LENGTH_FIELDS) == 5 and len(KEY_NAME_FIELDS) == 5
    for table, column in KIND_AND_LENGTH_FIELDS:
        sql = kind_and_length_sql(table, column)
        # the outer select returns the kind, the bucket and a count; the exact length stays
        # inside the query (HOST, 12-23)
        assert sql.startswith("SELECT kind, CASE WHEN len IS NULL THEN NULL WHEN len = 0 THEN 0 ")
        assert "ELSE 1000 END, count(*) FROM (SELECT jsonb_typeof(" in sql
        assert f"length(\"{column}\"::jsonb #>> '{{}}') AS len FROM {table}) s GROUP BY" in sql
        assert sql.upper().count("SELECT") == 2 and not re.search(_WRITES, sql.upper())
    for _name, table, expression, _source in KEY_NAME_FIELDS:
        sql = key_names_sql(table, expression)
        assert sql.startswith(f"SELECT k, count(*) FROM {table}, LATERAL jsonb_object_keys(")
        assert sql.upper().count("SELECT") == 1 and not re.search(_WRITES, sql.upper())
        assert "->>" not in sql and "jsonb_each" not in sql  # a key name, never its value


def test_kind_and_length_lines_print_a_fixed_kind_and_a_bucket_never_a_length():
    from scripts.beta_counts_names_only import LENGTH_BUCKETS, kind_and_length_lines

    assert [words for _, words in LENGTH_BUCKETS] == ["0", "1-9", "10-99", "100-999", "1000+"]
    rows = [("string", 10, 3), ("array", 1, 7), (None, None, 4), ("surprise", 1000, 1)]
    lines = kind_and_length_lines("t.c.kind_and_length", rows)
    assert lines == [
        "t.c.kind_and_length: <other> len=1000+ x1",
        "t.c.kind_and_length: array len=1-9 x7",
        "t.c.kind_and_length: no_value x4",
        "t.c.kind_and_length: string len=10-99 x3",
    ]
    assert all(_LINE.match(line) for line in lines)
    assert kind_and_length_lines("t.c.kind_and_length", []) == ["t.c.kind_and_length: none"]
    # a bound the query cannot return still prints no number of its own
    assert kind_and_length_lines("t.c.kind_and_length", [("string", 47, 2)]) == [
        "t.c.kind_and_length: string len=<other> x2"
    ]


async def test_an_exact_stored_length_never_reaches_the_process(db_session):
    """On real Postgres the second column the query returns is one of the five bucket bounds."""
    from sqlalchemy import text

    from scripts.beta_counts_names_only import (
        KIND_AND_LENGTH_FIELDS,
        LENGTH_BUCKETS,
        kind_and_length_sql,
    )

    bounds = {lower for lower, _ in LENGTH_BUCKETS} | {None}
    for table, column in KIND_AND_LENGTH_FIELDS:
        rows = (await db_session.execute(text(kind_and_length_sql(table, column)))).fetchall()
        assert {r[1] for r in rows} <= bounds, (table, column)


async def test_the_scripts_connection_refuses_a_write():
    """HOST, 12-23: every transaction is read-only, enforced by the server."""
    import pytest
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError

    from scripts.beta_counts_names_only import read_only_engine

    engine = read_only_engine()
    try:
        async with engine.connect() as conn:
            assert (await conn.execute(text("SHOW transaction_read_only"))).scalar_one() == "on"
            with pytest.raises(DBAPIError):
                await conn.execute(text("CREATE TABLE counts_script_must_not_write (x int)"))
            await conn.rollback()
            assert (await conn.execute(text("SHOW transaction_read_only"))).scalar_one() == "on"
    finally:
        await engine.dispose()


def test_a_key_name_code_does_not_use_never_prints():
    from scripts.beta_counts_names_only import key_name_lines

    known = frozenset({"timezone", "upm"})
    rows = [("timezone", 5), ("upm", 9), ("Dana Whitfield", 1), ("dana@example.invalid", 2)]
    lines = key_name_lines("users.preferences", rows, known)
    assert lines == [
        "users.preferences.key: timezone x5",
        "users.preferences.key: upm x9",
        "users.preferences.key: <other> x3 (2 distinct)",
    ]
    assert "Dana" not in "".join(lines) and "example" not in "".join(lines)
    assert key_name_lines("users.preferences", [], known) == ["users.preferences.key: none"]


def test_the_known_key_names_come_from_code_and_nowhere_else():
    import services.domain.user_preference_manager as upm
    from scripts.beta_counts_names_only import KEY_NAME_FIELDS, known_key_names
    from services.account_data.owner_inventory import EXPORT

    sizes: dict[str, int] = {}
    for _name, _table, _expression, source in KEY_NAME_FIELDS:
        known = known_key_names(source)
        assert known, source
        sizes[_name] = len(known)
        if source == "upm":
            assert known == {v for k, v in vars(upm).items() if k.isupper() and isinstance(v, str)}
            assert upm.LEARNING_ENABLED in known
        else:
            table, column = source
            assert known == set(dict(EXPORT[table].json_keys)[column])
    # the sizes the script's docstring states (HOST, 12-23); knowledge_nodes is read last
    assert sizes == {
        "connector_configs.config": 10,
        "personalization_contexts.context": 2,
        "users.preferences": 5,
        "users.preferences.upm": 13,
        "knowledge_nodes.node_metadata": 2,
    }
    assert list(sizes)[-1] == "knowledge_nodes.node_metadata"


async def test_the_grouped_export_lines_run_on_postgres_and_print_no_stored_word(db_session):
    """A stored key name code does not use (here a made-up person's name) is counted and never
    printed, at the top level and under ``upm``; no line is an error; every line has the shape."""
    import uuid

    from scripts.beta_counts_names_only import export_group_lines
    from services.auth.password_service import PasswordService
    from services.database.models import User

    try:
        username = f"ex2159_{uuid.uuid4().hex[:10]}"
        db_session.add(
            User(
                id=uuid.uuid4(),
                username=username,
                email=f"{username}@test.invalid",
                password_hash=PasswordService().hash_password("Xx-test-pass-1!"),
                is_active=True,
                preferences={
                    "timezone": "Europe/Lisbon",
                    # Stand-ins for a key name a person chose (Arch, 12-25: no
                    # realistic full name in this public repo, even a made-up one).
                    "zz stand-in key": 1,
                    "upm": {"learning_enabled": True, "zz_standin_project_notes": "x"},
                },
            )
        )
        await db_session.flush()
        lines = await export_group_lines(await db_session.connection())
    finally:
        await db_session.rollback()

    joined = "\n".join(lines)
    assert "error" not in joined, joined
    assert all(_LINE.match(line) for line in lines), [x for x in lines if not _LINE.match(x)]
    for word in ("zz stand-in key", "stand-in", "zz_standin", "Lisbon"):
        assert word not in joined
    assert any(re.match(r"users\.preferences\.key: timezone x\d+$", x) for x in lines)
    assert any(re.match(r"users\.preferences\.upm\.key: learning_enabled x\d+$", x) for x in lines)
    assert any(
        re.match(r"users\.preferences\.key: <other> x\d+ \(\d+ distinct\)$", x) for x in lines
    )
    assert any(
        re.match(r"users\.preferences\.upm\.key: <other> x\d+ \(\d+ distinct\)$", x) for x in lines
    )
    names = {x.split(": ")[0] for x in lines}
    assert len(names) == 10  # five kind-and-length columns, five key-name columns


async def test_a_failed_grouped_query_reads_its_class_only():
    from scripts.beta_counts_names_only import export_group_lines

    class _Conn:
        async def execute(self, _sql):
            raise RuntimeError("a message that could echo a value")

        async def rollback(self):
            return None

    lines = await export_group_lines(_Conn())
    assert len(lines) == 10
    assert all(line.endswith(": error RuntimeError") for line in lines)


def _throwaway_key(monkeypatch):
    """The column types encrypt only with a key in the environment; a random one, used once."""
    import base64
    import os

    monkeypatch.setenv("ENCRYPTION_MASTER_KEY", base64.b64encode(os.urandom(32)).decode())


def test_the_empty_value_length_comes_from_the_scheme_and_matches_the_column_types(monkeypatch):
    """HOST's condition 2 and Arch's (12-23): the length is worked out in code and pinned against
    what each of the five column types stores for an empty list and an empty object. Both give
    one length, so each column has one line. The test key is throwaway."""
    from sqlalchemy.dialects import postgresql

    import services.database.models  # noqa: F401  (registers the tables)
    from scripts.beta_counts_names_only import (
        ENCRYPTED_EMPTY_VALUE_LENGTH,
        KIND_AND_LENGTH_FIELDS,
    )
    from services.database.models import Base

    _throwaway_key(monkeypatch)
    dialect = postgresql.dialect()
    for table, column in KIND_AND_LENGTH_FIELDS:
        column_type = Base.metadata.tables[table].c[column].type
        stored = {len(column_type.process_bind_param(value, dialect)) for value in ([], {})}
        assert stored == {ENCRYPTED_EMPTY_VALUE_LENGTH}, (table, column)
        # the scheme is AES-GCM: the length follows the content, so real content is longer
        for value in ([0], {"a": 1}, "ab", 100, True):
            longer = len(column_type.process_bind_param(value, dialect))
            assert longer > ENCRYPTED_EMPTY_VALUE_LENGTH, (table, column, value)
        # "empty or equally short": a JSON value of one or two characters shares the length
        for value in ("", 7, 42, -1):
            same = len(column_type.process_bind_param(value, dialect))
            assert same == ENCRYPTED_EMPTY_VALUE_LENGTH, (table, column, value)


def test_the_empty_value_count_is_a_plain_count_per_column_and_its_line_carries_no_length():
    from scripts.beta_counts_names_only import ENCRYPTED_EMPTY_VALUE_LENGTH, KIND_AND_LENGTH_FIELDS

    queries = dict(QUERIES)
    for table, column in KIND_AND_LENGTH_FIELDS:
        name = f"{table}.{column}.at_the_length_of_an_encrypted_empty_value"
        sql = queries[name]
        assert sql.startswith(f"SELECT count(*) FROM {table} WHERE jsonb_typeof(")
        assert sql.endswith(f"= {ENCRYPTED_EMPTY_VALUE_LENGTH}")
        assert not re.search(r"\d", name)  # the name printed holds no figure


async def test_the_empty_value_count_sees_an_empty_turn_and_not_a_filled_one(
    db_session, monkeypatch
):
    """A turn stored through the model with empty entities raises the count by one; a turn with
    an entity in it raises nothing."""
    import uuid

    from sqlalchemy import text

    from services.database.models import ConversationDB, ConversationTurnDB

    _throwaway_key(monkeypatch)
    sql = dict(QUERIES)["conversation_turns.entities.at_the_length_of_an_encrypted_empty_value"]
    try:
        before = (await db_session.execute(text(sql))).scalar_one()
        conversation_id = f"conv-2159-{uuid.uuid4().hex[:8]}"
        db_session.add(
            ConversationDB(id=conversation_id, user_id="u-2159", session_id="s-2159", title="t")
        )
        await db_session.flush()
        for entities in ([], ["a made-up project name"]):
            db_session.add(
                ConversationTurnDB(
                    id=str(uuid.uuid4()),
                    conversation_id=conversation_id,
                    turn_number=1,
                    user_message="m",
                    assistant_response="r",
                    entities=entities,
                )
            )
        await db_session.flush()
        assert (await db_session.execute(text(sql))).scalar_one() == before + 1
    finally:
        await db_session.rollback()


# --- the 2580 group D count (Exec and HOST, 12-23) --------------------------------------------


def test_the_group_d_count_is_fifteen_fixed_names_and_a_plain_count_each():
    from scripts.beta_counts_names_only import GROUP_D_ACTIONS

    assert len(GROUP_D_ACTIONS) == 15 and len(set(GROUP_D_ACTIONS)) == 15
    assert all(re.fullmatch(r"[a-z_]+", action) for action in GROUP_D_ACTIONS)
    queries = dict(QUERIES)
    for action in GROUP_D_ACTIONS:
        sql = queries[f"conversation_turns.intent_action.{action}.last_30_days"]
        assert sql.startswith("SELECT count(*) FROM conversation_turns WHERE created_at >= now()")
        assert sql.endswith(f"= '{action}'")
        # the stored intent label is compared; no message or reply column is named
        assert "user_message" not in sql and "assistant_response" not in sql


async def test_the_group_d_count_reads_the_action_with_or_without_a_category(db_session):
    """Two recent turns, one labelled ``analysis:analyze_code`` and one ``analyze_code``, raise
    that action's count by two; a turn 40 days old and a turn with another action raise nothing."""
    import uuid

    from sqlalchemy import text

    from services.database.models import ConversationDB, ConversationTurnDB

    sql = dict(QUERIES)["conversation_turns.intent_action.analyze_code.last_30_days"]
    try:
        before = (await db_session.execute(text(sql))).scalar_one()
        conversation_id = f"conv-2580-{uuid.uuid4().hex[:8]}"
        db_session.add(
            ConversationDB(id=conversation_id, user_id="u-2580", session_id="s-2580", title="t")
        )
        await db_session.flush()
        ids = {}
        for label in ("analysis:analyze_code", "analyze_code", "analysis:analyze_data", "old"):
            ids[label] = str(uuid.uuid4())
            db_session.add(
                ConversationTurnDB(
                    id=ids[label],
                    conversation_id=conversation_id,
                    turn_number=1,
                    user_message="m",
                    assistant_response="r",
                    intent="analysis:analyze_code" if label == "old" else label,
                )
            )
        await db_session.flush()
        await db_session.execute(
            text(
                "UPDATE conversation_turns SET created_at = now() - interval '40 days' WHERE id = :i"
            ),
            {"i": ids["old"]},
        )
        assert (await db_session.execute(text(sql))).scalar_one() == before + 2
    finally:
        await db_session.rollback()


# --- Issues 1735, 2905 and 2909: the two personality settings counts (Arch and HOST, 12-30) ------

_DIMENSION_COUNT = "users.preferences.upm.personality_dimension_key.present"
_STYLE_COUNT = "users.preferences.communication_style.other_than_detailed"


def test_the_two_personality_counts_are_the_text_arch_and_host_passed():
    """The query text is pinned whole: HOST's condition is that any change to it goes back to
    HOST before it is built, so a change here must be a deliberate one."""
    by_name = dict(QUERIES)
    assert by_name[_DIMENSION_COUNT] == (
        "SELECT count(*) FROM users WHERE jsonb_typeof(preferences::jsonb -> 'upm') = 'object' "
        "AND jsonb_exists_any(preferences::jsonb -> 'upm', array['personality_warmth_level', "
        "'personality_confidence_style', 'personality_action_orientation', "
        "'personality_technical_depth'])"
    )
    assert by_name[_STYLE_COUNT] == (
        "SELECT count(*) FROM users WHERE jsonb_typeof(preferences::jsonb) = 'object' "
        "AND jsonb_exists(preferences::jsonb, 'communication_style') "
        "AND preferences::jsonb ->> 'communication_style' IS DISTINCT FROM 'detailed'"
    )
    for name in (_DIMENSION_COUNT, _STYLE_COUNT):
        sql = by_name[name].upper()
        assert "GROUP BY" not in sql and sql.count("SELECT") == 1, name


def test_the_four_dimension_key_names_are_the_ones_code_writes():
    from scripts.beta_counts_names_only import PERSONALITY_DIMENSION_KEYS
    from services.personality.preference_detection import PreferenceDimension

    assert set(PERSONALITY_DIMENSION_KEYS) == {
        f"personality_{d.value}" for d in PreferenceDimension
    }
    assert len(PERSONALITY_DIMENSION_KEYS) == 4


async def _counts_after_adding(db_session, preferences_rows):
    """The two counts before and after adding one user per given ``preferences`` value."""
    import uuid

    from services.auth.password_service import PasswordService
    from services.database.models import User

    conn = await db_session.connection()
    before = await database_counts(conn)
    password_hash = PasswordService().hash_password("Xx-test-pass-1!")
    for preferences in preferences_rows:
        username = f"pc1735_{uuid.uuid4().hex[:10]}"
        db_session.add(
            User(
                id=uuid.uuid4(),
                username=username,
                email=f"{username}@test.invalid",
                password_hash=password_hash,
                is_active=True,
                preferences=preferences,
            )
        )
    await db_session.flush()
    after = await database_counts(await db_session.connection())
    return (
        after[_DIMENSION_COUNT] - before[_DIMENSION_COUNT],
        after[_STYLE_COUNT] - before[_STYLE_COUNT],
        after["users.rows"] - before["users.rows"],
    )


async def test_the_dimension_key_count_sees_a_holder_and_not_the_control_rows(db_session):
    """Counted: one of the four keys under ``upm``, alone or with others. Not counted: ``upm``
    without one, the page's own ``personality_profile`` key, the key at the top level (not under
    ``upm``), ``upm`` that is not an object, and no preferences at all."""
    try:
        dimension, _style, users = await _counts_after_adding(
            db_session,
            [
                {"upm": {"personality_warmth_level": 0.8}},  # counted
                {
                    "upm": {
                        "personality_technical_depth": "detailed",
                        "personality_confidence_style": "numeric",
                        "learning_enabled": True,
                    }
                },  # counted once, though it holds two of the four
                {"upm": {"learning_enabled": True}},  # control
                {"upm": {"personality_profile": {"warmth_level": 0.5}}},  # control: the page's key
                {"personality_warmth_level": 0.8},  # control: not under upm
                {"upm": "personality_warmth_level"},  # control: upm is a string
                {},  # control
            ],
        )
    finally:
        await db_session.rollback()
    assert users == 7  # control for the test itself: all seven rows were added
    assert dimension == 2


async def test_the_style_count_sees_another_style_and_a_null_and_not_the_default(db_session):
    """Counted: a style other than ``detailed``, and a stored null (Arch, 12-30: with
    IS DISTINCT FROM a null is "not the default"). Not counted: ``detailed``, no such key, and
    the key under ``upm`` only."""
    try:
        _dimension, style, users = await _counts_after_adding(
            db_session,
            [
                {"communication_style": "concise"},  # counted
                {"communication_style": None},  # counted: a stored null
                {"communication_style": 3},  # counted: a non-string is not the default word
                {"communication_style": "detailed"},  # control: the default
                {"timezone": "UTC"},  # control: no such key
                {"upm": {"communication_style": "concise"}},  # control: not at the top level
            ],
        )
    finally:
        await db_session.rollback()
    assert users == 6
    assert style == 3
