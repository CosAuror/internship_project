"""Mock LLM and Embedding providers for tests and offline mode.

Produces deterministic, reproducible outputs without calling
external APIs. Suitable for unit tests and CI environments.
"""
from __future__ import annotations

import hashlib
import json
import math

from rag.providers.base import EmbeddingProvider, LLMProvider


class MockEmbeddingProvider(EmbeddingProvider):
    """Deterministic mock embedding provider.

    Generates embeddings based on text hash — same text always
    produces the same vector, enabling reproducible vector search tests.
    """

    def __init__(self, dims: int = 1536) -> None:
        self._dims = dims

    @property
    def dimensions(self) -> int:
        """Return embedding dimensionality."""
        return self._dims

    async def embed(self, text: str) -> list[float]:
        """Generate a deterministic normalized embedding from text."""
        return self._text_to_vector(text)

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate deterministic embeddings for multiple texts."""
        return [self._text_to_vector(t) for t in texts]

    def _text_to_vector(self, text: str) -> list[float]:
        """Convert text to a normalized vector via hashing."""
        seed = int(hashlib.sha256(text.encode()).hexdigest(), 16)
        vector: list[float] = []
        rng_state = seed
        for _ in range(self._dims):
            # Simple LCG random number generator for determinism
            rng_state = (rng_state * 6364136223846793005 + 1442695040888963407) & 0xFFFFFFFFFFFFFFFF
            val = ((rng_state >> 33) / (2**31)) - 1.0  # Range [-1, 1]
            vector.append(val)
        # Normalize to unit length
        magnitude = math.sqrt(sum(v * v for v in vector))
        if magnitude > 0:
            vector = [v / magnitude for v in vector]
        return vector


class MockLLMProvider(LLMProvider):
    """Mock LLM provider returning structured template responses.

    Returns deterministic responses based on the input context.
    Used for tests and offline development without API keys.
    """

    async def generate(
        self,
        system_prompt: str,  # noqa: ARG002
        user_content: str,
        max_tokens: int | None = None,  # noqa: ARG002
        temperature: float | None = None,  # noqa: ARG002
    ) -> str:
        """Return a mock response based on input type detection."""
        if "analog" in user_content.lower() or "аналог" in user_content.lower():
            return self._analog_response(user_content)
        return self._recommendation_response(user_content)

    def _recommendation_response(self, context: str) -> str:
        """Generate a mock recommendation explanation."""
        try:
            data = json.loads(context)
            products = data.get("candidates", [])
            if products:
                first = products[0].get("name", "Данный товар")
                return (
                    f"Рекомендуем '{first}' на основе покупательской истории "
                    f"и совместимости с вашим выбором. "
                    f"Это популярный сопутствующий товар среди покупателей."
                )
        except (json.JSONDecodeError, KeyError, IndexError):
            pass
        return (
            "Данные товары рекомендованы на основе анализа покупательского поведения "
            "и технической совместимости с вашим выбором."
        )

    def _analog_response(self, context: str) -> str:
        """Generate a mock analog explanation."""
        try:
            data = json.loads(context)
            original = data.get("original", {}).get("name", "запрошенный товар")
            analogs = data.get("analogs", [])
            if analogs:
                analog_name = analogs[0].get("name", "аналогичный товар")
                return (
                    f"Товар '{analog_name}' является ближайшим аналогом для '{original}'. "
                    f"Он имеет схожие технические характеристики и находится в аналогичном ценовом диапазоне."
                )
        except (json.JSONDecodeError, KeyError, IndexError):
            pass
        return (
            "Предложенные аналоги имеют схожие технические характеристики "
            "и могут использоваться вместо недоступного товара."
        )
