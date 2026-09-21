"""FastAPI router for graph visualization endpoints.

Endpoints:
    GET /api/graph/subgraph  - Subgraph around a center node
    GET /api/graph/search    - Full-text node search

Security:
    - depth and limit clamped server-side
    - node/rel type filters validated against whitelists
    - Cypher queries parameterized
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from core.config import Settings, get_settings
from core.database import get_session
from graph.queries import ALLOWED_NODE_TYPES, ALLOWED_REL_TYPES, get_subgraph, search_nodes

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/graph", tags=["graph"])


class GraphNode(BaseModel):
    """A graph node in react-force-graph-2d format."""

    id: str
    type: str
    label: str
    group: str
    val: float = 1.0
    in_stock: bool | None = None
    properties: dict[str, Any] = {}


class GraphLink(BaseModel):
    """A graph edge in react-force-graph-2d format."""

    source: str
    target: str
    type: str
    weight: float = 1.0


class SubgraphResponse(BaseModel):
    """Response for subgraph query."""

    nodes: list[GraphNode]
    links: list[GraphLink]
    center: str
    depth: int
    node_count: int
    link_count: int


class SearchResponse(BaseModel):
    """Response for node search."""

    nodes: list[GraphNode]
    query: str
    total: int


@router.get(
    "/subgraph",
    response_model=SubgraphResponse,
    summary="Get subgraph around a center node",
    description=(
        "Returns nodes and links in react-force-graph-2d format. "
        "center: SKU or node ID. depth: 1-3. "
        "types: comma-separated node types filter. limit: max nodes."
    ),
)
async def get_subgraph_endpoint(
    center: str = Query(..., min_length=1, max_length=200, description="Center node SKU or ID"),
    depth: int = Query(default=2, ge=1, le=3, description="Traversal depth (1-3)"),
    types: str | None = Query(default=None, description="Comma-separated node type filter"),
    rel_types: str | None = Query(default=None, description="Comma-separated relationship type filter"),
    limit: int = Query(default=100, ge=1, le=1000, description="Max nodes to return"),
    settings: Settings = Depends(get_settings),
) -> SubgraphResponse:
    """Return subgraph data for graph visualization."""
    node_type_filter: list[str] | None = None
    if types:
        requested = [t.strip() for t in types.split(",") if t.strip()]
        node_type_filter = [t for t in requested if t in ALLOWED_NODE_TYPES]

    rel_type_filter: list[str] | None = None
    if rel_types:
        requested_rels = [t.strip() for t in rel_types.split(",") if t.strip()]
        rel_type_filter = [t for t in requested_rels if t in ALLOWED_REL_TYPES]

    effective_limit = min(limit, settings.graph_max_nodes)

    async with get_session() as session:
        result = await get_subgraph(
            session,
            center=center,
            depth=depth,
            node_types=node_type_filter,
            rel_types=rel_type_filter,
            limit=effective_limit,
            max_nodes=settings.graph_max_nodes,
        )

    if not result["nodes"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No subgraph found for center='{center}'",
        )

    nodes = [GraphNode(**n) for n in result["nodes"]]
    links = [GraphLink(**lnk) for lnk in result["links"]]

    return SubgraphResponse(
        nodes=nodes,
        links=links,
        center=center,
        depth=depth,
        node_count=len(nodes),
        link_count=len(links),
    )


@router.get(
    "/search",
    response_model=SearchResponse,
    summary="Search graph nodes by name",
    description="Full-text search across Product, Category, and Brand nodes.",
)
async def search_graph_nodes(
    q: str = Query(..., min_length=1, max_length=200, description="Search query"),
    limit: int = Query(default=20, ge=1, le=100, description="Max results"),
    settings: Settings = Depends(get_settings),  # noqa: ARG001
) -> SearchResponse:
    """Search nodes by name/description."""
    async with get_session() as session:
        nodes_data = await search_nodes(session, query_text=q, limit=limit)

    nodes = [GraphNode(**n) for n in nodes_data]
    return SearchResponse(nodes=nodes, query=q, total=len(nodes))
