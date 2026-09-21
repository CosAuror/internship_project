"""Integration tests for FastAPI endpoints with mocked Neo4j.

These tests use mocked Neo4j sessions — no live database required.
Tests decorated with @pytest.mark.integration require a live Neo4j instance.
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint() -> None:
    """Health check should return 200 OK."""
    from main import app

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        with patch("core.database._driver", MagicMock()):
            response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_graph_search_endpoint() -> None:
    """Graph search endpoint should return structured response."""
    from main import app

    mock_nodes = [
        {
            "id": "ANDR-00001",
            "type": "Product",
            "label": "Смартфон Samsung",
            "group": "Product",
            "val": 2,
            "in_stock": True,
            "properties": {"name": "Смартфон Samsung", "sku": "ANDR-00001"},
        }
    ]

    with patch("graph.api.get_session") as mock_ctx, \
         patch("graph.api.search_nodes", AsyncMock(return_value=mock_nodes)):
        mock_session = AsyncMock()
        mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/api/graph/search?q=Samsung")

    assert response.status_code == 200
    data = response.json()
    assert "nodes" in data
    assert "query" in data
    assert data["query"] == "Samsung"


@pytest.mark.asyncio
async def test_subgraph_not_found() -> None:
    """Subgraph endpoint should return 404 for unknown center node."""
    from main import app

    with patch("graph.api.get_session") as mock_ctx, \
         patch("graph.api.get_subgraph", AsyncMock(return_value={"nodes": [], "links": []})):
        mock_session = AsyncMock()
        mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/api/graph/subgraph?center=NONEXISTENT")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_recommendations_related_validation() -> None:
    """Related recommendations endpoint should validate input."""
    from main import app

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post("/api/recommendations/related", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_analog_not_found_returns_404() -> None:
    """Analog endpoint should return 404 for unknown SKU."""
    from main import app

    mock_session = AsyncMock()
    mock_result = AsyncMock()
    mock_result.single = AsyncMock(return_value=None)
    mock_session.run = AsyncMock(return_value=mock_result)

    with patch("rag.api.get_session") as mock_ctx:
        mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/recommendations/analogs",
                json={"sku": "NONEXISTENT-SKU"},
            )

    assert response.status_code == 404
