"""
PM-034 Phase 3 Integration Tests: ConversationManager End-to-End Validation
Tests the complete conversation context and anaphoric resolution pipeline
Target: <150ms additional latency, 90% resolution accuracy
"""

import asyncio
import time
from datetime import datetime

import pytest
import pytest_asyncio
from sqlalchemy import delete, select

from services.conversation.conversation_manager import ConversationManager
from services.conversation.reference_resolver import ResolvedReference
from services.database.models import ConversationDB, ConversationTurnDB
from services.database.session_factory import AsyncSessionFactory
from services.domain.models import ConversationTurn
from tests.db_url import local_db_url

# #1208: a fixed, recognizable user_id so save_conversation_turn's parent
# conversation row is actually created. ensure_conversation_exists (issue #840)
# refuses to create a conversation without a user_id, so the turn INSERT then
# fails the FK constraint and the anaphora/resolution path reads zero turns.
# user_id is a plain String column (no FK) — any UUID works, no user seeding.
# The autouse cleanup fixture removes all rows under this id after each test.
TEST_USER_ID = "11111111-1111-1111-1111-111111111111"

# Issue 2892: the concurrent-conversation target. 150 ms is PM-034's number and holds
# whenever the machine is quiet. LOAD_RATIO is how many database round trips' worth of
# time one flow may take when the machine is busy: measured quiet on Amber, a flow costs
# 1.6 to 4.7 round trips (six runs, 2026-12-28), so 8 leaves room without hiding a flow
# that has become twice as slow.
QUIET_TARGET_MS = 150
LOAD_RATIO = 8


def conversation_bound_ms(round_trip_ms: float) -> float:
    """The target for one conversation flow, given what a round trip costs right now."""
    return max(QUIET_TARGET_MS, LOAD_RATIO * round_trip_ms)


class TestConversationManagerIntegration:
    """Test ConversationManager against the database (its only store since #2347)"""

    @pytest.fixture
    def conversation_manager(self):
        return ConversationManager(context_window_size=10)

    @pytest_asyncio.fixture(autouse=True)
    async def _fresh_factory(self, monkeypatch):
        """#1452 redo: bind this file's DB access to a per-test NullPool engine.
        The global factory's shared pool carries loop-bound connections
        abandoned by earlier sweep tests (asyncpg 'another operation is in
        progress'); NullPool holds NO connections — each operation opens and
        closes its own within the current loop, and dispose() in a mismatched
        finalizer loop is a no-op (the first redo's pooled engine died exactly
        there in CI). Live-path unchanged (the manager-on-fresh-scopes latency
        question stays with Arch)."""
        import contextlib

        from sqlalchemy.ext.asyncio import AsyncSession as _AS
        from sqlalchemy.ext.asyncio import create_async_engine as _cae
        from sqlalchemy.orm import sessionmaker as _sm
        from sqlalchemy.pool import NullPool as _NP

        import services.database.session_factory as _sf

        engine = _cae(
            local_db_url(),
            poolclass=_NP,
        )
        maker = _sm(engine, class_=_AS, expire_on_commit=False)

        @contextlib.asynccontextmanager
        async def _scope():
            async with maker() as s:
                yield s
                await s.commit()

        monkeypatch.setattr(_sf.AsyncSessionFactory, "session_scope", staticmethod(_scope))
        yield

    @pytest.fixture(autouse=True)
    def _cleanup_test_conversations(self):
        """#1208 cleanup, SYNC edition (#1452): the async version's teardown ran
        during pytest-asyncio 0.21.1 cross-loop finalization and collided with
        in-flight connection work ('another operation is in progress'). A sync
        engine can't interleave with the event loop at all — immune by
        construction. Deletes every row created under TEST_USER_ID."""
        yield
        from sqlalchemy import create_engine
        from sqlalchemy import text as _text

        eng = create_engine(local_db_url("postgresql+psycopg2"))
        try:
            with eng.begin() as conn:
                ids = [
                    r[0]
                    for r in conn.execute(
                        _text("SELECT id FROM conversations WHERE user_id = :u"),
                        {"u": TEST_USER_ID},
                    )
                ]
                if ids:
                    conn.execute(
                        _text("DELETE FROM conversation_turns WHERE conversation_id = ANY(:ids)"),
                        {"ids": ids},
                    )
                    conn.execute(
                        _text("DELETE FROM conversations WHERE user_id = :u"), {"u": TEST_USER_ID}
                    )
        finally:
            eng.dispose()

    @staticmethod
    async def _probe_ms() -> float:
        """Issue 2892: what this machine charges, right now, for the kind of work the
        flow does. Ten concurrent ``SELECT 1`` round trips through the same session
        scope the manager uses (a fresh connection each, as the fixture sets up); the
        average per round trip, in milliseconds. It runs none of the code under test."""
        from sqlalchemy import text

        async def one():
            async with AsyncSessionFactory.session_scope() as session:
                await session.execute(text("SELECT 1"))

        start = time.perf_counter()
        await asyncio.gather(*[one() for _ in range(10)])
        return (time.perf_counter() - start) * 1000 / 10

    @staticmethod
    async def _flows_avg_ms(conversation_manager, prefix: str):
        """Ten concurrent save-then-resolve flows; (average ms per flow, results)."""

        async def single_conversation_flow(conv_id: str):
            await conversation_manager.save_conversation_turn(
                conversation_id=conv_id,
                user_message="Create issue",
                assistant_response=f"Created issue #{conv_id[-3:]}",
                entities=[f"#{conv_id[-3:]}"],
                user_id=TEST_USER_ID,
            )
            return await conversation_manager.resolve_references_in_message(
                "Show me that issue", conv_id
            )

        start = time.perf_counter()
        results = await asyncio.gather(
            *[single_conversation_flow(f"{prefix}_{i:03d}") for i in range(10)]
        )
        return (time.perf_counter() - start) * 1000 / 10, results

    @pytest.mark.performance
    async def test_concurrent_conversation_performance(self, conversation_manager):
        """Ten concurrent conversations average under the target.

        Issue 2892 (Arch's direction, mail 01MAZFSX061GQGSSY2PZFDM5RX): the target was a
        flat 150 ms of wall clock, which measures the machine when the whole tree runs
        beside it (it failed once in two whole-tree runs of one commit, at 380 ms, and
        passed alone). The target is still 150 ms on a quiet machine. On a loaded one it
        is ``LOAD_RATIO`` times what a database round trip costs at that moment, probed
        before and after the flows (the slower probe counts). See ``conversation_bound_ms``.
        """
        before = await self._probe_ms()
        avg_time_per_conversation, results = await self._flows_avg_ms(conversation_manager, "conv")
        after = await self._probe_ms()

        bound = conversation_bound_ms(max(before, after))
        assert avg_time_per_conversation < bound, (
            f"Average time {avg_time_per_conversation:.2f}ms exceeds the {bound:.0f}ms target "
            f"(round-trip probe {before:.1f}ms before, {after:.1f}ms after)"
        )

        # Verify all conversations completed successfully
        assert len(results) == 10
        for resolved_message, references in results:
            assert "issue #" in resolved_message.lower()
            assert len(references) > 0

    @pytest.mark.performance
    async def test_a_planted_delay_in_the_flow_breaks_the_target(
        self, conversation_manager, monkeypatch
    ):
        """Issue 2892: the relative target still catches slower code.

        The measure is the wall time of ten concurrent flows divided by ten, so a delay
        planted in each flow adds only a tenth of itself. The delay planted here is
        fifteen times the target, which puts a floor of one and a half times the target
        under the average, on a quiet machine and a loaded one alike. The target is
        worked out from the probe taken before the flows.

        What this shows and does not: the measure is a throughput figure, and this plant
        proves the test is not blind to a gross slowdown. It does not show that a modest
        slowdown is caught. The flat 150 ms test had the same measure, so nothing is
        lost."""
        before = await self._probe_ms()
        bound = conversation_bound_ms(before)
        real_save = conversation_manager.save_conversation_turn

        async def slow_save(*args, **kwargs):
            await asyncio.sleep(15 * bound / 1000)
            return await real_save(*args, **kwargs)

        monkeypatch.setattr(conversation_manager, "save_conversation_turn", slow_save)
        avg_time_per_conversation, _results = await self._flows_avg_ms(conversation_manager, "slow")
        assert avg_time_per_conversation > bound


def test_the_conversation_target_is_150_ms_until_the_machine_is_slow():
    """Issue 2892: the numbers of the target, pinned. The target is 150 ms while a
    database round trip costs under ``QUIET_TARGET_MS / LOAD_RATIO`` (18.75 ms) and grows
    from there. On Amber a quiet round trip measured about 19 to 20 ms, so the target
    here is usually a little over 150 ms (about 155 to 160), even when quiet."""
    assert QUIET_TARGET_MS == 150
    assert conversation_bound_ms(5) == 150
    assert conversation_bound_ms(QUIET_TARGET_MS / LOAD_RATIO) == 150
    assert conversation_bound_ms(50) == 50 * LOAD_RATIO
    assert conversation_bound_ms(50) > 150


class TestRecentTurnsWindow:
    """#1207: the windowing concept lives in the manager's read path now (the
    manager-local ConversationContext aggregate was eliminated — the domain
    Conversation + turn lists express it). The cache-write test went with the
    Redis cache it tested (#2347)."""

    @pytest.mark.asyncio
    async def test_get_recent_turns_respects_limit(self):
        """get_recent_turns slices the window to the requested limit"""
        manager = ConversationManager()
        many = [
            ConversationTurn(
                id=f"turn_{i}",
                conversation_id="test_002",
                turn_number=i + 1,
                user_message=f"Message {i+1}",
                assistant_response=f"Response {i+1}",
                entities=[],
                created_at=datetime.now(),
            )
            for i in range(8)
        ]

        async def _fake_db(conversation_id):
            return many

        manager._get_from_database = _fake_db
        recent = await manager.get_recent_turns("test_002", limit=5)
        assert len(recent) == 5
        assert recent[-1].user_message == "Message 8"
