"""#952 ARTIFACT-MODEL — Phase 2-3: ArtifactDB + ArtifactRepository.

Real round-trip against in-memory SQLite (the #1035 pattern; ArtifactDB uses
plain JSON + String, so it builds on SQLite cleanly — no JSONB variant needed).
Verifies the storage layer + owner-scoped CRUD read/write API (#952 ACs).
"""

from __future__ import annotations

from datetime import datetime

import pytest
import pytest_asyncio

aiosqlite = pytest.importorskip("aiosqlite")

from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from services.database.models import ArtifactDB, DocumentDB  # noqa: E402
from services.database.repositories import ArtifactRepository  # noqa: E402
from services.domain.models import (  # noqa: E402
    Artifact,
    ArtifactSourceType,
)
from services.mux.lifecycle import LifecycleState  # noqa: E402


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(lambda sc: ArtifactDB.__table__.create(sc, checkfirst=True))
        # Issue 2814: a saved output is written with its document record.
        await conn.run_sync(lambda sc: DocumentDB.__table__.create(sc, checkfirst=True))
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with SessionLocal() as s:
        yield s
    await engine.dispose()


# Issue 2814: a saved output's owner is a user's id. Its document record's owner column is
# a UUID, so a made-up name like "user-1" can no longer own one.
USER_1 = "00000000-0000-4000-8000-000000000001"
USER_2 = "00000000-0000-4000-8000-000000000002"
USER_A = "00000000-0000-4000-8000-00000000000a"
USER_B = "00000000-0000-4000-8000-00000000000b"
USER_U = "00000000-0000-4000-8000-0000000000ff"


def _generated(owner=USER_1, aid="art-1") -> Artifact:
    return Artifact(
        id=aid,
        content="A saved chat summary.",
        source_type=ArtifactSourceType.GENERATED,
        lifecycle_state=LifecycleState.RATIFIED,
        owner_id=owner,
        source_conversation_id="conv-9",
        created_at=datetime(2026, 6, 9, 10, 0, 0),
        updated_at=datetime(2026, 6, 9, 10, 0, 0),
    )


class TestArtifactDBRoundTrip:
    @pytest.mark.asyncio
    async def test_generated_artifact_db_round_trip(self, session):
        repo = ArtifactRepository(session)
        art = _generated()
        await repo.add(art)

        got = await repo.get_by_id("art-1")
        assert got is not None
        assert got.id == "art-1"
        assert got.content == "A saved chat summary."
        assert got.source_type == ArtifactSourceType.GENERATED
        assert got.lifecycle_state is LifecycleState.RATIFIED  # str↔enum survives
        assert got.owner_id == USER_1
        assert got.source_conversation_id == "conv-9"

    @pytest.mark.asyncio
    async def test_document_payload_persists_json_safe(self, session):
        """An Artifact with a datetime in its payload persists JSON-safe — the
        datetime-aware codec keeps ArtifactDB.payload storable. It is of the document
        kind, which nothing produces since issue 2815: this also pins that a stored
        row of that kind still loads."""
        art = Artifact(
            id="art-doc",
            content="body",
            source_type=ArtifactSourceType.DOCUMENT,
            created_at=datetime(2026, 6, 9, 9, 0, 0),
            updated_at=datetime(2026, 6, 9, 9, 0, 0),
            payload={"title": "t", "last_accessed": datetime(2026, 6, 9, 9, 0, 0)},
        )
        art.owner_id = USER_2
        repo = ArtifactRepository(session)
        await repo.add(art)
        got = await repo.get_by_id("art-doc")
        assert got is not None
        assert got.source_type == ArtifactSourceType.DOCUMENT
        assert got.payload["title"] == "t"
        # datetime in payload survived as ISO string (JSON-safe projection)
        assert got.payload["last_accessed"] == "2026-06-09T09:00:00"


class TestArtifactRepositoryCRUD:
    @pytest.mark.asyncio
    async def test_list_for_owner_scoped(self, session):
        repo = ArtifactRepository(session)
        await repo.add(_generated(owner=USER_A, aid="a1"))
        await repo.add(_generated(owner=USER_A, aid="a2"))
        await repo.add(_generated(owner=USER_B, aid="b1"))

        a_list = await repo.list_for_owner(USER_A)
        assert {a.id for a in a_list} == {"a1", "a2"}
        b_list = await repo.list_for_owner(USER_B)
        assert {a.id for a in b_list} == {"b1"}

    @pytest.mark.asyncio
    async def test_get_by_id_owner_scope_blocks_cross_owner(self, session):
        repo = ArtifactRepository(session)
        await repo.add(_generated(owner=USER_A, aid="a1"))
        # wrong owner → None
        assert await repo.get_by_id("a1", owner_id=USER_B) is None
        # right owner → found
        assert await repo.get_by_id("a1", owner_id=USER_A) is not None
        # admin bypass → found regardless
        assert await repo.get_by_id("a1", owner_id=USER_B, is_admin=True) is not None
        # #1252 D3: the owner-scope filter now applies in the SELECT (not post-hoc);
        # behavior preserved — owner_id=None is still an explicit unscoped/internal
        # fetch (existence checks below rely on it). Cross-owner blocking above is
        # the data-layer-filter assertion.

    @pytest.mark.asyncio
    async def test_delete_owner_scoped(self, session):
        repo = ArtifactRepository(session)
        await repo.add(_generated(owner=USER_A, aid="a1"))
        # cross-owner delete refused
        assert await repo.delete("a1", owner_id=USER_B) is False
        assert await repo.get_by_id("a1") is not None
        # owner delete succeeds
        assert await repo.delete("a1", owner_id=USER_A) is True
        assert await repo.get_by_id("a1") is None

    @pytest.mark.asyncio
    async def test_delete_missing_returns_false(self, session):
        repo = ArtifactRepository(session)
        assert await repo.delete("nope") is False


class TestArtifactRename1184:
    """#1184 — owner-scoped rename (update payload['title']). The rename must NOT
    introduce an (a,3) leak (the #1241 audit lesson): cross-owner rename → None."""

    @pytest.mark.asyncio
    async def test_update_title_persists_owner_scoped(self, session):
        repo = ArtifactRepository(session)
        await repo.add(_generated(owner=USER_A, aid="a1"))
        updated = await repo.update_title("a1", "Q3 Planning Notes", owner_id=USER_A)
        assert updated is not None
        assert updated.payload.get("title") == "Q3 Planning Notes"
        # persisted across a fresh read (JSON-column mutation actually flushed)
        got = await repo.get_by_id("a1")
        assert got.payload.get("title") == "Q3 Planning Notes"

    @pytest.mark.asyncio
    async def test_update_title_blocks_cross_owner(self, session):
        repo = ArtifactRepository(session)
        await repo.add(_generated(owner=USER_A, aid="a1"))
        # cross-owner rename refused → None, title untouched (no (a,3) leak)
        assert await repo.update_title("a1", "Hacked", owner_id=USER_B) is None
        got = await repo.get_by_id("a1")
        assert (got.payload or {}).get("title") != "Hacked"
        # admin bypass (the #470 pattern) works
        assert await repo.update_title("a1", "AdminSet", owner_id=USER_B, is_admin=True) is not None

    @pytest.mark.asyncio
    async def test_update_title_missing_returns_none(self, session):
        repo = ArtifactRepository(session)
        assert await repo.update_title("nope", "X", owner_id=USER_A) is None

    @pytest.mark.asyncio
    async def test_list_filter_by_source_type(self, session):
        repo = ArtifactRepository(session)
        await repo.add(_generated(owner=USER_U, aid="g1"))
        doc_art = Artifact(
            id="d1",
            content="x",
            source_type=ArtifactSourceType.DOCUMENT,
            created_at=datetime(2026, 6, 9),
            updated_at=datetime(2026, 6, 9),
        )
        doc_art.owner_id = USER_U
        await repo.add(doc_art)
        gens = await repo.list_for_owner(USER_U, source_type="generated")
        assert {a.id for a in gens} == {"g1"}
