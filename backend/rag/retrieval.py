"""Hybrid retrieval strategies for the RAG module.

Implements three retrieval strategies:
1. Graph-based: via HAS_RELATED -> RelatedProduct -> REFERS_TO
2. Co-purchase: via customer PURCHASED history patterns
3. Vector: via Neo4j vector index similarity search

All Cypher queries are parameterized (no string concatenation) to
prevent injection attacks.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from neo4j import AsyncSession

from rag.providers.base import EmbeddingProvider

log = logging.getLogger(__name__)


@dataclass
class RetrievalCandidate:
    """A product candidate returned by a retrieval strategy."""

    sku: str
    name: str
    price: float
    stock_qty: int
    category_id: str = ""
    brand_id: str = ""
    attributes: str = "{}"
    score: float = 0.0
    retrieval_source: str = "unknown"
    confidence: float = 0.0
    lift: float = 1.0
    relation_type: str = ""
    description: str = ""

    @property
    def in_stock(self) -> bool:
        """Return True if the product is in stock."""
        return self.stock_qty > 0


async def retrieve_by_related_graph(
    session: AsyncSession,
    skus: list[str],
    limit: int = 50,
) -> list[RetrievalCandidate]:
    """Retrieve product candidates via reified RelatedProduct graph traversal.

    Traverses: (Product)-[:HAS_RELATED]->(RelatedProduct)-[:REFERS_TO]->(Product)

    Args:
        session: Active Neo4j session.
        skus: Source product SKUs to find related products for.
        limit: Maximum number of candidates to return.

    Returns:
        List of RetrievalCandidate ordered by confidence descending.
    """
    query = """
        MATCH (source:Product)-[:HAS_RELATED]->(rp:RelatedProduct)-[:REFERS_TO]->(target:Product)
        WHERE source.sku IN $skus AND NOT target.sku IN $skus
        OPTIONAL MATCH (target)-[:IN_CATEGORY]->(cat:Category)
        OPTIONAL MATCH (target)-[:MADE_BY]->(brand:Brand)
        RETURN DISTINCT
            target.sku AS sku,
            target.name AS name,
            target.price AS price,
            target.stock_qty AS stock_qty,
            target.description AS description,
            target.attributes AS attributes,
            coalesce(cat.id, '') AS category_id,
            coalesce(brand.id, '') AS brand_id,
            max(rp.confidence) AS confidence,
            max(rp.lift) AS lift,
            rp.relation_type AS relation_type
        ORDER BY confidence DESC
        LIMIT $limit
    """
    result = await session.run(query, skus=skus, limit=limit)
    candidates = []
    async for record in result:
        candidates.append(
            RetrievalCandidate(
                sku=record["sku"],
                name=record["name"],
                price=record["price"] or 0.0,
                stock_qty=record["stock_qty"] or 0,
                description=record["description"] or "",
                attributes=record["attributes"] or "{}",
                category_id=record["category_id"],
                brand_id=record["brand_id"],
                confidence=record["confidence"] or 0.0,
                lift=record["lift"] or 1.0,
                relation_type=record["relation_type"] or "",
                retrieval_source="related_graph",
            )
        )
    return candidates


async def retrieve_by_co_purchase(
    session: AsyncSession,
    skus: list[str],
    customer_id: str | None = None,
    limit: int = 50,
) -> list[RetrievalCandidate]:
    """Retrieve candidates via co-purchase patterns.

    Finds products frequently bought together with the source products,
    based on PURCHASED relationship patterns in the customer graph.

    Args:
        session: Active Neo4j session.
        skus: Source product SKUs.
        customer_id: Optional customer to exclude their own purchases.
        limit: Maximum number of candidates.

    Returns:
        List of RetrievalCandidate ordered by co-purchase frequency.
    """
    query = """
        MATCH (c:Customer)-[:PURCHASED]->(source:Product)
        WHERE source.sku IN $skus
        WITH c, collect(source.sku) AS bought_source
        MATCH (c)-[:PURCHASED]->(target:Product)
        WHERE NOT target.sku IN $skus
        OPTIONAL MATCH (target)-[:IN_CATEGORY]->(cat:Category)
        OPTIONAL MATCH (target)-[:MADE_BY]->(brand:Brand)
        WITH
            target.sku AS sku,
            target.name AS name,
            target.price AS price,
            target.stock_qty AS stock_qty,
            target.description AS description,
            target.attributes AS attributes,
            coalesce(cat.id, '') AS category_id,
            coalesce(brand.id, '') AS brand_id,
            count(DISTINCT c) AS co_buyers
        ORDER BY co_buyers DESC
        LIMIT $limit
        RETURN sku, name, price, stock_qty, description, attributes,
               category_id, brand_id, co_buyers,
               toFloat(co_buyers) / 100.0 AS confidence
    """
    result = await session.run(query, skus=skus, limit=limit)
    candidates = []
    async for record in result:
        candidates.append(
            RetrievalCandidate(
                sku=record["sku"],
                name=record["name"],
                price=record["price"] or 0.0,
                stock_qty=record["stock_qty"] or 0,
                description=record["description"] or "",
                attributes=record["attributes"] or "{}",
                category_id=record["category_id"],
                brand_id=record["brand_id"],
                confidence=min(record["confidence"] or 0.0, 1.0),
                retrieval_source="co_purchase",
            )
        )
    return candidates


async def retrieve_by_vector(
    session: AsyncSession,
    embedding: list[float],
    exclude_skus: list[str],
    limit: int = 50,
) -> list[RetrievalCandidate]:
    """Retrieve candidates via Neo4j vector index similarity.

    Uses the product_embedding_idx vector index for cosine similarity.
    Falls back gracefully if the vector index is not available.

    Args:
        session: Active Neo4j session.
        embedding: Query embedding vector.
        exclude_skus: SKUs to exclude from results.
        limit: Maximum number of candidates.

    Returns:
        List of RetrievalCandidate ordered by vector similarity.
    """
    query = """
        CALL db.index.vector.queryNodes('product_embedding_idx', $limit_padded, $embedding)
        YIELD node AS target, score
        WHERE NOT target.sku IN $exclude_skus AND target.embedding IS NOT NULL
        OPTIONAL MATCH (target)-[:IN_CATEGORY]->(cat:Category)
        OPTIONAL MATCH (target)-[:MADE_BY]->(brand:Brand)
        RETURN
            target.sku AS sku,
            target.name AS name,
            target.price AS price,
            target.stock_qty AS stock_qty,
            target.description AS description,
            target.attributes AS attributes,
            coalesce(cat.id, '') AS category_id,
            coalesce(brand.id, '') AS brand_id,
            score AS confidence
        ORDER BY score DESC
        LIMIT $limit
    """
    try:
        result = await session.run(
            query,
            embedding=embedding,
            exclude_skus=exclude_skus,
            limit=limit,
            limit_padded=limit + len(exclude_skus) + 10,
        )
        candidates = []
        async for record in result:
            candidates.append(
                RetrievalCandidate(
                    sku=record["sku"],
                    name=record["name"],
                    price=record["price"] or 0.0,
                    stock_qty=record["stock_qty"] or 0,
                    description=record["description"] or "",
                    attributes=record["attributes"] or "{}",
                    category_id=record["category_id"],
                    brand_id=record["brand_id"],
                    confidence=record["confidence"] or 0.0,
                    retrieval_source="vector",
                )
            )
        return candidates
    except Exception as exc:
        log.warning("Vector index query failed (index may not exist): %s", exc)
        return []


async def retrieve_analogs(
    session: AsyncSession,
    sku: str,
    price: float,
    price_tolerance: float = 0.30,
    limit: int = 20,
) -> list[RetrievalCandidate]:
    """Retrieve analog products for an out-of-stock item.

    Searches via ANALOG_OF relationships and same-category products,
    filtered by price tolerance.

    Args:
        session: Active Neo4j session.
        sku: SKU of the out-of-stock product.
        price: Original product price.
        price_tolerance: Maximum price deviation ratio (e.g. 0.3 = ±30%).
        limit: Maximum candidates.

    Returns:
        List of analog candidates, in-stock items first.
    """
    price_min = price * (1.0 - price_tolerance)
    price_max = price * (1.0 + price_tolerance)

    # Strategy 1: explicit ANALOG_OF relationships
    analog_query = """
        MATCH (source:Product {sku: $sku})-[ao:ANALOG_OF]->(analog:Product)
        WHERE analog.price >= $price_min AND analog.price <= $price_max
        OPTIONAL MATCH (analog)-[:IN_CATEGORY]->(cat:Category)
        OPTIONAL MATCH (analog)-[:MADE_BY]->(brand:Brand)
        RETURN DISTINCT
            analog.sku AS sku,
            analog.name AS name,
            analog.price AS price,
            analog.stock_qty AS stock_qty,
            analog.description AS description,
            analog.attributes AS attributes,
            coalesce(cat.id, '') AS category_id,
            coalesce(brand.id, '') AS brand_id,
            coalesce(ao.similarity, 0.8) AS similarity,
            'analog_of' AS retrieval_source
        ORDER BY analog.stock_qty DESC, similarity DESC
        LIMIT $limit
    """

    # Strategy 2: same-category products
    category_query = """
        MATCH (source:Product {sku: $sku})-[:IN_CATEGORY]->(cat:Category)
        MATCH (candidate:Product)-[:IN_CATEGORY]->(cat)
        WHERE candidate.sku <> $sku
          AND candidate.price >= $price_min
          AND candidate.price <= $price_max
        OPTIONAL MATCH (candidate)-[:MADE_BY]->(brand:Brand)
        RETURN DISTINCT
            candidate.sku AS sku,
            candidate.name AS name,
            candidate.price AS price,
            candidate.stock_qty AS stock_qty,
            candidate.description AS description,
            candidate.attributes AS attributes,
            coalesce(cat.id, '') AS category_id,
            coalesce(brand.id, '') AS brand_id,
            0.6 AS similarity,
            'same_category' AS retrieval_source
        ORDER BY candidate.stock_qty DESC, candidate.price ASC
        LIMIT $limit
    """

    candidates_by_sku: dict[str, RetrievalCandidate] = {}

    # Run both strategies
    for query in [analog_query, category_query]:
        result = await session.run(
            query, sku=sku, price_min=price_min, price_max=price_max, limit=limit
        )
        async for record in result:
            sku_val = record["sku"]
            if sku_val not in candidates_by_sku:
                candidates_by_sku[sku_val] = RetrievalCandidate(
                    sku=sku_val,
                    name=record["name"],
                    price=record["price"] or 0.0,
                    stock_qty=record["stock_qty"] or 0,
                    description=record["description"] or "",
                    attributes=record["attributes"] or "{}",
                    category_id=record["category_id"],
                    brand_id=record["brand_id"],
                    confidence=record["similarity"] or 0.6,
                    retrieval_source=record["retrieval_source"],
                )

    # Sort: in-stock first, then by similarity
    results = sorted(
        candidates_by_sku.values(),
        key=lambda c: (0 if c.in_stock else 1, -c.confidence),
    )
    return results[:limit]


def reciprocal_rank_fusion(
    result_lists: list[list[RetrievalCandidate]],
    weights: list[float] | None = None,
    k: int = 60,
) -> list[RetrievalCandidate]:
    """Merge multiple retrieval result lists using Reciprocal Rank Fusion.

    RRF score for document d: sum_i( weight_i / (k + rank_i(d)) )

    Args:
        result_lists: List of ranked candidate lists from different strategies.
        weights: Per-list weights (default: equal weights).
        k: RRF smoothing constant (typically 60).

    Returns:
        Merged and deduplicated list ordered by RRF score.
    """
    if weights is None:
        weights = [1.0] * len(result_lists)

    rrf_scores: dict[str, float] = {}
    candidates_by_sku: dict[str, RetrievalCandidate] = {}

    for result_list, weight in zip(result_lists, weights, strict=False):
        for rank, candidate in enumerate(result_list, start=1):
            rrf_score = weight / (k + rank)
            rrf_scores[candidate.sku] = rrf_scores.get(candidate.sku, 0.0) + rrf_score
            # Keep the candidate from the highest-confidence source
            if candidate.sku not in candidates_by_sku or (
                candidate.confidence > candidates_by_sku[candidate.sku].confidence
            ):
                candidates_by_sku[candidate.sku] = candidate

    # Sort by RRF score and attach it as the final score
    sorted_skus = sorted(rrf_scores, key=lambda s: rrf_scores[s], reverse=True)
    merged = []
    for sku_key in sorted_skus:
        candidate = candidates_by_sku[sku_key]
        candidate.score = rrf_scores[sku_key]
        merged.append(candidate)
    return merged
