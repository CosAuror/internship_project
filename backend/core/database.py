"""Neo4j database connection management.

Provides an async-compatible Neo4j driver lifecycle integrated
with FastAPI's lifespan events.
"""
from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from neo4j import AsyncDriver, AsyncGraphDatabase, AsyncSession

from core.config import get_settings

log = logging.getLogger(__name__)

# Module-level driver instance
_driver: AsyncDriver | None = None


async def init_driver() -> None:
    """Initialize the global Neo4j async driver."""
    global _driver  # noqa: PLW0603
    settings = get_settings()
    _driver = AsyncGraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_user, settings.neo4j_password),
        max_connection_pool_size=settings.neo4j_max_connection_pool_size,
        connection_acquisition_timeout=settings.neo4j_connection_acquisition_timeout,
    )
    # Verify connectivity
    try:
        await _driver.verify_connectivity()
        log.info("Neo4j connected at %s", settings.neo4j_uri)
    except Exception as exc:
        log.error("Failed to connect to Neo4j: %s", exc)
        raise


async def close_driver() -> None:
    """Close the global Neo4j driver."""
    global _driver  # noqa: PLW0603
    if _driver is not None:
        await _driver.close()
        _driver = None
        log.info("Neo4j driver closed.")


def get_driver() -> AsyncDriver:
    """Return the active Neo4j driver. Raises if not initialized."""
    if _driver is None:
        raise RuntimeError("Neo4j driver is not initialized. Call init_driver() first.")
    return _driver


@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Async context manager returning a Neo4j session."""
    settings = get_settings()
    driver = get_driver()
    async with driver.session(database=settings.neo4j_database) as session:
        yield session


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """FastAPI lifespan context manager for driver init/teardown."""
    await init_driver()
    yield
    await close_driver()
