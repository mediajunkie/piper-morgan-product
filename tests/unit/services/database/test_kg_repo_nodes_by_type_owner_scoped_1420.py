"""Issue 1420, kept through issue 2846: ``KnowledgeGraphRepository.get_nodes_by_type``
filters by owner against a real database.

Concept: one tenant's knowledge nodes never come back for another tenant's owner id.

History. This file was ``test_similarity_search_owner_scoped_1420.py`` and tested
``SemanticIndexingService.similarity_search``. That module was never wired to a caller
and is deleted (issue 2846, Arch's ruling under rule 0 of delete-module-safely,
2026-12-25). Two of its three tests had the deleted method as their only subject (the
call signature, and the empty result when no owner resolves) and went with it; the
rule they pinned is recorded in decisions.log: a similarity search with no resolvable
owner returns empty. The third reached the repository's owner filter through the
service and was the only test of that filter against a database, so it stays, calling
the repository directly.

Requires PostgreSQL on 5433 (same as the suite's other DB-backed tests).
"""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from services.database.repositories import KnowledgeGraphRepository
from services.shared_types import NodeType
from tests.db_url import local_db_url

_DB_URL = local_db_url()


# ---------------------------------------------------------------------------
# Two-tenant isolation (DB-backed)
# ---------------------------------------------------------------------------


@pytest.fixture
async def two_tenants_with_nodes():
    engine = create_async_engine(_DB_URL, echo=False)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    a_id, b_id = str(uuid4()), str(uuid4())
    now = datetime.now(timezone.utc)
    async with async_session() as s:
        for uid in (a_id, b_id):
            await s.execute(
                text(
                    "INSERT INTO users (id, username, email, is_active, is_verified, "
                    "created_at, updated_at, role, is_alpha) "
                    "VALUES (:id, :u, :e, true, true, :now, :now, 'user', true)"
                ),
                {
                    "id": uid,
                    "u": f"t1420_{uid[:8]}",
                    "e": f"t1420_{uid[:8]}@test.example.com",
                    "now": now,
                },
            )
            await s.execute(
                text(
                    "INSERT INTO knowledge_nodes (id, name, node_type, node_metadata, "
                    "properties, owner_id, created_at, updated_at) "
                    "VALUES (:nid, :name, :ntype, CAST(:meta AS json), '{}', "
                    "CAST(:oid AS uuid), :now, :now)"
                ),
                {
                    "ntype": NodeType.CONCEPT.value,
                    "nid": f"node-{uid[:8]}",
                    "name": f"milk-note-{uid[:8]}",
                    "meta": '{"semantic_content": "buy milk at the store", "todo_id": "%s"}'
                    % uid[:8],
                    "oid": uid,
                    "now": now,
                },
            )
        await s.commit()
    try:
        yield engine, a_id, b_id
    finally:
        async with async_session() as s:
            for uid in (a_id, b_id):
                await s.execute(
                    text("DELETE FROM knowledge_nodes WHERE owner_id = CAST(:uid AS uuid)"),
                    {"uid": uid},
                )
                await s.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": uid})
            await s.commit()
        await engine.dispose()


async def test_user_a_never_sees_user_b_nodes(two_tenants_with_nodes):
    engine, a_id, b_id = two_tenants_with_nodes
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as s:
        nodes = await KnowledgeGraphRepository(s).get_nodes_by_type(
            NodeType.CONCEPT, session_id=a_id, limit=1000
        )
    names = {node.name for node in nodes}
    assert f"milk-note-{a_id[:8]}" in names, "owner's own node must come back"
    assert f"milk-note-{b_id[:8]}" not in names, "#1420 CROSS-TENANT LEAK: B's node visible to A"
