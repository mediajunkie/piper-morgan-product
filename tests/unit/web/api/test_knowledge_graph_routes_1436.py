"""#1436 B2/B14: the knowledge-graph routes call the service API that exists.

Regression, three layers deep (mypy census; every KG route call previously
exploded and surfaced as a 500):
  - DI yielded ``KnowledgeGraphService(session)`` — the constructor requires a
    ``KnowledgeGraphRepository`` (B2)
  - routes built domain objects with an ``owner_id`` field the dataclass
    doesn't have and passed them positionally into a kwargs API (B14)
  - routes called ``get_node_by_id``/``query_nodes`` — methods that don't
    exist on the service (``get_node``/``search_nodes`` do)

Issue 2712 (PPM 2026-12-18): the two write routes (POST /nodes, POST /edges) were
removed, and their tests with them. The read routes and the DI stay covered here, and
``TestOnlyTheReadRoutesRemain`` pins the router's route table.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from services.shared_types import NodeType
from web.api.routes.knowledge_graph import get_node, query_graph, router

CLAIMS = SimpleNamespace(sub="user-abc")


def _node(nid="n1", name="concept-1"):
    return SimpleNamespace(
        id=nid,
        name=name,
        node_type=NodeType.CONCEPT,
        description="",
        created_at=None,
        metadata={},
        properties={},
    )


async def test_get_node_uses_get_node_and_404s_honestly():
    svc = SimpleNamespace(get_node=AsyncMock(return_value=None))
    with pytest.raises(HTTPException) as exc:
        await get_node(node_id="missing", current_user=CLAIMS, kg_service=svc)
    assert exc.value.status_code == 404
    svc.get_node.assert_awaited_once_with("missing", owner_id="user-abc")


async def test_query_uses_search_nodes_owner_scoped():
    svc = SimpleNamespace(search_nodes=AsyncMock(return_value=[_node()]))
    out = await query_graph(
        node_type="concept", search_term="milk", current_user=CLAIMS, kg_service=svc
    )
    kwargs = svc.search_nodes.await_args.kwargs
    assert kwargs["owner_id"] == "user-abc"
    assert kwargs["node_type"] is NodeType.CONCEPT
    assert out["nodes"][0]["node_type"] == "CONCEPT"


async def test_di_yields_service_with_a_real_repository():
    from services.database.repositories import KnowledgeGraphRepository
    from web.api.dependencies import get_knowledge_graph_service

    agen = get_knowledge_graph_service()
    svc = await agen.__anext__()
    try:
        assert isinstance(svc.repo, KnowledgeGraphRepository)
    finally:
        await agen.aclose()


class TestOnlyTheReadRoutesRemain:
    """Issue 2712: the write routes are gone and the two read routes stay."""

    @staticmethod
    def _routes():
        return {(method, r.path) for r in router.routes for method in r.methods}

    def test_the_write_routes_are_gone(self):
        routes = self._routes()
        assert ("POST", "/api/v1/knowledge/nodes") not in routes
        assert ("POST", "/api/v1/knowledge/edges") not in routes
        assert not {m for m, _ in routes} - {"GET"}, f"a non-GET route came back: {routes}"

    def test_the_read_routes_remain(self):
        assert self._routes() == {
            ("GET", "/api/v1/knowledge/nodes/{node_id}"),
            ("GET", "/api/v1/knowledge/query"),
        }
