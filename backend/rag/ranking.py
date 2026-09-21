"""Ranking and personalization scoring for RAG candidates.

Applies weighted ranking based on:
- RRF score from retrieval
- Stock availability
- Price alignment with customer segment
- Brand affinity
- Confidence/lift from RelatedProduct nodes
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from core.config import Settings
from rag.retrieval import RetrievalCandidate

log = logging.getLogger(__name__)


@dataclass
class CustomerProfile:
    """Lightweight customer profile for personalization scoring."""

    customer_id: str
    segment: str = "standard"
    preferred_brand_ids: list[str] | None = None
    avg_purchase_price: float | None = None
    purchase_count: int = 0

    def __post_init__(self) -> None:
        if self.preferred_brand_ids is None:
            self.preferred_brand_ids = []


SEGMENT_PRICE_MULTIPLIER: dict[str, tuple[float, float]] = {
    "budget": (0.5, 1.0),     # Prefer cheaper options
    "standard": (0.7, 1.5),   # Middle range
    "premium": (1.0, 3.0),    # Prefer premium
    "b2b": (0.8, 2.0),        # Wide range, prefers reliability
}


def score_stock_availability(candidate: RetrievalCandidate) -> float:
    """Score based on stock availability: 1.0 if in stock, 0.0 if not."""
    return 1.0 if candidate.in_stock else 0.0


def score_price_alignment(
    candidate: RetrievalCandidate,
    profile: CustomerProfile,
    reference_price: float,
) -> float:
    """Score based on price alignment with customer segment expectations.

    Returns 1.0 for perfect alignment, lower for out-of-range prices.
    """
    if reference_price <= 0:
        return 0.5  # Neutral if no reference

    seg = profile.segment
    low_mult, high_mult = SEGMENT_PRICE_MULTIPLIER.get(seg, (0.7, 1.5))
    price_low = reference_price * low_mult
    price_high = reference_price * high_mult

    if price_low <= candidate.price <= price_high:
        return 1.0
    elif candidate.price < price_low:
        # Cheaper than expected range
        ratio = candidate.price / price_low if price_low > 0 else 1.0
        return max(0.0, ratio)
    else:
        # More expensive than expected range
        ratio = price_high / candidate.price if candidate.price > 0 else 1.0
        return max(0.0, ratio)


def score_brand_affinity(
    candidate: RetrievalCandidate,
    profile: CustomerProfile,
) -> float:
    """Score based on customer's brand preference history."""
    if not profile.preferred_brand_ids:
        return 0.5  # Neutral if no preferences known
    if candidate.brand_id in profile.preferred_brand_ids:
        return 1.0
    return 0.2


def compute_final_score(
    candidate: RetrievalCandidate,
    profile: CustomerProfile,
    reference_price: float,
    settings: Settings,
) -> float:
    """Compute weighted final ranking score.

    Combines RRF score, stock, price alignment, brand affinity,
    and confidence/lift from RelatedProduct metadata.

    Args:
        candidate: Retrieved product candidate.
        profile: Customer profile for personalization.
        reference_price: Price of the original/basket product.
        settings: Application settings containing ranking weights.

    Returns:
        Final weighted score in range [0.0, 1.0].
    """
    # Normalize RRF score (typically 0..0.02) to [0, 1]
    normalized_rrf = min(candidate.score * 50, 1.0)

    stock_score = score_stock_availability(candidate)
    price_score = score_price_alignment(candidate, profile, reference_price)
    brand_score = score_brand_affinity(candidate, profile)

    # Confidence/lift from RelatedProduct (already 0..1 for confidence)
    confidence_score = min(candidate.confidence, 1.0)

    final = (
        settings.rank_weight_related * confidence_score
        + settings.rank_weight_co_purchase * normalized_rrf
        + settings.rank_weight_vector * normalized_rrf
        + settings.rank_weight_stock * stock_score
        + settings.rank_weight_price * price_score
    )
    # Brand affinity adds a bonus (not part of main weights)
    final = final * (1.0 + 0.1 * brand_score)

    return min(final, 1.0)


def rank_candidates(
    candidates: list[RetrievalCandidate],
    profile: CustomerProfile,
    reference_price: float,
    settings: Settings,
    limit: int = 10,
) -> list[RetrievalCandidate]:
    """Rank and limit a list of candidates using personalized scoring.

    Args:
        candidates: Merged candidates from retrieval strategies.
        profile: Customer profile.
        reference_price: Price reference for price alignment scoring.
        settings: Application settings.
        limit: Maximum number of results.

    Returns:
        Top-N candidates sorted by final score descending.
    """
    for candidate in candidates:
        candidate.score = compute_final_score(candidate, profile, reference_price, settings)

    return sorted(candidates, key=lambda c: c.score, reverse=True)[:limit]
