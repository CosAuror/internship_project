"""Integration tests for live Cypher queries against Neo4j.

These tests run against a real Neo4j database instance.
If Neo4j is not available at the configured URI, tests are automatically skipped.
"""
from __future__ import annotations

import pytest
from neo4j import AsyncGraphDatabase

from core.config import get_settings
from graph.queries import get_subgraph, search_nodes
from rag.retrieval import (
    retrieve_analogs,
    retrieve_by_co_purchase,
    retrieve_by_related_graph,
)


@pytest.fixture
async def live_neo4j_session():
    """Fixture providing a real live Neo4j session or skipping if unreachable."""
    settings = get_settings()
    driver = AsyncGraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
    )
    try:
        await driver.verify_connectivity()
    except Exception:
        await driver.close()
        pytest.skip(f"Live Neo4j instance is not reachable at {settings.neo4j_uri}")

    async with driver.session(database=settings.neo4j_database) as session:
        yield session

    await driver.close()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_live_cypher_subgraph(live_neo4j_session) -> None:
    """Verify live Cypher subgraph query execution."""
    result = await get_subgraph(live_neo4j_session, center="cat-electronics", depth=2, limit=50)
    assert "nodes" in result
    assert "links" in result


@pytest.mark.integration
@pytest.mark.asyncio
async def test_live_cypher_search(live_neo4j_session) -> None:
    """Verify live fulltext search query."""
    result = await search_nodes(live_neo4j_session, query_text="Samsung", limit=10)
    assert isinstance(result, list)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_live_cypher_retrieval(live_neo4j_session) -> None:
    """Verify live related and analog retrieval."""
    related = await retrieve_by_related_graph(live_neo4j_session, ["SMART-00001"], limit=5)
    assert isinstance(related, list)

    copurchase = await retrieve_by_co_purchase(live_neo4j_session, ["SMART-00001"], limit=5)
    assert isinstance(copurchase, list)

    analogs = await retrieve_analogs(live_neo4j_session, sku="SMART-00001", price=30000.0, limit=5)
    assert isinstance(analogs, list)
