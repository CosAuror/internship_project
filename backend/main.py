"""FastAPI application entry point.

Mounts:
    /api/graph           - Graph visualization endpoints
    /api/recommendations - RAG recommendation endpoints
    /docs                - Auto-generated OpenAPI docs
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import get_settings
from core.database import lifespan
from core.logging import setup_logging
from graph.api import router as graph_router
from rag.api import router as rag_router

setup_logging()
log = logging.getLogger(__name__)

settings = get_settings()

app = FastAPI(
    title="Product Graph & RAG Search API",
    description=(
        "E-commerce product catalog graph with Neo4j + RAG-powered recommendations. "
        "Provides hybrid retrieval (graph + co-purchase + vector) and LLM explanations."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(graph_router)
app.include_router(rag_router)


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "version": "1.0.0"}
