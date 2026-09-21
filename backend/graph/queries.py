"""Parameterized Cypher queries for graph data retrieval.

SECURITY: All queries use parameterized variables ($param) —
never string concatenation or f-strings with user input.
This prevents Cypher injection attacks.
"""
from __future__ import annotations

import logging
from typing import Any

from neo4j import AsyncSession

log = logging.getLogger(__name__)

# Allowed node type labels (whitelist for injection prevention)
ALLOWED_NODE_TYPES = frozenset(["Product", "Category", "Brand", "Supplier", "RelatedProduct", "Customer"])

# Allowed relationship types (whitelist)
ALLOWED_REL_TYPES = frozenset([
    "IN_CATEGORY", "PARENT_OF", "MADE_BY", "SUPPLIES",
    "HAS_RELATED", "REFERS_TO", "ANALOG_OF", "PURCHASED",
])


async def get_subgraph(
    session: AsyncSession,
    center: str,
    depth: int = 2,
    node_types: list[str] | None = None,
    rel_types: list[str] | None = None,
    limit: int = 100,
    max_nodes: int = 500,
) -> dict[str, list[dict[str, Any]]]:
    """Retrieve a subgraph around a center node (by SKU or category ID).

    Returns data in react-force-graph-2d format: {nodes, links}.

    Args:
        session: Active Neo4j session.
        center: SKU or category/brand/supplier ID of the center node.
        depth: Maximum traversal depth (1-3).
        node_types: Whitelist of node types to include.
        rel_types: Whitelist of relationship types to include.
        limit: Nodes to return per query page.
        max_nodes: Hard cap on returned nodes.

    Returns:
        Dict with 'nodes' and 'links' lists.
    """
    depth = max(1, min(depth, 3))
    effective_limit = min(limit, max_nodes)

    center_query = """
        OPTIONAL MATCH (p:Product {sku: $center})
        OPTIONAL MATCH (other {id: $center})
        RETURN coalesce(p, other) AS center_node
        LIMIT 1
    """
    center_result = await session.run(center_query, center=center)
    center_record = await center_result.single()
    if not center_record or center_record["center_node"] is None:
        return {"nodes": [], "links": []}

    query = f"""
        MATCH path = (center)-[*1..{depth}]-(neighbor)
        WHERE ((center:Product AND center.sku = $center) OR center.id = $center)
          AND NOT neighbor:Customer
        WITH center, relationships(path) AS rels, nodes(path) AS path_nodes
        UNWIND path_nodes AS n
        WITH DISTINCT n, rels
        WHERE n IS NOT NULL
        RETURN n
        LIMIT $limit
    """
    nodes_result = await session.run(
        query, center=center, limit=effective_limit
    )

    node_ids: set[str] = set()
    nodes: list[dict[str, Any]] = []
    async for record in nodes_result:
        node = record["n"]
        props = dict(node)
        labels = list(node.labels)
        node_type = labels[0] if labels else "Unknown"

        if node_types:
            valid_types = [t for t in node_types if t in ALLOWED_NODE_TYPES]
            if node_type not in valid_types:
                continue

        node_id = props.get("sku") or props.get("id") or str(node.element_id)
        if node_id not in node_ids:
            node_ids.add(node_id)
            label = props.get("name") or props.get("sku") or props.get("id") or "?"
            val = 1
            if node_type == "Product":
                val = max(1, min(10, (props.get("stock_qty") or 0) // 50 + 1))
            elif node_type == "Category":
                val = 4
            elif node_type == "Brand":
                val = 3
            nodes.append({
                "id": node_id,
                "type": node_type,
                "label": label,
                "group": node_type,
                "val": val,
                "in_stock": (props.get("stock_qty") or 0) > 0 if node_type == "Product" else None,
                "properties": {k: v for k, v in props.items() if k != "embedding"},
            })

    if not node_ids:
        return {"nodes": [], "links": []}

    rels_query = """
        MATCH (a)-[r]->(b)
        WHERE (a.sku IN $ids OR a.id IN $ids)
          AND (b.sku IN $ids OR b.id IN $ids)
        RETURN
            coalesce(a.sku, a.id) AS source,
            coalesce(b.sku, b.id) AS target,
            type(r) AS rel_type,
            coalesce(r.confidence, r.similarity, r.weight, 1.0) AS weight
        LIMIT $limit
    """
    ids_list = list(node_ids)
    rels_result = await session.run(rels_query, ids=ids_list, limit=effective_limit * 2)

    links: list[dict[str, Any]] = []
    async for record in rels_result:
        rel_type = record["rel_type"]
        if rel_types:
            valid_rel_types = [t for t in rel_types if t in ALLOWED_REL_TYPES]
            if rel_type not in valid_rel_types:
                continue
        if record["source"] and record["target"]:
            links.append({
                "source": record["source"],
                "target": record["target"],
                "type": rel_type,
                "weight": record["weight"] or 1.0,
            })

    return {"nodes": nodes, "links": links}


async def search_nodes(
    session: AsyncSession,
    query_text: str,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Search nodes by name using full-text index with prefix search."""
    escaped = query_text.replace("\\", "\\\\").replace('"', '\\"')
    search_term = f"{escaped}*"

    query = """
        CALL db.index.fulltext.queryNodes('product_fulltext', $search_term)
        YIELD node AS n, score
        RETURN n, score
        ORDER BY score DESC
        LIMIT $limit
    """
    try:
        result = await session.run(query, search_term=search_term, limit=limit)
        nodes = []
        async for record in result:
            node = record["n"]
            props = dict(node)
            labels = list(node.labels)
            node_type = labels[0] if labels else "Unknown"
            node_id = props.get("sku") or props.get("id") or str(node.element_id)
            nodes.append({
                "id": node_id,
                "type": node_type,
                "label": props.get("name") or props.get("sku") or "?",
                "group": node_type,
                "val": 2,
                "score": record["score"],
                "properties": {k: v for k, v in props.items() if k != "embedding"},
            })
        return nodes
    except Exception as exc:
        log.warning("Full-text search failed: %s", exc)
        fallback_query = """
            MATCH (n)
            WHERE (n:Product OR n:Category OR n:Brand)
              AND toLower(n.name) CONTAINS toLower($q)
            RETURN n
            LIMIT $limit
        """
        result = await session.run(fallback_query, q=query_text, limit=limit)
        nodes = []
        async for record in result:
            node = record["n"]
            props = dict(node)
            labels = list(node.labels)
            node_type = labels[0] if labels else "Unknown"
            node_id = props.get("sku") or props.get("id") or str(node.element_id)
            nodes.append({
                "id": node_id,
                "type": node_type,
                "label": props.get("name") or props.get("sku") or "?",
                "group": node_type,
                "val": 2,
                "properties": {k: v for k, v in props.items() if k != "embedding"},
            })
        return nodes
