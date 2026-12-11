"""2621: standup conversations' content is encrypted at rest, and the backfill converts old rows.

LAYER: real Postgres (the shared ``db_session`` fixture), the real repository and ORM types, and
the raw row read back with SQL. Arch's conditions (01M9JN27KM): five columns; the raw-row check
covers ``partial_capture`` and ``context`` with a known blocker phrase and a known calendar-event
title; the names-only count reads 0 on all five after the backfill.
"""

from __future__ import annotations

import base64
import json
import os
import uuid

import pytest
from sqlalchemy import text

from scripts.backfill_encrypt_standup_2621 import (
    JSON_TARGETS,
    TEXT_TARGETS,
    BackfillStopped,
    backfill_all,
    count_by_column,
    require_encryptor,
    verify_key,
)
from services.database.repositories import StandupConversationRepository
from services.domain.models import (
    ConversationTurn,
    StandupConversation,
    StandupItem,
    StandupPartialCapture,
)
from services.security.encrypted_types import MARKER
from services.security.field_encryption import FieldEncryptionService

COLUMNS = ("current_standup", "turns", "context", "standup_versions", "partial_capture")

TURN_TEXT = "my turn text 2621 kestrel"
REPLY_TEXT = "the reply text 2621 heron"
STANDUP_TEXT = "Generated standup 2621 osprey"
OLD_VERSION = "An earlier version 2621 plover"
EVENT_TITLE = "Dentist with Dr Quillfeather 2621"
BLOCKER = "blocked on the vendor contract 2621 curlew"


@pytest.fixture
def _master_key_env(monkeypatch):
    monkeypatch.setenv("ENCRYPTION_MASTER_KEY", base64.b64encode(os.urandom(32)).decode())


def _conversation(user_id: str) -> StandupConversation:
    return StandupConversation(
        session_id=f"s_{uuid.uuid4().hex[:8]}",
        user_id=user_id,
        current_standup=STANDUP_TEXT,
        standup_versions=[OLD_VERSION],
        turns=[ConversationTurn(user_message=TURN_TEXT, assistant_response=REPLY_TEXT)],
        context={"calendar_events": [{"title": EVENT_TITLE, "start": "09:00"}]},
        partial_capture=StandupPartialCapture(blockers=[StandupItem(display=BLOCKER)]),
    )


async def _raw_row(db_session, conversation_id: str) -> dict[str, str]:
    cols = ", ".join(f'"{c}"::text' for c in COLUMNS)
    row = (
        await db_session.execute(
            text(f"SELECT {cols} FROM standup_conversations WHERE id = :id"),
            {"id": conversation_id},
        )
    ).one()
    return dict(zip(COLUMNS, row))


async def _delete(db_session, user_id: str) -> None:
    await db_session.execute(
        text("DELETE FROM standup_conversations WHERE user_id = :u"), {"u": user_id}
    )
    await db_session.commit()


def test_backfill_targets_mirror_the_model_contexts():
    from services.database.models import StandupConversationDB

    table = StandupConversationDB.__table__
    for column, context in TEXT_TARGETS + JSON_TARGETS:
        assert table.c[column].type._context == context
    assert {c for c, _ in TEXT_TARGETS + JSON_TARGETS} == set(COLUMNS)
    # preferences is configuration and stays plain (Arch, 2621).
    assert not hasattr(table.c["preferences"].type, "_context")


@pytest.mark.usefixtures("_master_key_env")
async def test_a_saved_standup_keeps_no_plaintext_in_the_raw_row(db_session):
    user_id = f"enc2621_{uuid.uuid4().hex[:10]}"
    conv = _conversation(user_id)
    try:
        repo = StandupConversationRepository(db_session)
        await repo.add(conv)
        await db_session.commit()

        raw = await _raw_row(db_session, conv.id)
        for column, value in raw.items():
            assert MARKER in value, f"{column} is not ciphertext"
        joined = " ".join(raw.values())
        for phrase in (TURN_TEXT, REPLY_TEXT, STANDUP_TEXT, OLD_VERSION, EVENT_TITLE, BLOCKER):
            assert phrase not in joined, f"{phrase!r} is readable in the raw row"

        db_session.expire_all()
        back = await repo.get_by_id(conv.id)
        assert back.current_standup == STANDUP_TEXT
        assert back.standup_versions == [OLD_VERSION]
        assert back.turns[0].user_message == TURN_TEXT
        assert back.turns[0].assistant_response == REPLY_TEXT
        assert back.context["calendar_events"][0]["title"] == EVENT_TITLE
        assert back.partial_capture.blockers[0].display == BLOCKER
    finally:
        await _delete(db_session, user_id)


@pytest.mark.usefixtures("_master_key_env")
async def test_an_update_stays_encrypted(db_session):
    user_id = f"enc2621_{uuid.uuid4().hex[:10]}"
    conv = _conversation(user_id)
    try:
        repo = StandupConversationRepository(db_session)
        await repo.add(conv)
        await db_session.commit()
        conv.current_standup = STANDUP_TEXT + " revised"
        conv.turns.append(ConversationTurn(user_message=TURN_TEXT + " again"))
        await repo.update(conv)
        await db_session.commit()

        raw = await _raw_row(db_session, conv.id)
        assert all(MARKER in v for v in raw.values())
        assert "revised" not in raw["current_standup"] and "again" not in raw["turns"]
    finally:
        await _delete(db_session, user_id)


PLAIN = {
    "turns": [{"user_message": TURN_TEXT, "assistant_response": REPLY_TEXT}],
    "context": {"calendar_events": [{"title": EVENT_TITLE}]},
    "standup_versions": [OLD_VERSION],
    "partial_capture": {"yesterday": [], "today": [], "blockers": [{"display": BLOCKER}]},
}
TMP = "standup_conv_2621_tmp"


async def _temp_table_with_one_plain_row(conn) -> None:
    """A TEMP copy of the table (this connection only), so the shared test database's other
    standup rows never meet this test's throwaway key."""
    await conn.execute(
        text(f"CREATE TEMP TABLE {TMP} (LIKE standup_conversations INCLUDING DEFAULTS)")
    )
    await conn.execute(
        text(
            f"INSERT INTO {TMP} (id, session_id, user_id, state, preferences, "
            "current_standup, standup_versions, turns, context, partial_capture, "
            "created_at, updated_at) VALUES ('p1', 's', 'u', 'initiated', '{}'::jsonb, :cs, "
            "CAST(:sv AS jsonb), CAST(:t AS jsonb), CAST(:c AS jsonb), CAST(:pc AS jsonb), "
            "now(), now())"
        ),
        {
            "cs": STANDUP_TEXT,
            "sv": json.dumps(PLAIN["standup_versions"]),
            "t": json.dumps(PLAIN["turns"]),
            "c": json.dumps(PLAIN["context"]),
            "pc": json.dumps(PLAIN["partial_capture"]),
        },
    )


async def _raw_tmp(conn) -> dict[str, str]:
    cols = ", ".join(f'"{c}"::text' for c in COLUMNS)
    return dict(zip(COLUMNS, (await conn.execute(text(f"SELECT {cols} FROM {TMP}"))).one()))


@pytest.mark.usefixtures("_master_key_env")
async def test_the_backfill_converts_old_plaintext_rows_once_and_the_count_reads_zero(db_session):
    """Plain rows are encrypted in place, each read back before its batch commits; a re-run
    converts nothing; every value decrypts to the original; the count is 0 on all five."""
    conn = await db_session.connection()
    await _temp_table_with_one_plain_row(conn)
    try:
        before = await count_by_column(conn, TMP)
        assert before == {c: {"rows": 1, "not_encrypted": 1} for c in COLUMNS}

        encryptor = FieldEncryptionService.from_env()
        assert await backfill_all(conn, encryptor, TMP) == {c: 1 for c in COLUMNS}
        after = await count_by_column(conn, TMP)
        assert after == {c: {"rows": 1, "not_encrypted": 0} for c in COLUMNS}
        assert await backfill_all(conn, encryptor, TMP) == {c: 0 for c in COLUMNS}

        raw = await _raw_tmp(conn)
        joined = " ".join(raw.values())
        for phrase in (TURN_TEXT, REPLY_TEXT, STANDUP_TEXT, OLD_VERSION, EVENT_TITLE, BLOCKER):
            assert phrase not in joined

        contexts = dict(TEXT_TARGETS + JSON_TARGETS)
        token = raw["current_standup"]
        assert encryptor.decrypt(token[len(MARKER) :], contexts["current_standup"]) == STANDUP_TEXT
        for column, original in PLAIN.items():
            token = json.loads(raw[column])  # a JSON string holding the marker and token
            assert json.loads(encryptor.decrypt(token[len(MARKER) :], contexts[column])) == original
    finally:
        await conn.execute(text(f"DROP TABLE IF EXISTS {TMP}"))
        await db_session.rollback()


@pytest.mark.usefixtures("_master_key_env")
async def test_a_row_that_does_not_read_back_rolls_the_batch_back_and_stops(db_session):
    conn = await db_session.connection()
    await _temp_table_with_one_plain_row(conn)
    await conn.commit()
    try:
        real = FieldEncryptionService.from_env()

        class _Corrupting:
            def encrypt(self, value, context):
                return real.encrypt(value, context)

            def decrypt(self, token, context):
                return "something else"

        with pytest.raises(BackfillStopped) as stopped:
            await backfill_all(conn, _Corrupting(), TMP)
        assert STANDUP_TEXT not in str(stopped.value)  # the message carries no content
        raw = await _raw_tmp(conn)
        assert raw["current_standup"] == STANDUP_TEXT  # rolled back: still the original
    finally:
        await conn.execute(text(f"DROP TABLE IF EXISTS {TMP}"))
        await conn.commit()


@pytest.mark.usefixtures("_master_key_env")
async def test_a_row_the_app_resaves_mid_run_is_left_as_the_app_wrote_it(db_session):
    """HOST's and Arch's fix: if the app saves the standup between the backfill's SELECT and its
    UPDATE, the newer (already encrypted) value stands, and the row counts as skipped."""
    conn = await db_session.connection()
    await _temp_table_with_one_plain_row(conn)
    try:
        encryptor = FieldEncryptionService.from_env()
        app_value = MARKER + encryptor.encrypt("the app's newer standup", "x")

        class _AppSavesFirst:
            """Forwards to the real connection; just before the first UPDATE, the 'app' writes."""

            def __init__(self, real):
                self._real, self._fired = real, False

            async def execute(self, stmt, params=None):
                if not self._fired and str(stmt).lstrip().upper().startswith("UPDATE"):
                    self._fired = True
                    await self._real.execute(
                        text(f"UPDATE {TMP} SET current_standup = :v WHERE id = 'p1'"),
                        {"v": app_value},
                    )
                return await self._real.execute(stmt, params or {})

            async def commit(self):
                await self._real.commit()

            async def rollback(self):
                await self._real.rollback()

        skipped: dict[str, int] = {}
        done = await backfill_all(_AppSavesFirst(conn), encryptor, TMP, skipped=skipped)

        assert done["current_standup"] == 0 and skipped == {"current_standup": 1}
        raw = await _raw_tmp(conn)
        assert raw["current_standup"] == app_value  # the newer write stands
        assert all(done[c] == 1 for c in COLUMNS if c != "current_standup")
    finally:
        await conn.execute(text(f"DROP TABLE IF EXISTS {TMP}"))
        await db_session.rollback()


async def test_a_key_the_app_does_not_use_is_refused_before_any_write(db_session, monkeypatch):
    """Condition 2: a value written under the app's key does not decrypt under another key."""
    import base64 as b64
    import os as _os

    conn = await db_session.connection()
    probe = "keyprobe_2621_tmp"
    await conn.execute(text(f"CREATE TEMP TABLE {probe} (v text)"))
    try:
        monkeypatch.setenv("ENCRYPTION_MASTER_KEY", b64.b64encode(_os.urandom(32)).decode())
        app_key = FieldEncryptionService.from_env()
        await conn.execute(
            text(f"INSERT INTO {probe} VALUES (:v)"),
            {"v": MARKER + app_key.encrypt("an app value", "probe.v")},
        )
        assert await verify_key(conn, app_key, (probe, "v", "probe.v")) is True

        monkeypatch.setenv("ENCRYPTION_MASTER_KEY", b64.b64encode(_os.urandom(32)).decode())
        other_key = FieldEncryptionService.from_env()
        with pytest.raises(BackfillStopped) as stopped:
            await verify_key(conn, other_key, (probe, "v", "probe.v"))
        assert "an app value" not in str(stopped.value)
    finally:
        await conn.execute(text(f"DROP TABLE IF EXISTS {probe}"))
        await db_session.rollback()


def test_writing_refuses_without_a_key(monkeypatch):
    monkeypatch.delenv("ENCRYPTION_MASTER_KEY", raising=False)
    with pytest.raises(BackfillStopped):
        require_encryptor()
