"""Deleting one conversation for good (issue 2622).

The Terms promise "deleting a conversation for good". Arch's ruling (2622, 2026-12-11): purge at
delete, in one transaction, with no soft state and no scheduled job. Nothing can restore a deleted
conversation, so a window would keep the text and give the person nothing for it.

``PLAN`` is the whole purge, in the order it runs. Every store is removed by an explicit statement:
the purge never depends on a foreign key's ON DELETE rule, so no migration is needed and a model
that loses its cascade does not leave rows behind.

``ALLOW_LIST`` names each column the census finds that the purge deliberately does not touch, with
the reason. ``TestConversationPurgeCensus2622`` (tests/test_architecture_enforcement.py) fails when
a model gains a column that could hold a conversation or turn id and is in neither.

The caller owns the check that the conversation belongs to the person asking (the route does it at
the data layer) and owns the commit: nothing here commits, so the purge is one transaction with
whatever the caller does around it.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple, cast

from sqlalchemy import CursorResult, String, delete, or_, select, text, update
from sqlalchemy import cast as sql_cast
from sqlalchemy.ext.asyncio import AsyncSession

from services.shared_types import ConversationLifecycleState

# (table.column, what the purge does with it). The census test reads this; the statements in
# ``purge_conversation`` below are what it describes, in the same order.
PLAN: Tuple[Tuple[str, str], ...] = (
    ("conversation_links.conversation_id", "delete the row"),
    ("conversation_links.source_id", "delete the row (the id is one of this conversation's turns)"),
    ("conversation_links.target_id", "delete the row (the id is one of this conversation's turns)"),
    ("session_activity.conversation_id", "delete the row"),
    ("session_activity.turn_id", "the row goes by its conversation_id"),
    ("conversation_turns.parent_id", "set to null on a turn in another conversation"),
    ("conversational_memory_entries.conversation_id", "delete the row"),
    ("artifacts.source_conversation_id", "set to null; the artifact is the person's and stays"),
    ("standup_conversations.session_id", "delete the row (a standup given in this conversation)"),
    ("ethics_audit_log.session_id", "set to null and rebuild details from the keep-list"),
    ("conversation_turns.conversation_id", "delete the row"),
    ("conversations.session_id", "the row itself"),
    ("conversations.id", "delete the row, last"),
)

# On the chat path the conversation's id is also the session id (the route saves each turn with
# ``conversation_id=session_id``), so a column named ``session_id`` can hold a conversation id.
# The first census went by the name ``conversation_id`` and missed that whole family.

# ethics_audit_log (Arch's ruling and HOST's custody conditions, 2026-12-11): the row is the
# record that a check or a refusal happened, so it stays; what it says about the message goes.
# ``details`` is REBUILT from these keys, never stripped of named ones, so a key added to the
# writer later is dropped until someone adds it here on purpose. None of these derive from the
# message's text. Dropped today: ``explanation``, ``context_preview`` and
# ``audit_data.semantic_reasoning`` (a model's words about the message), and
# ``audit_data.session_id`` (the link).
ETHICS_DETAILS_KEEP: Tuple[str, ...] = (
    "boundary_type",
    "violation_detected",
    "violation_type",
    "severity",
)
ETHICS_AUDIT_DATA_KEEP: Tuple[str, ...] = (
    "confidence",
    "detector",
    "decision_tier",
    "response_time_ms",
    "content_length",
)

# column -> why the purge leaves it alone. A reason is a sentence, not a word.
ALLOW_LIST: Dict[str, str] = {
    "audit_logs.session_id": (
        "the record that an action happened; the only session id any caller of the audit "
        "logger passes is a sign-in token's own claim (the token refresh), never the chat's, so "
        "the column never holds a conversation's id (pinned by the census test)"
    ),
    "feedback.session_id": (
        "holds the literal api-<account id>, never a conversation id: the one route that "
        "writes feedback builds it from the signed-in account (pinned by the census test)"
    ),
    "knowledge_nodes.session_id": (
        "holds the account id, never a conversation id: the write route (removed, issue 2712) "
        "passed the signed-in account and the to-do service passes the to-do's owner "
        "(pinned by the census test)"
    ),
    "knowledge_edges.session_id": (
        "holds the account id, never a conversation id: the write route (removed, issue 2712) "
        "passed the signed-in account and the to-do service passes none, so it takes the "
        "source node's value (pinned)"
    ),
    "feedback.conversation_context": (
        "never written: FeedbackService.capture_feedback has one caller, the feedback route, "
        "which never passes it, so every row stores an empty object (pinned by the census test); "
        "feedback is the person's own words and is erased with the account"
    ),
}

# The counts ``purge_conversation`` returns, in the order the statements run.
COUNT_NAMES: Tuple[str, ...] = (
    "conversation_links",
    "session_activity",
    "turn_parents_cleared",
    "conversational_memory_entries",
    "artifacts_unlinked",
    "standup_conversations",
    "ethics_audit_rows_scrubbed",
    "conversation_turns",
    "conversations",
)


def planned_columns() -> set[str]:
    return {column for column, _ in PLAN}


def _keep(source: str, keys: Tuple[str, ...]) -> str:
    """``jsonb_build_object`` of ``keys`` read from the jsonb expression ``source``."""
    return "jsonb_build_object(" + ", ".join(f"'{k}', {source} -> '{k}'" for k in keys) + ")"


# Issue 2710. A row is a conversation's by its column, or, for a decision row whose column is
# empty, by the id stored inside ``details``. The erase step for this table
# (services/account_data/owner_inventory.py) spells the same three conditions; a test pins that
# the two agree.
ETHICS_DECISION_EVENT = "ethics_decision"
ETHICS_STORED_LINK = "details -> 'audit_data' ->> 'session_id'"
ETHICS_ROWS_OF_CONVERSATION = (
    "(session_id = :conversation_id OR (session_id IS NULL "
    f"AND event_type = '{ETHICS_DECISION_EVENT}' "
    f"AND {ETHICS_STORED_LINK} = :conversation_id))"
)

# One statement: the link and the text go together, so a row is never scrubbed with its link
# still on it, or unlinked with the text still in it (HOST's condition 2). A key the row never
# had becomes a JSON null and is stripped, so the rebuilt object holds only what was there.
_SCRUB_ETHICS_ROWS = text(
    "UPDATE ethics_audit_log SET session_id = NULL, details = jsonb_strip_nulls("
    + _keep("details", ETHICS_DETAILS_KEEP)
    + " || jsonb_build_object('audit_data', "
    + _keep("(details -> 'audit_data')", ETHICS_AUDIT_DATA_KEEP)
    + ", 'scrubbed', 'conversation_deleted')) WHERE "
    + ETHICS_ROWS_OF_CONVERSATION
)


async def purge_conversation(
    session: AsyncSession,
    conversation_id: str,
    *,
    only_if_deleted: bool = False,
) -> Optional[Dict[str, int]]:
    """Remove one conversation and everything that hangs off it. Does not commit.

    Returns the number of rows each statement touched, keyed by ``COUNT_NAMES``, or ``None`` when
    there is no such conversation.

    ``only_if_deleted`` is for the one-off purge of rows a person deleted before 2622: the
    conversation row is locked and checked in the same statement, so a conversation that is not in
    the DELETED state (or left it since a count was read) is not purged and ``None`` comes back.

    The row lock (``FOR UPDATE``) also makes a turn being saved to this conversation wait: it then
    fails on its foreign key instead of outliving the conversation.
    """
    from services.database.models import (
        ArtifactDB,
        ConversationalMemoryEntryDB,
        ConversationDB,
        ConversationLinkDB,
        ConversationTurnDB,
        SessionActivityDB,
        StandupConversationDB,
    )

    lock = select(ConversationDB.user_id).where(ConversationDB.id == conversation_id)
    if only_if_deleted:
        lock = lock.where(
            ConversationDB.lifecycle_state == ConversationLifecycleState.DELETED.value
        )
    locked = (await session.execute(lock.with_for_update())).first()
    if locked is None:
        return None
    owner = str(locked[0])

    turn_ids = select(ConversationTurnDB.id).where(
        ConversationTurnDB.conversation_id == conversation_id
    )
    no_sync = {"synchronize_session": False}
    counts: Dict[str, int] = {}

    # Links first: they point at turns (source_id, target_id) and at the conversation.
    result = await session.execute(
        delete(ConversationLinkDB)
        .where(
            or_(
                ConversationLinkDB.conversation_id == conversation_id,
                ConversationLinkDB.source_id.in_(turn_ids),
                ConversationLinkDB.target_id.in_(turn_ids),
            )
        )
        .execution_options(**no_sync)
    )
    counts["conversation_links"] = result.rowcount

    result = await session.execute(
        delete(SessionActivityDB)
        .where(SessionActivityDB.conversation_id == conversation_id)
        .execution_options(**no_sync)
    )
    counts["session_activity"] = result.rowcount

    # A turn in ANOTHER conversation whose parent is one of these turns keeps its own text and
    # loses the pointer. (This conversation's own turns are deleted below.)
    result = await session.execute(
        update(ConversationTurnDB)
        .where(
            ConversationTurnDB.parent_id.in_(turn_ids),
            ConversationTurnDB.conversation_id != conversation_id,
        )
        .values(parent_id=None)
        .execution_options(**no_sync)
    )
    counts["turn_parents_cleared"] = result.rowcount

    result = await session.execute(
        delete(ConversationalMemoryEntryDB)
        .where(ConversationalMemoryEntryDB.conversation_id == conversation_id)
        .execution_options(**no_sync)
    )
    counts["conversational_memory_entries"] = result.rowcount

    result = await session.execute(
        update(ArtifactDB)
        .where(ArtifactDB.source_conversation_id == conversation_id)
        .values(source_conversation_id=None)
        .execution_options(**no_sync)
    )
    counts["artifacts_unlinked"] = result.rowcount

    # A standup given in this conversation is the person's own answers, kept nowhere else: the
    # row goes. The session id is the conversation's id; the owner is checked as well, like
    # every other delete here is scoped. A standup started outside chat never matches.
    result = await session.execute(
        delete(StandupConversationDB)
        .where(
            StandupConversationDB.session_id == conversation_id,
            or_(
                StandupConversationDB.user_id == owner,
                sql_cast(StandupConversationDB.owner_id, String) == owner,
            ),
        )
        .execution_options(**no_sync)
    )
    counts["standup_conversations"] = result.rowcount

    # The ethics record stays; the link and anything said about the message go. Matched on the
    # session id alone: these rows are written without a user id, and the id is a UUID.
    scrubbed = cast(
        "CursorResult[Any]",
        await session.execute(_SCRUB_ETHICS_ROWS, {"conversation_id": conversation_id}),
    )
    counts["ethics_audit_rows_scrubbed"] = scrubbed.rowcount

    result = await session.execute(
        delete(ConversationTurnDB)
        .where(ConversationTurnDB.conversation_id == conversation_id)
        .execution_options(**no_sync)
    )
    counts["conversation_turns"] = result.rowcount

    result = await session.execute(
        delete(ConversationDB)
        .where(ConversationDB.id == conversation_id)
        .execution_options(**no_sync)
    )
    counts["conversations"] = result.rowcount

    return counts
