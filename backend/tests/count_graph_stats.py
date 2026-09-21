"""Count nodes and relationships in Neo4j AuraDB by type."""
from __future__ import annotations

import asyncio
import sys

from neo4j import AsyncGraphDatabase

from core.config import get_settings

if sys.stdout.encoding != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass


async def print_graph_stats() -> None:
    settings = get_settings()
    driver = AsyncGraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )

    async with driver.session(database=settings.neo4j_database) as session:
        print("=== Neo4j AuraDB Live Graph Statistics ===")

        # Nodes by label
        node_res = await session.run(
            """
            MATCH (n)
            RETURN head(labels(n)) AS label, count(n) AS count
            ORDER BY count DESC
            """
        )
        print("\n--- Nodes by Label ---")
        total_nodes = 0
        async for r in node_res:
            lbl = r["label"] or "Unlabeled"
            cnt = r["count"]
            total_nodes += cnt
            print(f"  {lbl:20s}: {cnt:5d}")
        print(f"  {'TOTAL NODES':20s}: {total_nodes:5d}")

        # Relationships by type
        rel_res = await session.run(
            """
            MATCH ()-[r]->()
            RETURN type(r) AS rel_type, count(r) AS count
            ORDER BY count DESC
            """
        )
        print("\n--- Relationships by Type ---")
        total_rels = 0
        async for r in rel_res:
            rel = r["rel_type"]
            cnt = r["count"]
            total_rels += cnt
            print(f"  {rel:20s}: {cnt:5d}")
        print(f"  {'TOTAL RELS':20s}: {total_rels:5d}")

        # Stock qty = 0 count
        stock_res = await session.run(
            """
            MATCH (p:Product)
            RETURN
                count(p) AS total_products,
                sum(CASE WHEN p.stock_qty = 0 THEN 1 ELSE 0 END) AS out_of_stock,
                sum(CASE WHEN p.stock_qty > 0 THEN 1 ELSE 0 END) AS in_stock
            """
        )
        st = await stock_res.single()
        if st:
            print("\n--- Product Stock Distribution ---")
            print(f"  Total Products      : {st['total_products']}")
            print(f"  In Stock (qty > 0)  : {st['in_stock']}")
            print(f"  Out of Stock (qty=0): {st['out_of_stock']} ({st['out_of_stock']*100/st['total_products']:.1f}%)")

    await driver.close()


if __name__ == "__main__":
    asyncio.run(print_graph_stats())
