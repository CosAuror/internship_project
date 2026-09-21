import asyncio
import logging
import sys
import time

import numpy as np
from httpx import ASGITransport, AsyncClient

from core.database import close_driver, init_driver
from main import app

logging.getLogger("neo4j.notifications").setLevel(logging.ERROR)

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass


async def run_live_benchmarks() -> None:
    """Benchmark endpoints against live Neo4j AuraDB across 30 iterations."""
    await init_driver()

    try:
        from core.database import get_session
        async with get_session() as session:
            res = await session.run("MATCH (p:Product) RETURN p.sku AS sku LIMIT 1")
            rec = await res.single()
            test_sku = rec["sku"] if rec else "ANDR-00001"
            print(f"Using live product SKU for benchmark: {test_sku}")

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            endpoints = [
                (
                    "POST /api/recommendations/related",
                    "/api/recommendations/related",
                    {"customer_id": "cust-001", "skus": [test_sku], "limit": 10},
                    "POST",
                ),
                (
                    "POST /api/recommendations/analogs",
                    "/api/recommendations/analogs",
                    {"sku": test_sku, "limit": 10},
                    "POST",
                ),
                (
                    "GET /api/graph/subgraph (depth=1)",
                    f"/api/graph/subgraph?center={test_sku}&depth=1&limit=1000",
                    None,
                    "GET",
                ),
                (
                    "GET /api/graph/subgraph (depth=2)",
                    f"/api/graph/subgraph?center={test_sku}&depth=2&limit=1000",
                    None,
                    "GET",
                ),
                (
                    "GET /api/graph/subgraph (depth=3)",
                    f"/api/graph/subgraph?center={test_sku}&depth=3&limit=1000",
                    None,
                    "GET",
                ),
            ]

            print("=== Live AuraDB API Latency Benchmark (30 iterations per endpoint) ===")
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
                    assert res.status_code == 200, f"Failed on {name}: {res.status_code} {res.text}"
                    times.append((t1 - t0) * 1000)

                p50 = float(np.percentile(times, 50))
                p95 = float(np.percentile(times, 95))
                avg = float(np.mean(times))
                print(f"  {name:38s} | avg: {avg:6.1f} ms | p50: {p50:6.1f} ms | p95: {p95:6.1f} ms")

    finally:
        await close_driver()


if __name__ == "__main__":
    asyncio.run(run_live_benchmarks())
