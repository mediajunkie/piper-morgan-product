"""
Knowledge Graph API Routes (Issue #357: SEC-RBAC Phase 1.3)

Provides read-only knowledge graph endpoints with ownership validation:
- Get one knowledge node the signed-in user owns
- Query the signed-in user's knowledge graph

Issue 2712 (PPM ruling 2026-12-18 11:47): the two write routes, POST /nodes and
POST /edges, were removed. The tables, the service and the repository stay. Nothing on
main writes the graph: the to-do knowledge service's calls run only when it is built with
a knowledge service, and no construction does (issue 2714).
"""

from typing import Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException, status

from services.api.errors import UserFacingHTTPException
from services.auth.auth_middleware import get_current_user
from services.auth.jwt_service import JWTClaims
from services.shared_types import NodeType
from web.api.dependencies import get_knowledge_graph_service

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge-graph"])
logger = structlog.get_logger(__name__)

# Issue 2432 (CXO, comment 7144095698): reworded, marked. The type list is computed once
# here from the enum, in its declared order, and the line never echoes the value sent.
# Issue 2712: the four lines only the write routes raised left with them.
NODE_TYPE_NOT_RECOGNISED_LINE = (
    "That isn't a node type I recognise. Choose one of: "
    + ", ".join(t.value for t in NodeType)
    + "."
)


@router.get("/nodes/{node_id}")
async def get_node(
    node_id: str,
    current_user: JWTClaims = Depends(get_current_user),
    kg_service=Depends(get_knowledge_graph_service),
) -> dict:
    """
    Get knowledge node by ID with ownership validation (SEC-RBAC).

    Only returns node if current user is the owner.

    Args:
        node_id: Node ID to retrieve
        current_user: Current authenticated user
        kg_service: Knowledge graph service (injected)

    Returns:
        Node details (if owned by current user)

    Raises:
        HTTPException 404: Node not found or not owned by current user
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 1.3 Endpoint Protection
    """
    try:
        # #1436 B14: get_node_by_id doesn't exist on the service — get_node does.
        node = await kg_service.get_node(node_id, owner_id=current_user.sub)

        if not node:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Knowledge node not found: {node_id}",
            )

        logger.info(
            "knowledge_node_retrieved",
            user_id=current_user.sub,
            node_id=node_id,
        )

        return {
            "id": node.id,
            "name": node.name,
            "node_type": node.node_type,
            "description": node.description,
            "properties": node.properties,
            "owner_id": current_user.sub,
            "created_at": node.created_at.isoformat() if node.created_at else None,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "knowledge_node_get_error",
            user_id=current_user.sub,
            node_id=node_id,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve knowledge node",
        )


@router.get("/query")
async def query_graph(
    node_type: Optional[str] = None,
    search_term: Optional[str] = None,
    limit: int = 100,
    current_user: JWTClaims = Depends(get_current_user),
    kg_service=Depends(get_knowledge_graph_service),
) -> dict:
    """
    Query knowledge graph with ownership validation (SEC-RBAC).

    Returns only nodes owned by current user.

    Args:
        node_type: Filter by node type (optional)
        search_term: Search term to match node names/descriptions (optional)
        limit: Maximum results to return
        current_user: Current authenticated user
        kg_service: Knowledge graph service (injected)

    Returns:
        List of matching nodes (owned by current user)

    Raises:
        HTTPException 400: node_type is not a known type
        HTTPException 500: Server error

    Issue #357: SEC-RBAC Phase 1.3 Endpoint Protection
    """
    try:
        # #1436 B14: query_nodes doesn't exist — search_nodes is the real API.
        node_type_enum = None
        if node_type:
            try:
                node_type_enum = NodeType(node_type.strip().upper())
            except ValueError:
                raise UserFacingHTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail=NODE_TYPE_NOT_RECOGNISED_LINE
                )
        nodes = await kg_service.search_nodes(
            node_type=node_type_enum,
            search_term=search_term,
            owner_id=current_user.sub,
            limit=limit,
        )

        logger.info(
            "knowledge_graph_queried",
            user_id=current_user.sub,
            count=len(nodes),
            node_type=node_type,
        )

        return {
            "nodes": [
                {
                    "id": n.id,
                    "name": n.name,
                    "node_type": n.node_type.value
                    if isinstance(n.node_type, NodeType)
                    else n.node_type,
                    "description": n.description,
                    "created_at": n.created_at.isoformat() if n.created_at else None,
                }
                for n in nodes
            ],
            "count": len(nodes),
        }

    except HTTPException:
        # Issue 2715: the 400 for an unknown node type is the route's own answer; it goes
        # to the person as it is, not through the handler below as a logged 500.
        raise
    except Exception as e:
        logger.error(
            "knowledge_graph_query_error",
            user_id=current_user.sub,
            error=str(e),
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to query knowledge graph",
        )
