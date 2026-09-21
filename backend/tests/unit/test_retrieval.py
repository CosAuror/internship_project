"""Unit tests for retrieval functions with mocked Neo4j async sessions."""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from rag.retrieval import (
    retrieve_analogs,
    retrieve_by_co_purchase,
    retrieve_by_related_graph,
    retrieve_by_vector,
)


class AsyncIteratorMock:
    """Helper for mocking Neo4j async result iterators."""

    def __init__(self, items: list[dict]):
        self.items = items
        self.index = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.index >= len(self.items):
            raise StopAsyncIteration
        item = self.items[self.index]
        self.index += 1
        return item


@pytest.mark.asyncio
async def test_retrieve_by_related_graph() -> None:
    """Test graph traversal retrieval for related products."""
    mock_session = AsyncMock()
    mock_records = [
        {
            "sku": "ACC-001",
            "name": "Чехол для телефона",
            "price": 1200.0,
            "stock_qty": 45,
            "description": "Силиконовый чехол",
            "attributes": "{}",
            "category_id": "cat-cases",
            "brand_id": "brand-samsung",
            "confidence": 0.95,
            "lift": 3.2,
            "relation_type": "accessory",
        }
    ]
    mock_session.run = AsyncMock(return_value=AsyncIteratorMock(mock_records))

    candidates = await retrieve_by_related_graph(mock_session, ["PHONE-001"], limit=10)
    assert len(candidates) == 1
    assert candidates[0].sku == "ACC-001"
    assert candidates[0].confidence == 0.95
    assert candidates[0].in_stock is True
    assert candidates[0].retrieval_source == "related_graph"


@pytest.mark.asyncio
async def test_retrieve_by_co_purchase() -> None:
    """Test co-purchase pattern retrieval."""
    mock_session = AsyncMock()
    mock_records = [
        {
            "sku": "CABLE-001",
            "name": "Кабель Type-C",
            "price": 500.0,
            "stock_qty": 100,
            "description": "Быстрая зарядка",
            "attributes": "{}",
            "category_id": "cat-cables",
            "brand_id": "brand-anker",
            "confidence": 0.45,
            "co_buyers": 45,
        }
    ]
    mock_session.run = AsyncMock(return_value=AsyncIteratorMock(mock_records))

    candidates = await retrieve_by_co_purchase(mock_session, ["PHONE-001"], limit=10)
    assert len(candidates) == 1
    assert candidates[0].sku == "CABLE-001"
    assert candidates[0].retrieval_source == "co_purchase"


@pytest.mark.asyncio
async def test_retrieve_by_vector_success() -> None:
    """Test vector similarity retrieval."""
    mock_session = AsyncMock()
    mock_records = [
        {
            "sku": "HEADPHONES-001",
            "name": "Беспроводные наушники",
            "price": 7000.0,
            "stock_qty": 15,
            "description": "Bluetooth наушники",
            "attributes": "{}",
            "category_id": "cat-headphones",
            "brand_id": "brand-sony",
            "confidence": 0.88,
        }
    ]
    mock_session.run = AsyncMock(return_value=AsyncIteratorMock(mock_records))

    candidates = await retrieve_by_vector(
        mock_session, [0.1] * 64, exclude_skus=["PHONE-001"], limit=5
    )
    assert len(candidates) == 1
    assert candidates[0].sku == "HEADPHONES-001"
    assert candidates[0].retrieval_source == "vector"


@pytest.mark.asyncio
async def test_retrieve_by_vector_handles_exception() -> None:
    """Test vector similarity graceful fallback when index query fails."""
    mock_session = AsyncMock()
    mock_session.run = AsyncMock(side_effect=Exception("Index not found"))

    candidates = await retrieve_by_vector(
        mock_session, [0.1] * 64, exclude_skus=["PHONE-001"], limit=5
    )
    assert candidates == []


@pytest.mark.asyncio
async def test_retrieve_analogs() -> None:
    """Test retrieval of analog products with price tolerance."""
    mock_session = AsyncMock()
    mock_records = [
        {
            "sku": "ALT-001",
            "name": "Альтернативный смартфон",
            "price": 32000.0,
            "stock_qty": 10,
            "description": "Отличная замена",
            "attributes": "{}",
            "category_id": "cat-android",
            "brand_id": "brand-xiaomi",
            "similarity": 0.85,
            "retrieval_source": "analog_of",
        }
    ]
    mock_session.run = AsyncMock(return_value=AsyncIteratorMock(mock_records))

    candidates = await retrieve_analogs(
        mock_session, sku="OUT-OF-STOCK-001", price=30000.0, price_tolerance=0.2, limit=5
    )
    assert len(candidates) == 1
    assert candidates[0].sku == "ALT-001"
    assert candidates[0].in_stock is True
