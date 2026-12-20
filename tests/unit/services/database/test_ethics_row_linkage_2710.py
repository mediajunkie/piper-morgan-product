"""2710: an ethics decision row carries its conversation and its account on its own columns,
and a decision row whose columns are empty is still matched by the id stored inside it.

Arch's and HOST's conditions (2026-12-18): the enforcer passes both ids and the row gets them;
the purge and the erase match an empty-column decision row by its stored id, and only that kind
of row; another conversation's row of the same shape is untouched; the check script counts by
the same pair the purge scrubs by.

LAYER: the enforcer and the logger with a captured repository entry (no database), then real
Postgres (the shared ``db_session`` fixture) with the real ``purge_conversation`` and the erase
plan's own ``where`` text, rows read back with SQL. Nothing is committed: each test rolls back.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import text

from services.account_data import owner_inventory as inv
from services.database import conversation_purge as purge
from services.database.conversation_purge import purge_conversation
from services.database.models import EthicsAuditLogDB
from services.ethics.boundary_enforcer_refactored import BoundaryEnforcer
from tests.unit.services.database.test_conversation_purge_2622 import (
    PLANTED,
    _decision_details,
    _details,
    _id,
    _world,
)

# --- the writer: enforcer -> logger -> row --------------------------------------------------


async def _row_written_for(session_id, context):
    """Run the enforcer with no detector and return the DB row its audit entry becomes."""
    captured = {}

    class _FakeRepo:
        def __init__(self, session):
            pass

        async def add(self, entry):
            captured["entry"] = entry

    class _FakeSession:
        async def commit(self):
            pass

    class _FakeFactory:
        @staticmethod
        def session_scope():
            class _Ctx:
                async def __aenter__(self_inner):
                    return _FakeSession()

                async def __aexit__(self_inner, *args):
                    return None

            return _Ctx()

    with (
        patch("services.database.repositories.EthicsAuditRepository", _FakeRepo),
        patch("services.database.session_factory.AsyncSessionFactory", _FakeFactory),
    ):
        await BoundaryEnforcer(enable_semantic=False).enforce_boundaries(
            message="what is on my list today", session_id=session_id, context=context
        )
    return EthicsAuditLogDB.from_domain(captured["entry"])


@pytest.mark.asyncio
async def test_a_decision_row_carries_its_conversation_and_its_account():
    account = uuid.uuid4()
    row = await _row_written_for("conv-2710", {"source": "test", "user_id": str(account)})
    assert row.event_type == purge.ETHICS_DECISION_EVENT
    assert row.session_id == "conv-2710"
    assert row.user_id == account
    # the id inside the details is the same one, so the two ways of finding the row agree
    assert row.details["audit_data"]["session_id"] == "conv-2710"


@pytest.mark.asyncio
async def test_a_principal_that_is_not_an_account_leaves_the_account_column_empty():
    row = await _row_written_for("conv-2710", {"source": "test", "user_id": "U0123SLACK"})
    assert row.session_id == "conv-2710"
    assert row.user_id is None


@pytest.mark.asyncio
async def test_the_placeholder_session_never_reaches_the_column():
    row = await _row_written_for(None, {"source": "test"})
    assert row.session_id is None
    assert row.details["audit_data"]["session_id"] == "no-session"  # label renamed, 2725


# --- the readers: purge, erase, check script ------------------------------------------------


async def _older_rows(db_session, w) -> dict:
    """Rows around ``_world``'s two conversations, each with an empty session column."""
    rows = {
        # a decision row for A whose only link is the stored id: the purge must reach it
        "old_a": ("ethics_decision", None, _decision_details(w["a"])),
        # the same shape for B, the control conversation: untouched
        "old_b": ("ethics_decision", None, _decision_details(w["b"])),
        # another kind of row that happens to store A's id: not a decision, so untouched
        "filter_a": (
            "output_filter_decision",
            None,
            {"session_id": w["a"], "audit_data": {"session_id": w["a"]}, "surface": "chat"},
        ),
        # a decision row from the other producer: its column is set, and it stores no id
        "graph_row": (
            "ethics_decision",
            "graph-scope-2710",
            {
                "boundary_type": "privacy_filter",
                "violation_detected": True,
                "explanation": "KG node create filtered",
                "audit_data": {"source": "kg_privacy_filter", "action": "filtered"},
            },
        ),
    }
    ids = {}
    for name, (event_type, session_id, details) in rows.items():
        ids[name] = _id("e2710")
        db_session.add(
            EthicsAuditLogDB(
                entry_id=ids[name],
                event_type=event_type,
                timestamp=datetime.now(timezone.utc),
                session_id=session_id,
                details=details,
            )
        )
    await db_session.flush()
    return {name: (ids[name], rows[name]) for name in rows}


async def test_the_purge_scrubs_a_decision_row_found_by_its_stored_id(db_session):
    try:
        w = await _world(db_session)
        older = await _older_rows(db_session, w)

        counts = await purge_conversation(db_session, w["a"])

        # _world's two rows for A, and the older one
        assert counts["ethics_audit_rows_scrubbed"] == 3

        session_id, details = await _details(db_session, older["old_a"][0])
        assert session_id is None
        assert details["scrubbed"] == "conversation_deleted"
        dumped = json.dumps(details)
        assert PLANTED not in dumped and PLANTED[:30] not in dumped
        assert w["a"] not in dumped
        assert "explanation" not in details
        assert "session_id" not in details["audit_data"]

        for name in ("old_b", "filter_a", "graph_row"):
            entry_id, (_, was_session, was_details) = older[name]
            session_id, details = await _details(db_session, entry_id)
            assert session_id == was_session, name
            assert details == was_details, name
    finally:
        await db_session.rollback()


async def test_the_erase_step_matches_the_persons_rows_and_no_one_elses(db_session):
    """The erase plan's own ``where`` for this table, run as a SELECT: the account's rows by
    column, its conversations' rows by column, and an older decision row by its stored id."""
    try:
        w = await _world(db_session)
        older = await _older_rows(db_session, w)
        person, someone_else = uuid.uuid4(), uuid.uuid4()
        by_account, others = _id("e2710"), _id("e2710")
        for entry_id, account in ((by_account, person), (others, someone_else)):
            db_session.add(
                EthicsAuditLogDB(
                    entry_id=entry_id,
                    event_type="output_filter_decision",
                    timestamp=datetime.now(timezone.utc),
                    user_id=account,
                    details={"surface": "chat"},
                )
            )
        await db_session.flush()

        (step,) = [s for s in inv.PLAN if s.table == "ethics_audit_log"]
        found = {
            r[0]
            for r in await db_session.execute(
                text(f"SELECT entry_id FROM ethics_audit_log WHERE {step.where}"),
                # the person's conversations are A only: B stands for another account's
                {"uid": str(person), "conv_ids": [w["a"]]},
            )
        }
        planted = {
            w["ethics_a"],
            w["ethics_a_violation"],
            w["ethics_b"],
            by_account,
            others,
            *(entry_id for entry_id, _ in older.values()),
        }
        assert found & planted == {
            w["ethics_a"],
            w["ethics_a_violation"],
            older["old_a"][0],
            by_account,
        }
    finally:
        await db_session.rollback()


def test_the_purge_and_the_erase_spell_the_same_three_conditions():
    for sql in (purge.ETHICS_ROWS_OF_CONVERSATION, inv.ETHICS_OLD_ROWS_OF_CONVS):
        assert "session_id IS NULL" in sql
        assert f"event_type = '{purge.ETHICS_DECISION_EVENT}'" in sql
        assert purge.ETHICS_STORED_LINK in sql
    assert str(purge._SCRUB_ETHICS_ROWS).endswith(purge.ETHICS_ROWS_OF_CONVERSATION)


def test_the_check_script_counts_by_the_pair_the_purge_scrubs_by():
    import importlib

    script = importlib.import_module("scripts.purge_deleted_conversations_2622")
    queries = dict(script.COUNT_QUERIES)
    for name in ("ethics_audit_log.of_deleted", "ethics_audit_log.of_deleted_with_reasoning"):
        assert script._ETHICS_OF_DELETED in queries[name], name
    for part in ("session_id IS NULL", purge.ETHICS_DECISION_EVENT, purge.ETHICS_STORED_LINK):
        assert part in script._ETHICS_OF_DELETED
    still_holding = dict(script.SCRUB_CHECKS)["ethics_audit_log.scrubbed_rows_still_holding_text"]
    assert purge.ETHICS_STORED_LINK in still_holding
