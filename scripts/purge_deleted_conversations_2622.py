"""2622 one-off: purge the conversations a person deleted before deleting meant "for good".

Concept: docs/internal/architecture/current/data-model.md

Until 2622 the delete was a soft delete: the row moved to ``lifecycle_state = 'deleted'`` and its
turns, summary and derived rows stayed. Each such row is a conversation a person asked to delete.
Since 2622 the app purges at delete (``services/database/conversation_purge.py``); this script
applies the same purge to the rows the old delete left. Arch's ruling and HOST's conditions
(issue 2622, 2026-12-11):

1. **Count-only by default.** With no flag it prints how many conversations are in DELETED and how
   many rows hang off them in each store, and writes nothing. Purging needs ``--write``.
2. **Numbers only.** Output is names and counts. No id, title or text is printed. An error prints
   its class only, since a message can echo a value.
3. **The state is checked inside the purge.** Each conversation's row is locked and tested for
   DELETED in the same statement (``only_if_deleted=True``), so a conversation that left that state
   after the count is skipped and counted as skipped, never purged.
4. **One transaction per conversation.** A failure rolls that conversation back, stops the run and
   exits 1; conversations purged before it stay purged, and a re-run picks up the rest.
5. **Reads back.** After ``--write`` it counts again; the DELETED count should read 0. The two
   ethics lines are NOT read back that way: once the conversations are gone and the scrub has
   nulled ``session_id``, a count keyed on the deleted set reads 0 whatever happened (HOST's read,
   01M9KRSPKR). The check that can fail is ``SCRUB_CHECKS``: every scrubbed ethics row in the
   table, and how many of them still hold text (must be 0).
6. **Count first, then HOST's go.** ``--write`` has no undo. xian runs the count and sends HOST
   the numbers as printed; HOST answers go or hold before ``--write``.
7. **Runs on beta by xian's hand** (through Exec), after HOST's read. It makes no outbound call.

    POSTGRES_PORT=5433 venv/bin/python -m scripts.purge_deleted_conversations_2622
    POSTGRES_PORT=5433 venv/bin/python -m scripts.purge_deleted_conversations_2622 --write

On beta:

    fly ssh console -a piper-morgan -C "python -m scripts.purge_deleted_conversations_2622"

The database comes from ``DATABASE_URL`` when set (as on beta), else the ``POSTGRES_*`` variables.
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from services.database.conversation_purge import (
    COUNT_NAMES,
    ETHICS_DECISION_EVENT,
    ETHICS_STORED_LINK,
    purge_conversation,
)
from services.database.session_factory import _get_database_url
from services.shared_types import ConversationLifecycleState

DELETED = ConversationLifecycleState.DELETED.value
_IDS = "SELECT id FROM conversations WHERE lifecycle_state = :deleted"
# Issue 2710: counted by the same pair the purge scrubs by (the row's column, or for an older
# decision row the id stored inside it), so a check and a scrub cannot disagree.
_ETHICS_OF_DELETED = (
    f"(session_id IN ({_IDS}) OR (session_id IS NULL "
    f"AND event_type = '{ETHICS_DECISION_EVENT}' AND {ETHICS_STORED_LINK} IN ({_IDS})))"
)

# name -> a count of rows hanging off DELETED conversations. Counts only; every query is a SELECT.
COUNT_QUERIES = [
    (
        "conversations.deleted",
        "SELECT count(*) FROM conversations WHERE lifecycle_state = :deleted",
    ),
    (
        "conversation_turns.of_deleted",
        f"SELECT count(*) FROM conversation_turns WHERE conversation_id IN ({_IDS})",
    ),
    (
        "conversational_memory_entries.of_deleted",
        f"SELECT count(*) FROM conversational_memory_entries WHERE conversation_id IN ({_IDS})",
    ),
    (
        "conversation_links.of_deleted",
        f"SELECT count(*) FROM conversation_links WHERE conversation_id IN ({_IDS})",
    ),
    (
        "session_activity.of_deleted",
        f"SELECT count(*) FROM session_activity WHERE conversation_id IN ({_IDS})",
    ),
    (
        "artifacts.sourced_from_deleted",
        f"SELECT count(*) FROM artifacts WHERE source_conversation_id IN ({_IDS})",
    ),
    (
        "standup_conversations.of_deleted",
        "SELECT count(*) FROM standup_conversations s WHERE EXISTS (SELECT 1 FROM conversations c "
        "WHERE c.lifecycle_state = :deleted AND c.id = s.session_id AND "
        "(s.user_id = c.user_id OR s.owner_id::text = c.user_id))",
    ),
    (
        "ethics_audit_log.of_deleted",
        f"SELECT count(*) FROM ethics_audit_log WHERE {_ETHICS_OF_DELETED}",
    ),
    # HOST's condition 5: after --write this must read 0. Before it, it is the measure of how
    # many rows of deleted conversations hold a model's words about a message.
    (
        "ethics_audit_log.of_deleted_with_reasoning",
        f"SELECT count(*) FROM ethics_audit_log WHERE {_ETHICS_OF_DELETED} AND ("
        "coalesce(details ->> 'explanation', '') <> '' OR "
        "coalesce(details ->> 'context_preview', '') <> '' OR "
        "coalesce(details -> 'audit_data' ->> 'semantic_reasoning', '') <> '')",
    ),
]


# After --write (HOST's condition 5). These do not depend on the deleted set, which the purge
# empties: they read every ethics row that carries the scrub's marker. ``scrubbed_rows`` is all
# such rows in the table (this run's and any from deletes in the app since 2622), to set beside
# ``removed.ethics_audit_rows_scrubbed``; ``scrubbed_rows_still_holding_text`` must read 0.
_SCRUBBED = "details ->> 'scrubbed' = 'conversation_deleted'"
SCRUB_CHECKS = [
    ("ethics_audit_log.scrubbed_rows", f"SELECT count(*) FROM ethics_audit_log WHERE {_SCRUBBED}"),
    (
        "ethics_audit_log.scrubbed_rows_still_holding_text",
        f"SELECT count(*) FROM ethics_audit_log WHERE {_SCRUBBED} AND ("
        "session_id IS NOT NULL OR "
        # A scrubbed row keeps no stored id, so nothing can find it by its conversation
        # afterwards. That is intended: it then holds no text (Arch, issue 2710).
        f"coalesce({ETHICS_STORED_LINK}, '') <> '' OR "
        "coalesce(details ->> 'explanation', '') <> '' OR "
        "coalesce(details ->> 'context_preview', '') <> '' OR "
        "coalesce(details -> 'audit_data' ->> 'semantic_reasoning', '') <> '')",
    ),
]
_NOT_READ_BACK = ("ethics_audit_log.of_deleted", "ethics_audit_log.of_deleted_with_reasoning")


async def scrub_checks(session: AsyncSession) -> dict[str, int]:
    return {name: (await session.execute(text(sql))).scalar_one() for name, sql in SCRUB_CHECKS}


async def count_deleted(session: AsyncSession) -> dict[str, int]:
    out: dict[str, int] = {}
    for name, sql in COUNT_QUERIES:
        out[name] = (await session.execute(text(sql), {"deleted": DELETED})).scalar_one()
    return out


async def purge_all_deleted(session: AsyncSession) -> dict[str, int]:
    """Purge every conversation in DELETED, one transaction each. Returns totals per store plus
    ``purged`` and ``skipped_no_longer_deleted``. Raises on the first failure, after rolling that
    conversation back."""
    ids = [row[0] for row in (await session.execute(text(_IDS), {"deleted": DELETED})).fetchall()]
    totals = {name: 0 for name in COUNT_NAMES}
    totals["purged"] = 0
    totals["skipped_no_longer_deleted"] = 0
    for conversation_id in ids:
        try:
            counts = await purge_conversation(session, conversation_id, only_if_deleted=True)
            if counts is None:  # no row matched, so no lock is held and nothing was written
                totals["skipped_no_longer_deleted"] += 1
                continue
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        for name in COUNT_NAMES:
            totals[name] += counts[name]
        totals["purged"] += 1
    return totals


async def _main(write: bool) -> int:
    engine = create_async_engine(
        _get_database_url(), pool_size=1, max_overflow=0, hide_parameters=True
    )
    try:
        async with async_sessionmaker(engine, expire_on_commit=False)() as session:
            for name, n in (await count_deleted(session)).items():
                print(f"{name}: {n}")
            await session.rollback()
            if not write:
                print("count only: nothing written (pass --write to purge)")
                return 0
            totals = await purge_all_deleted(session)
            for name, n in totals.items():
                print(f"removed.{name}: {n}" if name in COUNT_NAMES else f"{name}: {n}")
            for name, n in (await count_deleted(session)).items():
                if name not in _NOT_READ_BACK:  # vacuous after a purge; see SCRUB_CHECKS
                    print(f"after.{name}: {n}")
            checks = await scrub_checks(session)
            for name, n in checks.items():
                print(f"after.{name}: {n}")
            if checks["ethics_audit_log.scrubbed_rows_still_holding_text"] != 0:
                print("STOPPED: a scrubbed ethics row still holds text or its link")
                return 1
            return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Purge conversations left in DELETED by the old soft delete (count by default)"
    )
    parser.add_argument("--write", action="store_true", help="purge; without it, count only")
    args = parser.parse_args()
    try:
        sys.exit(asyncio.run(_main(args.write)))
    except Exception as exc:  # the class only: a message can echo a value
        print(f"error {type(exc).__name__}: stopped; the conversation in hand was rolled back")
        sys.exit(1)
