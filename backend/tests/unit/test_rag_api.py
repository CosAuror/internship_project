"""Unit tests for RAG API endpoints (/related and /analogs)."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from main import app
from rag.ranking import CustomerProfile
from rag.retrieval import RetrievalCandidate


@pytest.mark.asyncio
async def test_get_related_recommendations_endpoint() -> None:
    """Test POST /api/recommendations/related returns 200 with recommendations."""
    mock_session = AsyncMock()

    # Product query mock
    mock_prod_res = AsyncMock()
    mock_prod_res.single = AsyncMock(
        return_value={
            "name": "Смартфон Samsung Galaxy",
            "price": 40000.0,
            "desc": "Флагманский смартфон",
        }
    )
    mock_session.run = AsyncMock(return_value=mock_prod_res)

    mock_candidates = [
        RetrievalCandidate(
            sku="ACC-001",
            name="Чехол силиконовый",
            price=1500.0,
            stock_qty=20,
            category_id="cat-cases",
            brand_id="brand-samsung",
            confidence=0.9,
            lift=2.0,
            relation_type="accessory",
        )
    ]

    with patch("rag.api.get_session") as mock_ctx, \
         patch("rag.api.get_customer_profile", AsyncMock(return_value=CustomerProfile("cust-0001", "standard"))), \
         patch("rag.api.retrieve_by_related_graph", AsyncMock(return_value=mock_candidates)), \
         patch("rag.api.retrieve_by_co_purchase", AsyncMock(return_value=[])), \
         patch("rag.api.retrieve_by_vector", AsyncMock(return_value=[])):

        mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/recommendations/related",
                json={"customer_id": "cust-0001", "skus": ["PHONE-001"], "limit": 5},
            )

    assert response.status_code == 200
    data = response.json()
    assert data["customer_id"] == "cust-0001"
    assert len(data["recommendations"]) == 1
    assert data["recommendations"][0]["sku"] == "ACC-001"
    assert data["recommendations"][0]["in_stock"] is True


@pytest.mark.asyncio
async def test_get_analogs_endpoint_in_stock() -> None:
    """Test POST /api/recommendations/analogs for out of stock product returning in-stock analogs."""
    mock_session = AsyncMock()

    # Original product query
    mock_orig_res = AsyncMock()
    mock_orig_res.single = AsyncMock(
        return_value={
            "name": "Samsung Galaxy S22",
            "price": 50000.0,
            "stock_qty": 0,
            "attributes": "{}",
            "description": "Out of stock",
            "category_id": "cat-android",
            "brand_name": "Samsung",
        }
    )
    mock_session.run = AsyncMock(return_value=mock_orig_res)

    mock_analogs = [
        RetrievalCandidate(
            sku="S23-001",
            name="Samsung Galaxy S23",
            price=55000.0,
            stock_qty=10,
            category_id="cat-android",
            brand_id="brand-samsung",
            confidence=0.92,
            retrieval_source="analog_of",
        )
    ]

    with patch("rag.api.get_session") as mock_ctx, \
         patch("rag.api.retrieve_analogs", AsyncMock(return_value=mock_analogs)):

        mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/recommendations/analogs",
                json={"sku": "S22-001", "limit": 5, "include_order": True},
            )

    assert response.status_code == 200
    data = response.json()
    assert data["original_sku"] == "S22-001"
    assert data["has_in_stock"] is True
    assert len(data["analogs"]) == 1
    assert data["analogs"][0]["in_stock"] is True
    assert data["analogs"][0]["under_order"] is False


@pytest.mark.asyncio
async def test_get_analogs_endpoint_under_order() -> None:
    """Test POST /api/recommendations/analogs returning under_order alternatives with supplier lead time."""
    mock_session = AsyncMock()

    mock_orig_res = AsyncMock()
    mock_orig_res.single = AsyncMock(
        return_value={
            "name": "Rare Camera Lens",
            "price": 80000.0,
            "stock_qty": 0,
            "attributes": "{}",
            "description": "Camera lens",
            "category_id": "cat-photo",
            "brand_name": "Sony",
        }
    )

    mock_sup_res = AsyncMock()
    mock_sup_res.single = AsyncMock(
        return_value={"name": "GlobalTech Ltd", "lead_time": 14}
    )

    # Alternate return for session.run
    mock_session.run = AsyncMock(side_effect=[mock_orig_res, mock_sup_res])

    mock_analogs = [
        RetrievalCandidate(
            sku="LENS-ALT",
            name="Alternative Lens",
            price=82000.0,
            stock_qty=0,  # Also out of local stock, but available under order
            category_id="cat-photo",
            brand_id="brand-sony",
            confidence=0.85,
            retrieval_source="analog_of",
        )
    ]

    with patch("rag.api.get_session") as mock_ctx, \
         patch("rag.api.retrieve_analogs", AsyncMock(return_value=mock_analogs)):

        mock_ctx.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_ctx.return_value.__aexit__ = AsyncMock(return_value=False)

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/recommendations/analogs",
                json={"sku": "LENS-ORIG", "limit": 5, "include_order": True},
            )

    assert response.status_code == 200
    data = response.json()
    assert data["has_in_stock"] is False
    assert len(data["analogs"]) == 1
    assert data["analogs"][0]["under_order"] is True
    assert data["analogs"][0]["lead_time_days"] == 14
    assert data["analogs"][0]["supplier_name"] == "GlobalTech Ltd"
