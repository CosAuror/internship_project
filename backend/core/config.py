"""Application configuration via pydantic-settings.

All settings are loaded from environment variables or .env file.
No secrets are hardcoded.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Neo4j ---
    neo4j_uri: str = Field(default="bolt://localhost:7687", description="Neo4j Bolt URI")
    neo4j_user: str = Field(default="neo4j", description="Neo4j username")
    neo4j_password: str = Field(default="changeme123", description="Neo4j password")
    neo4j_database: str = Field(default="neo4j", description="Neo4j database name")
    neo4j_max_connection_pool_size: int = Field(default=50)
    neo4j_connection_acquisition_timeout: int = Field(default=60)

    # --- LLM ---
    llm_provider: Literal["openai", "mock"] = Field(default="mock")
    llm_model: str = Field(default="gpt-4o-mini")
    llm_max_tokens: int = Field(default=512)
    llm_temperature: float = Field(default=0.3)

    # --- Embeddings ---
    embedding_provider: Literal["openai", "mock"] = Field(default="mock")
    embedding_model: str = Field(default="text-embedding-3-small")
    embedding_dimensions: int = Field(default=1536)

    # --- OpenAI ---
    openai_api_key: str = Field(default="", description="OpenAI API key")
    openai_base_url: str = Field(default="https://api.openai.com/v1")

    # --- Backend ---
    backend_host: str = Field(default="0.0.0.0")
    backend_port: int = Field(default=8000)
    log_level: str = Field(default="INFO")
    cors_origins: list[str] = Field(default=["http://localhost:3000", "http://127.0.0.1:3000"])

    # --- RAG Ranking Weights ---
    rank_weight_related: float = Field(default=0.40, ge=0.0, le=1.0)
    rank_weight_co_purchase: float = Field(default=0.25, ge=0.0, le=1.0)
    rank_weight_vector: float = Field(default=0.20, ge=0.0, le=1.0)
    rank_weight_stock: float = Field(default=0.10, ge=0.0, le=1.0)
    rank_weight_price: float = Field(default=0.05, ge=0.0, le=1.0)

    # --- RAG Limits ---
    rag_max_candidates: int = Field(default=50)
    rag_default_limit: int = Field(default=10)
    rag_analog_price_tolerance: float = Field(default=0.30)

    # --- Graph API Limits ---
    graph_max_depth: int = Field(default=3)
    graph_max_nodes: int = Field(default=1000)
    graph_default_depth: int = Field(default=2)
    graph_default_limit: int = Field(default=100)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        """Parse CORS origins from comma-separated string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings (singleton)."""
    return Settings()
