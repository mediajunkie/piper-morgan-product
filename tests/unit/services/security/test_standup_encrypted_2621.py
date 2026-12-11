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
    backfill_all,
    count_plaintext,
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


@pytest.mark.usefixtures("_master_key_env")
async def test_the_backfill_converts_old_plaintext_rows_once_and_the_count_reads_zero(db_session):
    """Rows written before 2621 are plain; the backfill encrypts them in place, a re-run converts
    nothing, each value decrypts to the original, and the names-only count is 0 on all five.

    Runs against a TEMP copy of the table (visible to this connection only), so the shared test
    database's other standup rows are never touched by this test's throwaway key.
    """
    tmp = "standup_conv_2621_tmp"
    plain = {
        "turns": [{"user_message": TURN_TEXT, "assistant_response": REPLY_TEXT}],
        "context": {"calendar_events": [{"title": EVENT_TITLE}]},
        "standup_versions": [OLD_VERSION],
        "partial_capture": {"yesterday": [], "today": [], "blockers": [{"display": BLOCKER}]},
    }
    conn = await db_session.connection()
    await conn.execute(
        text(f"CREATE TEMP TABLE {tmp} (LIKE standup_conversations INCLUDING DEFAULTS)")
    )
    try:
        await conn.execute(
            text(
                f"INSERT INTO {tmp} (id, session_id, user_id, state, preferences, "
                "current_standup, standup_versions, turns, context, partial_capture, "
                "created_at, updated_at) VALUES ('p1', 's', 'u', 'initiated', '{}'::jsonb, :cs, "
                "CAST(:sv AS jsonb), CAST(:t AS jsonb), CAST(:c AS jsonb), CAST(:pc AS jsonb), "
                "now(), now())"
            ),
            {
                "cs": STANDUP_TEXT,
                "sv": json.dumps(plain["standup_versions"]),
                "t": json.dumps(plain["turns"]),
                "c": json.dumps(plain["context"]),
                "pc": json.dumps(plain["partial_capture"]),
            },
        )

        assert await count_plaintext(conn, tmp) == {c: 1 for c in COLUMNS}

        encryptor = FieldEncryptionService.from_env()
        assert await backfill_all(conn, encryptor, tmp) == {c: 1 for c in COLUMNS}
        assert await count_plaintext(conn, tmp) == {c: 0 for c in COLUMNS}
        assert await backfill_all(conn, encryptor, tmp) == {c: 0 for c in COLUMNS}

        cols = ", ".join(f'"{c}"::text' for c in COLUMNS)
        raw = dict(zip(COLUMNS, (await conn.execute(text(f"SELECT {cols} FROM {tmp}"))).one()))
        joined = " ".join(raw.values())
        for phrase in (TURN_TEXT, REPLY_TEXT, STANDUP_TEXT, OLD_VERSION, EVENT_TITLE, BLOCKER):
            assert phrase not in joined

        contexts = dict(TEXT_TARGETS + JSON_TARGETS)
        token = raw["current_standup"]
        assert encryptor.decrypt(token[len(MARKER) :], contexts["current_standup"]) == STANDUP_TEXT
        for column, original in plain.items():
            token = json.loads(raw[column])  # a JSON string holding the marker and token
            assert json.loads(encryptor.decrypt(token[len(MARKER) :], contexts[column])) == original
    finally:
        await conn.execute(text(f"DROP TABLE IF EXISTS {tmp}"))
        await db_session.rollback()
