"""Unit tests for ranking and scoring functions."""
from __future__ import annotations

from core.config import Settings
from rag.ranking import (
    CustomerProfile,
    rank_candidates,
    score_brand_affinity,
    score_price_alignment,
    score_stock_availability,
)
from rag.retrieval import RetrievalCandidate, reciprocal_rank_fusion


class TestStockScoring:
    """Tests for stock availability scoring."""

    def test_in_stock_scores_one(self) -> None:
        candidate = RetrievalCandidate(sku="A", name="Test", price=100.0, stock_qty=10)
        assert score_stock_availability(candidate) == 1.0

    def test_out_of_stock_scores_zero(self) -> None:
        candidate = RetrievalCandidate(sku="B", name="Test", price=100.0, stock_qty=0)
        assert score_stock_availability(candidate) == 0.0

    def test_boundary_stock_one(self) -> None:
        candidate = RetrievalCandidate(sku="C", name="Test", price=100.0, stock_qty=1)
        assert score_stock_availability(candidate) == 1.0


class TestPriceAlignment:
    """Tests for price alignment scoring."""

    def test_perfect_price_match(self) -> None:
        profile = CustomerProfile(customer_id="c1", segment="standard")
        candidate = RetrievalCandidate(sku="A", name="Test", price=1000.0, stock_qty=5)
        score = score_price_alignment(candidate, profile, reference_price=1000.0)
        assert score == 1.0

    def test_premium_prefers_expensive(self) -> None:
        profile = CustomerProfile(customer_id="c2", segment="premium")
        cheap = RetrievalCandidate(sku="A", name="Cheap", price=500.0, stock_qty=5)
        expensive = RetrievalCandidate(sku="B", name="Expensive", price=2000.0, stock_qty=5)
        cheap_score = score_price_alignment(cheap, profile, reference_price=1000.0)
        expensive_score = score_price_alignment(expensive, profile, reference_price=1000.0)
        assert expensive_score >= cheap_score

    def test_budget_prefers_cheap(self) -> None:
        profile = CustomerProfile(customer_id="c3", segment="budget")
        cheap = RetrievalCandidate(sku="A", name="Cheap", price=700.0, stock_qty=5)
        expensive = RetrievalCandidate(sku="B", name="Expensive", price=3000.0, stock_qty=5)
        cheap_score = score_price_alignment(cheap, profile, reference_price=1000.0)
        expensive_score = score_price_alignment(expensive, profile, reference_price=1000.0)
        assert cheap_score > expensive_score

    def test_zero_reference_price_neutral(self) -> None:
        profile = CustomerProfile(customer_id="c4", segment="standard")
        candidate = RetrievalCandidate(sku="A", name="Test", price=100.0, stock_qty=5)
        score = score_price_alignment(candidate, profile, reference_price=0.0)
        assert score == 0.5


class TestBrandAffinity:
    """Tests for brand affinity scoring."""

    def test_preferred_brand_scores_one(self) -> None:
        profile = CustomerProfile(customer_id="c1", preferred_brand_ids=["brand-samsung"])
        candidate = RetrievalCandidate(sku="A", name="Test", price=100.0, stock_qty=5, brand_id="brand-samsung")
        assert score_brand_affinity(candidate, profile) == 1.0

    def test_non_preferred_brand_low_score(self) -> None:
        profile = CustomerProfile(customer_id="c1", preferred_brand_ids=["brand-samsung"])
        candidate = RetrievalCandidate(sku="A", name="Test", price=100.0, stock_qty=5, brand_id="brand-apple")
        assert score_brand_affinity(candidate, profile) == 0.2

    def test_no_preferences_neutral(self) -> None:
        profile = CustomerProfile(customer_id="c1", preferred_brand_ids=[])
        candidate = RetrievalCandidate(sku="A", name="Test", price=100.0, stock_qty=5, brand_id="brand-apple")
        assert score_brand_affinity(candidate, profile) == 0.5


class TestRRF:
    """Tests for Reciprocal Rank Fusion."""

    def test_rrf_merges_lists(self) -> None:
        list1 = [
            RetrievalCandidate(sku="A", name="A", price=100, stock_qty=5, score=0.9),
            RetrievalCandidate(sku="B", name="B", price=200, stock_qty=5, score=0.8),
        ]
        list2 = [
            RetrievalCandidate(sku="B", name="B", price=200, stock_qty=5, score=0.7),
            RetrievalCandidate(sku="C", name="C", price=300, stock_qty=5, score=0.6),
        ]
        merged = reciprocal_rank_fusion([list1, list2])
        skus = [c.sku for c in merged]
        assert "B" in skus
        assert "A" in skus
        assert "C" in skus
        assert merged[0].sku == "B"

    def test_rrf_deduplicates(self) -> None:
        list1 = [RetrievalCandidate(sku="A", name="A", price=100, stock_qty=5)]
        list2 = [RetrievalCandidate(sku="A", name="A", price=100, stock_qty=5)]
        merged = reciprocal_rank_fusion([list1, list2])
        assert len(merged) == 1

    def test_rrf_empty_lists(self) -> None:
        merged = reciprocal_rank_fusion([[], []])
        assert merged == []

    def test_rrf_single_list(self) -> None:
        lst = [RetrievalCandidate(sku="A", name="A", price=100, stock_qty=5)]
        merged = reciprocal_rank_fusion([lst])
        assert len(merged) == 1
        assert merged[0].sku == "A"


class TestRankCandidates:
    """Tests for the full ranking pipeline."""

    def test_rank_respects_limit(self, sample_candidates: list[RetrievalCandidate], settings: Settings) -> None:
        profile = CustomerProfile(customer_id="c1", segment="standard")
        ranked = rank_candidates(sample_candidates, profile, 1000.0, settings, limit=2)
        assert len(ranked) <= 2

    def test_rank_returns_scores(self, sample_candidates: list[RetrievalCandidate], settings: Settings) -> None:
        profile = CustomerProfile(customer_id="c1", segment="standard")
        ranked = rank_candidates(sample_candidates, profile, 1000.0, settings)
        for candidate in ranked:
            assert 0.0 <= candidate.score <= 1.2
