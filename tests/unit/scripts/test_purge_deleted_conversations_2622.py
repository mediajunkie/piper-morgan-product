"""2622 one-off: the purge of conversations the old soft delete left in DELETED.

LAYER: real Postgres (the shared ``db_session`` fixture) and the script's own functions. The
script commits once per conversation; here ``commit`` is replaced by ``flush`` so the test's rows,
and any DELETED rows already in the test database, come back with the rollback.
"""

from __future__ import annotations

import re
import uuid

from sqlalchemy import text

from scripts.purge_deleted_conversations_2622 import (
    COUNT_QUERIES,
    SCRUB_CHECKS,
    count_deleted,
    purge_all_deleted,
    scrub_checks,
)
from services.database.conversation_purge import COUNT_NAMES
from services.database.models import ConversationDB, ConversationTurnDB


def _id(prefix: str) -> str:
    return f"{prefix}2622s_{uuid.uuid4().hex[:12]}"


async def _conversation(db_session, state: str, turns: int) -> str:
    cid = _id("c")
    db_session.add(
        ConversationDB(
            id=cid, user_id=str(uuid.uuid4()), session_id=cid, title="t", lifecycle_state=state
        )
    )
    await db_session.flush()
    for n in range(turns):
        db_session.add(
            ConversationTurnDB(
                id=_id("t"), conversation_id=cid, turn_number=n + 1, user_message="m"
            )
        )
    await db_session.flush()
    return cid


async def _exists(db_session, cid: str) -> bool:
    return (
        await db_session.execute(
            text("SELECT count(*) FROM conversations WHERE id = :v"), {"v": cid}
        )
    ).scalar_one() == 1


def test_every_count_query_selects_a_count_and_writes_nothing():
    for name, sql in COUNT_QUERIES + SCRUB_CHECKS:
        assert sql.upper().startswith("SELECT COUNT(*) FROM"), name
        assert not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", sql.upper()), name


async def test_count_sees_deleted_conversations_and_their_turns_only(db_session):
    try:
        before = await count_deleted(db_session)
        await _conversation(db_session, "deleted", turns=3)
        await _conversation(db_session, "active", turns=5)
        await _conversation(db_session, "archived", turns=2)

        after = await count_deleted(db_session)

        assert after["conversations.deleted"] == before["conversations.deleted"] + 1
        assert after["conversation_turns.of_deleted"] == before["conversation_turns.of_deleted"] + 3
        assert set(after) == {name for name, _ in COUNT_QUERIES}
    finally:
        await db_session.rollback()


async def test_write_purges_deleted_and_leaves_active_and_archived(db_session, monkeypatch):
    monkeypatch.setattr(db_session, "commit", db_session.flush)
    try:
        gone = await _conversation(db_session, "deleted", turns=3)
        active = await _conversation(db_session, "active", turns=5)
        archived = await _conversation(db_session, "archived", turns=2)
        before = await count_deleted(db_session)

        totals = await purge_all_deleted(db_session)

        assert totals["purged"] == before["conversations.deleted"]
        assert totals["skipped_no_longer_deleted"] == 0
        assert totals["conversations"] == before["conversations.deleted"]
        assert totals["conversation_turns"] == before["conversation_turns.of_deleted"]
        assert set(totals) == set(COUNT_NAMES) | {"purged", "skipped_no_longer_deleted"}

        assert not await _exists(db_session, gone)
        assert await _exists(db_session, active)
        assert await _exists(db_session, archived)
        after = await count_deleted(db_session)
        assert all(n == 0 for n in after.values()), after
    finally:
        await db_session.rollback()


async def _ethics_row(db_session, session_id, details) -> str:
    from datetime import datetime, timezone

    from services.database.models import EthicsAuditLogDB

    entry_id = _id("e")
    db_session.add(
        EthicsAuditLogDB(
            entry_id=entry_id,
            event_type="ethics_decision",
            timestamp=datetime.now(timezone.utc),
            session_id=session_id,
            details=details,
        )
    )
    await db_session.flush()
    return entry_id


async def test_the_after_check_counts_scrubbed_rows_and_can_fail(db_session, monkeypatch):
    """HOST's read (01M9KRSPKR): an after-count keyed on the deleted set reads 0 whatever the
    scrub did. ``scrub_checks`` reads every row carrying the marker. A purge moves
    ``scrubbed_rows`` up by the rows it scrubbed and leaves ``still_holding_text`` at 0; a row
    that carries the marker and still has text is counted, so the check is able to fail."""
    monkeypatch.setattr(db_session, "commit", db_session.flush)
    try:
        gone = await _conversation(db_session, "deleted", turns=1)
        await _ethics_row(
            db_session,
            gone,
            {
                "boundary_type": "harassment",
                "explanation": "words about the message",
                "audit_data": {"confidence": 0.9, "semantic_reasoning": "more words"},
            },
        )
        before = await scrub_checks(db_session)

        totals = await purge_all_deleted(db_session)

        after = await scrub_checks(db_session)
        assert totals["ethics_audit_rows_scrubbed"] >= 1
        assert (
            after["ethics_audit_log.scrubbed_rows"]
            == before["ethics_audit_log.scrubbed_rows"] + totals["ethics_audit_rows_scrubbed"]
        )
        assert after["ethics_audit_log.scrubbed_rows_still_holding_text"] == 0

        # a row that says it was scrubbed and was not: the check sees it
        await _ethics_row(
            db_session,
            None,
            {"scrubbed": "conversation_deleted", "explanation": "left behind"},
        )
        assert (await scrub_checks(db_session))[
            "ethics_audit_log.scrubbed_rows_still_holding_text"
        ] == 1
    finally:
        await db_session.rollback()
