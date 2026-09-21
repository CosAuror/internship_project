"""Abstract base classes for LLM and Embedding providers.

All provider implementations must implement these interfaces.
Keys and model names come only from environment variables — never hardcoded.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """Abstract provider for generating text embeddings."""

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        """Generate an embedding vector for the given text.

        Args:
            text: Input text to embed.

        Returns:
            Embedding vector as a list of floats.
        """
        ...

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embedding vectors for multiple texts.

        Args:
            texts: List of input texts.

        Returns:
            List of embedding vectors.
        """
        ...

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Return the dimensionality of embeddings produced."""
        ...


class LLMProvider(ABC):
    """Abstract provider for LLM text generation."""

    @abstractmethod
    async def generate(
        self,
        system_prompt: str,
        user_content: str,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str:
        """Generate a text response from the LLM.

        Args:
            system_prompt: System-level instructions (not user-controlled).
            user_content: The structured data/context to reason about.
                         MUST NOT contain raw user instructions.
            max_tokens: Optional token limit override.
            temperature: Optional temperature override.

        Returns:
            Generated text response.
        """
        ...
