"""The names-only counts script HOST asked for (12-11): counts only, no values, read-only.

LAYER: the file counter on a temporary directory; the database counts on real Postgres (the shared
``db_session`` fixture), with the query text checked for writes and value selects.
"""

from __future__ import annotations

import re

from scripts.beta_counts_names_only import (
    CREDENTIAL_NAMES,
    MAX_NAME_LINES,
    QUERIES,
    chroma_count,
    database_counts,
    file_marker_counts,
    masked_name,
    masked_name_lines,
)
from services.security.encrypted_types import MARKER


def test_every_query_selects_a_count_and_writes_nothing():
    for name, sql in QUERIES:
        assert sql.upper().startswith("SELECT COUNT(*) FROM"), name
        assert not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", sql.upper()), name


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
    assert masked_name(f"github_app_{_U1}_{_U1}") == "github_app_<uuid>_<uuid>"
    assert masked_name("github_installation_48211937_token") == "github_installation_<id>_token"
    assert masked_name("someone.else+x@example.org_notion_api_key") == "<email>_notion_api_key"
    assert masked_name("slack_3f9a1c2b7d4e5f60_bot") == "slack_<id>_bot"
    assert masked_name("first_last@example.co.uk_notion_api_key") == "<email>_notion_api_key"
    assert masked_name("platform_anthropic_api_key") == "platform_anthropic_api_key"
    for shown in (masked_name(f"{_U1}_x"), masked_name("a@b.co_x"), masked_name("k_123456789")):
        assert _U1 not in shown and "@" not in shown and not re.search(r"\d{6,}", shown)


def test_masked_names_collapse_sort_and_cap():
    lines = masked_name_lines([f"{_U1}_openai_api_key", "zeta", f"{_U1[:-1]}b_openai_api_key"])
    assert lines == [
        "secure_credentials.name: <uuid>_openai_api_key x2",
        "secure_credentials.name: zeta x1",
    ]
    many = masked_name_lines([f"provider_{chr(97 + i // 26)}{chr(97 + i % 26)}" for i in range(40)])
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
