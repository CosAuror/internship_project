"""Shared pytest fixtures."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from core.config import Settings, get_settings
from rag.providers.mock_provider import MockEmbeddingProvider, MockLLMProvider
from rag.retrieval import RetrievalCandidate


@pytest.fixture
def settings() -> Settings:
    """Return test settings."""
    return get_settings()


@pytest.fixture
def mock_embedding_provider() -> MockEmbeddingProvider:
    """Return a mock embedding provider."""
    return MockEmbeddingProvider(dims=64)


@pytest.fixture
def mock_llm_provider() -> MockLLMProvider:
    """Return a mock LLM provider."""
    return MockLLMProvider()


@pytest.fixture
def sample_candidates() -> list[RetrievalCandidate]:
    """Return sample retrieval candidates for ranking tests."""
    return [
        RetrievalCandidate(
            sku="PROD-001",
            name="Смартфон Samsung Galaxy A54",
            price=35000.0,
            stock_qty=50,
            category_id="cat-android",
            brand_id="brand-samsung",
            confidence=0.85,
            lift=2.3,
            score=0.015,
            retrieval_source="related_graph",
            relation_type="accessory",
        ),
        RetrievalCandidate(
            sku="PROD-002",
            name="Чехол для Samsung",
            price=1500.0,
            stock_qty=0,
            category_id="cat-cases",
            brand_id="brand-samsung",
            confidence=0.70,
            lift=1.8,
            score=0.012,
            retrieval_source="co_purchase",
            relation_type="accessory",
        ),
        RetrievalCandidate(
            sku="PROD-003",
            name="Кабель USB-C Anker",
            price=800.0,
            stock_qty=200,
            category_id="cat-cables",
            brand_id="brand-anker",
            confidence=0.60,
            lift=1.5,
            score=0.010,
            retrieval_source="vector",
            relation_type="consumable",
        ),
    ]


@pytest.fixture
async def async_app_client():
    """Return an async test client for the FastAPI app."""
    from main import app

    mock_session = AsyncMock()
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    with patch("core.database.get_session") as mock_get_session:
        mock_get_session.return_value = mock_session
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            yield client
