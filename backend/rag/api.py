"""FastAPI router for RAG recommendation endpoints.

Endpoints:
    POST /api/recommendations/related  - Related product recommendations
    POST /api/recommendations/analogs  - Analog products for out-of-stock items

Security:
    - Input validated via Pydantic v2
    - Cypher queries parameterized (no injection)
    - LLM prompts hardened against prompt injection
    - Customer IDs not logged
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from core.config import Settings, get_settings
from core.database import get_session
from rag.generation import generate_analog_reason, generate_recommendation_reason
from rag.personalization import get_customer_profile
from rag.providers.base import EmbeddingProvider, LLMProvider
from rag.providers.mock_provider import MockEmbeddingProvider, MockLLMProvider
from rag.providers.openai_provider import OpenAIEmbeddingProvider, OpenAILLMProvider
from rag.ranking import rank_candidates
from rag.retrieval import (
    reciprocal_rank_fusion,
    retrieve_analogs,
    retrieve_by_co_purchase,
    retrieve_by_related_graph,
    retrieve_by_vector,
)

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


def get_embedding_provider(settings: Settings = Depends(get_settings)) -> EmbeddingProvider:
    """Return the configured embedding provider."""
    if settings.embedding_provider == "openai" and settings.openai_api_key:
        return OpenAIEmbeddingProvider()
    return MockEmbeddingProvider(dims=settings.embedding_dimensions)


def get_llm_provider(settings: Settings = Depends(get_settings)) -> LLMProvider:
    """Return the configured LLM provider."""
    if settings.llm_provider == "openai" and settings.openai_api_key:
        return OpenAILLMProvider()
    return MockLLMProvider()


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class RelatedRequest(BaseModel):
    """Request body for related product recommendations."""

    customer_id: str = Field(..., min_length=1, max_length=100, description="Customer identifier")
    skus: list[str] = Field(
        ..., min_length=1, max_length=20, description="Source product SKU(s) (basket or single item)"
    )
    limit: int = Field(default=10, ge=1, le=50, description="Maximum recommendations to return")


class AnalogRequest(BaseModel):
    """Request body for analog product search."""

    sku: str = Field(..., min_length=1, max_length=100, description="SKU of the out-of-stock product")
    limit: int = Field(default=10, ge=1, le=50, description="Maximum analogs to return")
    include_order: bool = Field(default=True, description="Include 'under order' items if no stock")


class RecommendationItem(BaseModel):
    """A single recommendation result item."""

    sku: str
    name: str
    price: float
    currency: str = "RUB"
    score: float
    in_stock: bool
    reason: str
    relation_type: str = ""
    confidence: float = 0.0


class AnalogItem(BaseModel):
    """A single analog result item."""

    sku: str
    name: str
    price: float
    currency: str = "RUB"
    score: float
    in_stock: bool
    under_order: bool = False
    lead_time_days: int | None = None
    supplier_name: str | None = None
    similarity: float
    reason: str
    attribute_comparison: dict[str, Any] = Field(default_factory=dict)


class RelatedResponse(BaseModel):
    """Response for related product recommendations."""

    customer_id: str
    source_skus: list[str]
    recommendations: list[RecommendationItem]
    total: int


class AnalogResponse(BaseModel):
    """Response for analog product search."""

    original_sku: str
    original_name: str
    analogs: list[AnalogItem]
    total: int
    has_in_stock: bool


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/related",
    response_model=RelatedResponse,
    summary="Get related product recommendations",
    description=(
        "Returns personalized related product recommendations "
        "using hybrid retrieval (graph + co-purchase + vector)."
    ),
)
async def get_related_recommendations(
    request: RelatedRequest,
    settings: Settings = Depends(get_settings),
    embedding_provider: EmbeddingProvider = Depends(get_embedding_provider),
    llm_provider: LLMProvider = Depends(get_llm_provider),
) -> RelatedResponse:
    """Return personalized related product recommendations."""
    async with get_session() as session:
        profile = await get_customer_profile(session, request.customer_id)

        # 1. Graph-based retrieval
        graph_candidates = await retrieve_by_related_graph(
            session, request.skus, limit=settings.rag_max_candidates
        )

        # 2. Co-purchase retrieval
        copurchase_candidates = await retrieve_by_co_purchase(
            session, request.skus, limit=settings.rag_max_candidates
        )

        # 3. Vector similarity retrieval
        first_product_query = await session.run(
            "MATCH (p:Product {sku: $sku}) RETURN p.name AS name, p.price AS price, p.description AS desc",
            sku=request.skus[0],
        )
        first_record = await first_product_query.single()
        original_product = {"name": "", "price": 0.0, "category_id": "", "description": ""}
        if first_record:
            original_product = {
                "name": first_record["name"] or "",
                "price": first_record["price"] or 0.0,
                "description": first_record["desc"] or "",
                "category_id": "",
            }

        query_text = f"{original_product['name']} {original_product['description']}".strip()
        if query_text:
            embedding = await embedding_provider.embed(query_text)
            vector_candidates = await retrieve_by_vector(
                session, embedding, exclude_skus=request.skus, limit=settings.rag_max_candidates
            )
        else:
            vector_candidates = []

        # Fusion
        merged = reciprocal_rank_fusion(
            [graph_candidates, copurchase_candidates, vector_candidates],
            weights=[
                settings.rank_weight_related,
                settings.rank_weight_co_purchase,
                settings.rank_weight_vector,
            ],
        )

        # Ranking
        reference_price = float(original_product.get("price") or 0.0)
        ranked = rank_candidates(merged, profile, reference_price, settings, limit=request.limit)

        # Explanation generation
        reason_text = await generate_recommendation_reason(
            llm_provider,
            original_product,
            ranked,
            customer_segment=profile.segment,
        )

        recommendations = [
            RecommendationItem(
                sku=c.sku,
                name=c.name,
                price=c.price,
                score=round(c.score, 4),
                in_stock=c.in_stock,
                reason=reason_text,
                relation_type=c.relation_type,
                confidence=round(c.confidence, 4),
            )
            for c in ranked
        ]

    return RelatedResponse(
        customer_id=request.customer_id,
        source_skus=request.skus,
        recommendations=recommendations,
        total=len(recommendations),
    )


@router.post(
    "/analogs",
    response_model=AnalogResponse,
    summary="Get analog products for out-of-stock item",
    description="Finds in-stock analogs or 'under order' alternatives for an out-of-stock product.",
)
async def get_analogs(
    request: AnalogRequest,
    settings: Settings = Depends(get_settings),
    llm_provider: LLMProvider = Depends(get_llm_provider),
) -> AnalogResponse:
    """Find analog products for an out-of-stock item."""
    async with get_session() as session:
        orig_result = await session.run(
            """
            MATCH (p:Product {sku: $sku})
            OPTIONAL MATCH (p)-[:IN_CATEGORY]->(c:Category)
            OPTIONAL MATCH (p)-[:MADE_BY]->(b:Brand)
            RETURN p.name AS name, p.price AS price, p.stock_qty AS stock_qty,
                   p.attributes AS attributes, p.description AS description,
                   coalesce(c.id, '') AS category_id,
                   coalesce(b.name, '') AS brand_name
            """,
            sku=request.sku,
        )
        orig_record = await orig_result.single()
        if not orig_record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with SKU '{request.sku}' not found",
            )

        original_name = orig_record["name"] or request.sku
        original_price = float(orig_record["price"] or 0.0)
        original_dict = {
            "name": original_name,
            "price": original_price,
            "category_id": orig_record["category_id"],
        }

        # Retrieve analogs
        analog_candidates = await retrieve_analogs(
            session,
            sku=request.sku,
            price=original_price,
            price_tolerance=settings.rag_analog_price_tolerance,
            limit=request.limit * 3,
        )

        in_stock_analogs = [c for c in analog_candidates if c.in_stock]
        under_order_analogs = [c for c in analog_candidates if not c.in_stock]

        final_candidates = in_stock_analogs
        if not final_candidates and request.include_order:
            final_candidates = under_order_analogs

        final_candidates = final_candidates[: request.limit]

        analog_items = []
        for candidate in final_candidates:
            reason = await generate_analog_reason(llm_provider, original_dict, candidate)

            lead_time = None
            supplier_name = None
            under_order = not candidate.in_stock

            if under_order:
                sup_result = await session.run(
                    """
                    MATCH (s:Supplier)-[r:SUPPLIES]->(p:Product {sku: $sku})
                    RETURN s.name AS name, r.lead_time_days AS lead_time
                    ORDER BY r.lead_time_days ASC
                    LIMIT 1
                    """,
                    sku=candidate.sku,
                )
                sup_record = await sup_result.single()
                if sup_record:
                    lead_time = sup_record["lead_time"]
                    supplier_name = sup_record["name"]

            analog_items.append(
                AnalogItem(
                    sku=candidate.sku,
                    name=candidate.name,
                    price=candidate.price,
                    score=round(candidate.score, 4),
                    in_stock=candidate.in_stock,
                    under_order=under_order,
                    lead_time_days=lead_time,
                    supplier_name=supplier_name,
                    similarity=round(candidate.confidence, 4),
                    reason=reason,
                )
            )

    return AnalogResponse(
        original_sku=request.sku,
        original_name=original_name,
        analogs=analog_items,
        total=len(analog_items),
        has_in_stock=len(in_stock_analogs) > 0,
    )
