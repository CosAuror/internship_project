"""Unit tests for LLM generation functions."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock

import pytest

from rag.generation import generate_analog_reason, generate_recommendation_reason
from rag.providers.mock_provider import MockEmbeddingProvider, MockLLMProvider
from rag.retrieval import RetrievalCandidate


class TestRecommendationGeneration:
    """Tests for recommendation reason generation."""

    @pytest.mark.asyncio
    async def test_returns_string(
        self,
        mock_llm_provider: MockLLMProvider,
        sample_candidates: list[RetrievalCandidate],
    ) -> None:
        original = {"name": "Test Product", "price": 1000.0, "category_id": "cat-test"}
        result = await generate_recommendation_reason(
            mock_llm_provider, original, sample_candidates[:2]
        )
        assert isinstance(result, str)
        assert len(result) > 0

    @pytest.mark.asyncio
    async def test_handles_empty_candidates(self, mock_llm_provider: MockLLMProvider) -> None:
        original = {"name": "Test Product", "price": 1000.0, "category_id": "cat-test"}
        result = await generate_recommendation_reason(mock_llm_provider, original, [])
        assert isinstance(result, str)

    @pytest.mark.asyncio
    async def test_no_user_data_in_prompt(
        self,
        mock_llm_provider: MockLLMProvider,
        sample_candidates: list[RetrievalCandidate],
    ) -> None:
        captured_content: list[str] = []
        original_generate = mock_llm_provider.generate

        async def capturing_generate(
            system_prompt: str,
            user_content: str,
            **kwargs: Any,
        ) -> str:
            captured_content.append(user_content)
            return await original_generate(system_prompt, user_content, **kwargs)

        mock_llm_provider.generate = capturing_generate  # type: ignore[method-assign]

        original = {"name": "Safe Product", "price": 500.0, "category_id": "cat-test"}
        await generate_recommendation_reason(mock_llm_provider, original, sample_candidates[:1])

        assert len(captured_content) == 1
        parsed = json.loads(captured_content[0])
        assert "Safe Product" in parsed["original"]["name"]

    @pytest.mark.asyncio
    async def test_recommendation_generation_exception_fallback(self) -> None:
        """Test fallback string when LLM provider raises exception."""
        failing_llm = MockLLMProvider()
        failing_llm.generate = AsyncMock(side_effect=Exception("API Timeout"))  # type: ignore[method-assign]
        res = await generate_recommendation_reason(failing_llm, {"name": "Prod"}, [])
        assert "Товары рекомендованы" in res

    @pytest.mark.asyncio
    async def test_analog_generation_exception_fallback(self) -> None:
        """Test fallback string when LLM provider raises exception during analog generation."""
        failing_llm = MockLLMProvider()
        failing_llm.generate = AsyncMock(side_effect=Exception("API Timeout"))  # type: ignore[method-assign]
        analog = RetrievalCandidate(sku="A", name="A", price=100, stock_qty=5)
        res = await generate_analog_reason(failing_llm, {"name": "Orig"}, analog)
        assert "Предложенный аналог" in res


class TestAnalogGeneration:
    """Tests for analog reason generation."""

    @pytest.mark.asyncio
    async def test_returns_string(self, mock_llm_provider: MockLLMProvider) -> None:
        original = {"name": "Out of Stock Product", "price": 5000.0, "category_id": "cat-test"}
        analog = RetrievalCandidate(
            sku="ANA-001",
            name="Similar Product",
            price=4800.0,
            stock_qty=20,
            confidence=0.87,
            retrieval_source="analog_of",
        )
        result = await generate_analog_reason(mock_llm_provider, original, analog)
        assert isinstance(result, str)
        assert len(result) > 0

    @pytest.mark.asyncio
    async def test_handles_retrieval_candidate_as_original(self, mock_llm_provider: MockLLMProvider) -> None:
        original = RetrievalCandidate(
            sku="ORIG-001",
            name="Original Product",
            price=10000.0,
            stock_qty=0,
        )
        analog = RetrievalCandidate(
            sku="ANA-001",
            name="Analog Product",
            price=9500.0,
            stock_qty=15,
            confidence=0.75,
        )
        result = await generate_analog_reason(mock_llm_provider, original, analog)
        assert isinstance(result, str)


class TestMockProviders:
    """Tests for mock provider behavior."""

    @pytest.mark.asyncio
    async def test_mock_embedding_deterministic(self, mock_embedding_provider: MockEmbeddingProvider) -> None:
        vec1 = await mock_embedding_provider.embed("test text")
        vec2 = await mock_embedding_provider.embed("test text")
        assert vec1 == vec2

    @pytest.mark.asyncio
    async def test_mock_embedding_different_texts(self, mock_embedding_provider: MockEmbeddingProvider) -> None:
        vec1 = await mock_embedding_provider.embed("hello world")
        vec2 = await mock_embedding_provider.embed("goodbye world")
        assert vec1 != vec2

    @pytest.mark.asyncio
    async def test_mock_embedding_normalized(self, mock_embedding_provider: MockEmbeddingProvider) -> None:
        import math
        vec = await mock_embedding_provider.embed("normalization test")
        magnitude = math.sqrt(sum(v * v for v in vec))
        assert abs(magnitude - 1.0) < 1e-6

    @pytest.mark.asyncio
    async def test_mock_embedding_batch(self, mock_embedding_provider: MockEmbeddingProvider) -> None:
        texts = ["text one", "text two", "text three"]
        vecs = await mock_embedding_provider.embed_batch(texts)
        assert len(vecs) == 3
        single = await mock_embedding_provider.embed(texts[0])
        assert vecs[0] == single
