"""2622: deleting a conversation removes it for good, in one transaction.

Arch's ruling (2026-12-11): purge at delete; every store is deleted explicitly; an artifact made in
the conversation stays with its source pointer set to null. The census on the issue (corrected the
same day) names the stores, and this file builds one of each around two conversations so a purge of
the first can be read back row by row, with the second as the control.

LAYER: real Postgres (the shared ``db_session`` fixture), the real ``purge_conversation``, and the
rows read back with SQL. Nothing is committed: each test rolls back.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import text

from services.database.conversation_purge import COUNT_NAMES, purge_conversation
from services.database.models import (
    ArtifactDB,
    ConversationalMemoryEntryDB,
    ConversationDB,
    ConversationLinkDB,
    ConversationTurnDB,
    EthicsAuditLogDB,
    SessionActivityDB,
    StandupConversationDB,
)
from services.database.repositories import ConversationRepository

PLANTED = "my manager said the third quarter numbers are wrong and I want to get back at her"


def _decision_details(session_id: str) -> dict:
    """What ``log_ethics_decision`` writes (services/ethics/audit_transparency.py), with the
    planted message text wherever a model's words about the message can sit."""
    return {
        "boundary_type": "harassment",
        "violation_detected": True,
        "explanation": f"The person wrote that {PLANTED}",
        "audit_data": {
            "content_length": len(PLANTED),
            "response_time_ms": 412,
            "session_id": session_id,
            "confidence": 0.87,
            "detector": "semantic",
            "decision_tier": "block",
            "semantic_confidence": 0.87,
            "semantic_reasoning": f"Paraphrase: {PLANTED}",
            "cache_hit": False,
        },
    }


def _id(prefix: str) -> str:
    return f"{prefix}2622_{uuid.uuid4().hex[:12]}"


async def _world(db_session, state: str = "active") -> dict:
    """Conversation A (the one purged) and conversation B (the control), same owner.

    - A has two turns; B has one turn whose parent is A's first turn.
    - Three links: one inside A; one filed under B that points at one of A's turns (it must go, by
      turn id, though its conversation_id is B's); one wholly inside B (it must stay).
    - One session-activity row, one memory entry and one artifact for each conversation.
    - Standups: one given in A by its owner (goes), one whose session id is A's but whose owner
      is someone else (stays: every delete is owner-scoped), one given in B (stays).
    - Ethics audit rows: one for A carrying everything the writers store, with the planted
      message text in each text field; one for B.
    """
    owner = str(uuid.uuid4())
    a, b = _id("ca"), _id("cb")
    for cid, st in ((a, state), (b, "active")):
        db_session.add(
            ConversationDB(id=cid, user_id=owner, session_id=cid, title="t", lifecycle_state=st)
        )
    await db_session.flush()

    a1, a2, b1, b2 = _id("ta"), _id("ta"), _id("tb"), _id("tb")
    db_session.add(ConversationTurnDB(id=a1, conversation_id=a, turn_number=1, user_message="A1"))
    db_session.add(ConversationTurnDB(id=a2, conversation_id=a, turn_number=2, user_message="A2"))
    await db_session.flush()
    db_session.add(
        ConversationTurnDB(id=b1, conversation_id=b, turn_number=1, user_message="B1", parent_id=a1)
    )
    await db_session.flush()

    db_session.add(ConversationTurnDB(id=b2, conversation_id=b, turn_number=2, user_message="B2"))
    await db_session.flush()

    link_in_a, link_b_to_a, link_in_b = _id("la"), _id("lx"), _id("lb")
    db_session.add(
        ConversationLinkDB(
            id=link_in_a, conversation_id=a, source_id=a1, target_id=a2, link_type="follows"
        )
    )
    db_session.add(
        ConversationLinkDB(
            id=link_b_to_a, conversation_id=b, source_id=b1, target_id=a2, link_type="refers"
        )
    )
    db_session.add(
        ConversationLinkDB(
            id=link_in_b, conversation_id=b, source_id=b1, target_id=b2, link_type="follows"
        )
    )

    for cid, tid in ((a, a1), (b, b1)):
        db_session.add(
            SessionActivityDB(
                id=_id("sa"),
                conversation_id=cid,
                owner_id=owner,
                turn_id=tid,
                action_type="issue_created",
                target_ref="owner/repo#1",
            )
        )
        db_session.add(
            ConversationalMemoryEntryDB(
                id=_id("me"),
                user_id=owner,
                conversation_id=cid,
                timestamp=datetime.now(timezone.utc),
                topic_summary="a plain summary",
            )
        )
    art_a, art_b = _id("ar"), _id("ar")
    db_session.add(
        ArtifactDB(id=art_a, owner_id=owner, content="made in A", source_conversation_id=a)
    )
    db_session.add(
        ArtifactDB(id=art_b, owner_id=owner, content="made in B", source_conversation_id=b)
    )
    standup_a, standup_other_owner, standup_b = _id("sa"), _id("so"), _id("sb")
    for sid, session, user in (
        (standup_a, a, owner),
        (standup_other_owner, a, str(uuid.uuid4())),
        (standup_b, b, owner),
    ):
        db_session.add(
            StandupConversationDB(
                id=sid,
                session_id=session,
                user_id=user,
                state="gathering",
                current_standup=f"Yesterday: {PLANTED}",
                turns=[{"role": "user", "content": PLANTED}],
            )
        )
    ethics_a, ethics_a_violation, ethics_b = _id("ea"), _id("ev"), _id("eb")
    db_session.add(
        EthicsAuditLogDB(
            entry_id=ethics_a,
            event_type="ethics_decision",
            timestamp=datetime.now(timezone.utc),
            session_id=a,
            details=_decision_details(a),
        )
    )
    db_session.add(
        EthicsAuditLogDB(
            entry_id=ethics_a_violation,
            event_type="boundary_violation",
            timestamp=datetime.now(timezone.utc),
            session_id=a,
            details={
                "violation_type": "harassment",
                "severity": "high",
                "context_preview": f"{PLANTED[:60]}...",
                "audit_data": {"confidence": 0.91, "a_key_added_later": PLANTED},
            },
        )
    )
    db_session.add(
        EthicsAuditLogDB(
            entry_id=ethics_b,
            event_type="ethics_decision",
            timestamp=datetime.now(timezone.utc),
            session_id=b,
            details=_decision_details(b),
        )
    )
    await db_session.flush()
    return {
        "a": a,
        "standup_a": standup_a,
        "standup_other_owner": standup_other_owner,
        "standup_b": standup_b,
        "ethics_a": ethics_a,
        "ethics_a_violation": ethics_a_violation,
        "ethics_b": ethics_b,
        "b": b,
        "a1": a1,
        "b1": b1,
        "link_in_a": link_in_a,
        "link_b_to_a": link_b_to_a,
        "link_in_b": link_in_b,
        "art_a": art_a,
        "art_b": art_b,
    }


async def _count(db_session, table: str, column: str, value: str) -> int:
    return (
        await db_session.execute(
            text(f"SELECT count(*) FROM {table} WHERE {column} = :v"), {"v": value}
        )
    ).scalar_one()


async def _scalar(db_session, sql: str, value: str):
    return (await db_session.execute(text(sql), {"v": value})).scalar_one_or_none()


CONVERSATION_KEYED = (
    ("conversations", "id"),
    ("conversation_turns", "conversation_id"),
    ("conversation_links", "conversation_id"),
    ("session_activity", "conversation_id"),
    ("conversational_memory_entries", "conversation_id"),
)


async def test_the_purge_removes_every_store_and_leaves_the_other_conversation(db_session):
    try:
        w = await _world(db_session)

        counts = await purge_conversation(db_session, w["a"])

        assert counts == {
            "conversation_links": 2,  # the one in A, and B's link that pointed at A's turn
            "session_activity": 1,
            "turn_parents_cleared": 1,
            "conversational_memory_entries": 1,
            "artifacts_unlinked": 1,
            "standup_conversations": 1,
            "ethics_audit_rows_scrubbed": 2,
            "conversation_turns": 2,
            "conversations": 1,
        }
        assert tuple(counts) == COUNT_NAMES

        for table, column in CONVERSATION_KEYED:
            assert await _count(db_session, table, column, w["a"]) == 0, f"{table} kept A's rows"
        # the link filed under B that pointed at one of A's turns went by turn id
        assert await _count(db_session, "conversation_links", "id", w["link_b_to_a"]) == 0
        assert await _count(db_session, "conversation_links", "id", w["link_in_a"]) == 0

        # the control conversation is whole, minus the pointer into A
        assert await _count(db_session, "conversations", "id", w["b"]) == 1
        assert await _count(db_session, "conversation_turns", "id", w["b1"]) == 1
        assert await _count(db_session, "conversation_links", "id", w["link_in_b"]) == 1
        assert await _count(db_session, "session_activity", "conversation_id", w["b"]) == 1
        assert (
            await _count(db_session, "conversational_memory_entries", "conversation_id", w["b"])
            == 1
        )
        assert (
            await _scalar(
                db_session, "SELECT parent_id FROM conversation_turns WHERE id = :v", w["b1"]
            )
            is None
        )
    finally:
        await db_session.rollback()


async def test_an_artifact_made_in_the_conversation_stays_without_its_source(db_session):
    try:
        w = await _world(db_session)

        await purge_conversation(db_session, w["a"])

        assert await _count(db_session, "artifacts", "id", w["art_a"]) == 1
        assert (
            await _scalar(
                db_session, "SELECT source_conversation_id FROM artifacts WHERE id = :v", w["art_a"]
            )
            is None
        )
        assert (
            await _scalar(
                db_session, "SELECT source_conversation_id FROM artifacts WHERE id = :v", w["art_b"]
            )
            == w["b"]
        )
    finally:
        await db_session.rollback()


async def test_a_conversation_that_does_not_exist_purges_nothing(db_session):
    try:
        w = await _world(db_session)

        assert await purge_conversation(db_session, _id("nope")) is None

        for table, column in CONVERSATION_KEYED:
            assert await _count(db_session, table, column, w["a"]) >= 1
    finally:
        await db_session.rollback()


async def test_only_if_deleted_refuses_a_live_conversation(db_session):
    """The one-off purge of old soft-deleted rows checks the state in the statement that locks the
    row, so a conversation that is not DELETED (or left that state after a count) is untouched."""
    try:
        w = await _world(db_session, state="active")

        assert await purge_conversation(db_session, w["a"], only_if_deleted=True) is None

        for table, column in CONVERSATION_KEYED:
            assert await _count(db_session, table, column, w["a"]) >= 1
        assert (
            await _scalar(
                db_session, "SELECT source_conversation_id FROM artifacts WHERE id = :v", w["art_a"]
            )
            == w["a"]
        )
    finally:
        await db_session.rollback()


async def test_only_if_deleted_purges_a_row_the_old_soft_delete_left(db_session):
    try:
        w = await _world(db_session, state="deleted")

        counts = await purge_conversation(db_session, w["a"], only_if_deleted=True)

        assert counts is not None and counts["conversations"] == 1
        for table, column in CONVERSATION_KEYED:
            assert await _count(db_session, table, column, w["a"]) == 0
        assert await _count(db_session, "conversations", "id", w["b"]) == 1
    finally:
        await db_session.rollback()


async def test_the_repository_delete_returns_none_for_no_such_conversation(db_session):
    try:
        assert await ConversationRepository(db_session).delete_conversation(_id("nope")) is None
    finally:
        await db_session.rollback()


async def test_a_standup_given_in_the_conversation_goes_with_it(db_session):
    """Arch's ruling (2026-12-11): on the chat path the session is the conversation, so the
    standup interview is the person's words in that conversation and is kept nowhere else."""
    try:
        w = await _world(db_session)

        await purge_conversation(db_session, w["a"])

        assert await _count(db_session, "standup_conversations", "id", w["standup_a"]) == 0
        # the same session id under another owner is not this person's row
        assert (
            await _count(db_session, "standup_conversations", "id", w["standup_other_owner"]) == 1
        )
        assert await _count(db_session, "standup_conversations", "id", w["standup_b"]) == 1
    finally:
        await db_session.rollback()


async def _details(db_session, entry_id: str):
    row = (
        await db_session.execute(
            text("SELECT session_id, details FROM ethics_audit_log WHERE entry_id = :v"),
            {"v": entry_id},
        )
    ).one()
    return row[0], row[1]


async def test_ethics_rows_stay_as_a_record_without_the_link_or_the_words(db_session):
    """Arch's ruling and HOST's conditions: the row is kept, ``session_id`` is nulled and
    ``details`` is rebuilt from the keep-list in the same statement. No value left in it contains
    the planted message, including under a key the keep-list has never heard of."""
    import json

    try:
        w = await _world(db_session)

        await purge_conversation(db_session, w["a"])

        session_id, details = await _details(db_session, w["ethics_a"])
        assert session_id is None
        assert details == {
            "boundary_type": "harassment",
            "violation_detected": True,
            "audit_data": {
                "content_length": len(PLANTED),
                "response_time_ms": 412,
                "confidence": 0.87,
                "detector": "semantic",
                "decision_tier": "block",
            },
            "scrubbed": "conversation_deleted",
        }

        session_id, details = await _details(db_session, w["ethics_a_violation"])
        assert session_id is None
        assert details == {
            "violation_type": "harassment",
            "severity": "high",
            "audit_data": {"confidence": 0.91},
            "scrubbed": "conversation_deleted",
        }

        for entry in (w["ethics_a"], w["ethics_a_violation"]):
            _, details = await _details(db_session, entry)
            dumped = json.dumps(details)
            assert PLANTED not in dumped and PLANTED[:30] not in dumped
            assert w["a"] not in dumped  # audit_data.session_id was a second copy of the link

        # the other conversation's row is untouched, words and link included
        session_id, details = await _details(db_session, w["ethics_b"])
        assert session_id == w["b"]
        assert details == _decision_details(w["b"])
    finally:
        await db_session.rollback()
