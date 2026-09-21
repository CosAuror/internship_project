"""Benchmark script to measure latency and throughput of RAG and Graph algorithms."""
from __future__ import annotations

import asyncio
import time

from core.config import get_settings
from rag.generation import generate_analog_reason, generate_recommendation_reason
from rag.providers.mock_provider import MockEmbeddingProvider, MockLLMProvider
from rag.ranking import CustomerProfile, rank_candidates
from rag.retrieval import RetrievalCandidate, reciprocal_rank_fusion


async def benchmark_rag_pipeline() -> dict[str, float]:
    """Measure latency of ranking, RRF, embedding generation and LLM explanation."""
    settings = get_settings()
    llm = MockLLMProvider()
    embedder = MockEmbeddingProvider(dims=1536)

    # 1. Embedding latency
    t0 = time.perf_counter()
    _ = await embedder.embed("Смартфон Samsung Galaxy A54 черного цвета 128ГБ")
    t_embed_ms = (time.perf_counter() - t0) * 1000

    # 2. RRF Fusion with 1000 candidates across 3 lists
    list1 = [
        RetrievalCandidate(f"SKU-{i}", f"Product {i}", 1000.0 + i, 10, confidence=0.9 - i * 0.0005)
        for i in range(1000)
    ]
    list2 = [
        RetrievalCandidate(f"SKU-{i}", f"Product {i}", 1000.0 + i, 10, confidence=0.8 - i * 0.0005)
        for i in range(500, 1500)
    ]
    list3 = [
        RetrievalCandidate(f"SKU-{i}", f"Product {i}", 1000.0 + i, 10, confidence=0.7 - i * 0.0005)
        for i in range(200, 1200)
    ]

    t0 = time.perf_counter()
    merged = reciprocal_rank_fusion([list1, list2, list3])
    t_rrf_ms = (time.perf_counter() - t0) * 1000

    # 3. Personalized Ranking of 1500 merged candidates
    profile = CustomerProfile("cust-0001", "premium", ["brand-samsung"], 50000.0, 10)
    t0 = time.perf_counter()
    ranked = rank_candidates(merged, profile, reference_price=45000.0, settings=settings, limit=10)
    t_rank_ms = (time.perf_counter() - t0) * 1000

    # 4. LLM Generation
    original = {"name": "Смартфон Samsung", "price": 45000.0, "category_id": "cat-android"}
    t0 = time.perf_counter()
    _ = await generate_recommendation_reason(llm, original, ranked, customer_segment="premium")
    t_gen_ms = (time.perf_counter() - t0) * 1000

    # 5. Analog Generation
    t0 = time.perf_counter()
    _ = await generate_analog_reason(llm, original, ranked[0])
    t_analog_gen_ms = (time.perf_counter() - t0) * 1000

    total_pipeline_ms = t_embed_ms + t_rrf_ms + t_rank_ms + t_gen_ms

    return {
        "embedding_ms": round(t_embed_ms, 2),
        "rrf_fusion_1500_nodes_ms": round(t_rrf_ms, 2),
        "personalized_ranking_1500_nodes_ms": round(t_rank_ms, 2),
        "llm_recommendation_gen_ms": round(t_gen_ms, 2),
        "llm_analog_gen_ms": round(t_analog_gen_ms, 2),
        "total_rag_pipeline_ms": round(total_pipeline_ms, 2),
        "merged_candidates_count": len(merged),
    }


def main() -> None:
    results = asyncio.run(benchmark_rag_pipeline())
    print("=== RAG & Graph Benchmark Results ===")
    for k, v in results.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
