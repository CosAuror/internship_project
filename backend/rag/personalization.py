"""Customer profile retrieval for personalization.

Retrieves customer purchase history and preferences from Neo4j
to enable personalized recommendation ranking.
Never logs customer IDs or personal data.
"""
from __future__ import annotations

import logging

from neo4j import AsyncSession

from rag.ranking import CustomerProfile

log = logging.getLogger(__name__)


async def get_customer_profile(
    session: AsyncSession,
    customer_id: str,
) -> CustomerProfile:
    """Fetch customer profile and purchase preferences from Neo4j.

    Args:
        session: Active Neo4j session.
        customer_id: Customer identifier. Not logged.

    Returns:
        CustomerProfile with segment, preferred brands, and price stats.
    """
    query = """
        MATCH (c:Customer {id: $customer_id})
        OPTIONAL MATCH (c)-[:PURCHASED]->(p:Product)-[:MADE_BY]->(b:Brand)
        OPTIONAL MATCH (c)-[:PURCHASED]->(p2:Product)
        RETURN
            c.segment AS segment,
            collect(DISTINCT b.id) AS preferred_brands,
            avg(p2.price) AS avg_price,
            count(DISTINCT p2) AS purchase_count
    """
    result = await session.run(query, customer_id=customer_id)
    record = await result.single()

    if record is None:
        log.debug("Customer not found, using default profile")
        return CustomerProfile(
            customer_id=customer_id,
            segment="standard",
        )

    return CustomerProfile(
        customer_id=customer_id,
        segment=record["segment"] or "standard",
        preferred_brand_ids=record["preferred_brands"] or [],
        avg_purchase_price=record["avg_price"],
        purchase_count=record["purchase_count"] or 0,
    )
