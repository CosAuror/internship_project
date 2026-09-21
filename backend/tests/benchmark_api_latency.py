"""Benchmark measuring p50 and p95 latency for REST endpoints across 30 iterations."""
from __future__ import annotations

import asyncio
import sys
import time
from unittest.mock import AsyncMock, patch

import numpy as np
from httpx import ASGITransport, AsyncClient

from main import app
from rag.ranking import CustomerProfile
from rag.retrieval import RetrievalCandidate

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass


async def measure_latencies() -> None:
    """Measure p50/p95 for 30 requests to /related, /analogs, and /subgraph."""
    mock_session = AsyncMock()

    # Setup mock data for fast local benchmarking
    mock_candidates = [
        RetrievalCandidate(f"SKU-{i}", f"Product {i}", 1000.0 + i, 10, confidence=0.85)
        for i in range(50)
    ]
    mock_subgraph = {
        "nodes": [
            {
                "id": f"N-{i}",
                "type": "Product",
                "label": f"Node {i}",
                "group": "Product",
                "val": 1.0,
                "in_stock": True,
                "properties": {"price": 1000.0},
            }
            for i in range(1000)
        ],
        "links": [{"source": f"N-{i}", "target": f"N-{i+1}", "type": "IN_CATEGORY", "weight": 1.0} for i in range(999)],
        "center": "N-0",
        "depth": 2,
        "node_count": 1000,
        "link_count": 999,
    }

    mock_prod_res = AsyncMock()
    mock_prod_res.single = AsyncMock(return_value={"name": "Product 1", "price": 1000.0, "desc": "Desc", "category_id": "cat-1"})
    mock_session.run = AsyncMock(return_value=mock_prod_res)

    with patch("rag.api.get_session") as mock_rag_ctx, \
         patch("graph.api.get_session") as mock_graph_ctx, \
         patch("rag.api.get_customer_profile", AsyncMock(return_value=CustomerProfile("c1", "standard"))), \
         patch("rag.api.retrieve_by_related_graph", AsyncMock(return_value=mock_candidates)), \
         patch("rag.api.retrieve_by_co_purchase", AsyncMock(return_value=[])), \
         patch("rag.api.retrieve_by_vector", AsyncMock(return_value=[])), \
         patch("rag.api.retrieve_analogs", AsyncMock(return_value=mock_candidates[:10])), \
         patch("graph.api.get_subgraph", AsyncMock(return_value=mock_subgraph)):

        mock_rag_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_rag_ctx.return_value.__aexit__ = AsyncMock(return_value=False)
        mock_graph_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_graph_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            endpoints = [
                ("POST /api/recommendations/related", "/api/recommendations/related", {"customer_id": "c1", "skus": ["SKU-1"], "limit": 10}, "POST"),
                ("POST /api/recommendations/analogs", "/api/recommendations/analogs", {"sku": "SKU-1", "limit": 10}, "POST"),
                ("GET /api/graph/subgraph (depth=1)", "/api/graph/subgraph?center=SKU-1&depth=1&limit=1000", None, "GET"),
                ("GET /api/graph/subgraph (depth=2)", "/api/graph/subgraph?center=SKU-1&depth=2&limit=1000", None, "GET"),
                ("GET /api/graph/subgraph (depth=3)", "/api/graph/subgraph?center=SKU-1&depth=3&limit=1000", None, "GET"),
            ]

            print("=== API Latency Benchmark (30 iterations per endpoint) ===")
            for name, path, payload, method in endpoints:
                times = []
                # Warmup
                if method == "POST":
                    await client.post(path, json=payload)
                else:
                    await client.get(path)

                for _ in range(30):
                    t0 = time.perf_counter()
                    if method == "POST":
                        res = await client.post(path, json=payload)
                    else:
                        res = await client.get(path)
                    t1 = time.perf_counter()
                    if res.status_code != 200:
                        print(f"Error on {name}: {res.status_code} {res.text}")
                    assert res.status_code == 200
                    times.append((t1 - t0) * 1000)

                p50 = np.percentile(times, 50)
                p95 = np.percentile(times, 95)
                avg = np.mean(times)
                print(f"  {name:38s} | avg: {avg:6.2f} ms | p50: {p50:6.2f} ms | p95: {p95:6.2f} ms")


if __name__ == "__main__":
    asyncio.run(measure_latencies())
