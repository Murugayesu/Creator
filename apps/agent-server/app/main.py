"""
Creator Agent Server — FastAPI Application.

The core engine that powers the multi-agent SaaS factory.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.core.config import get_settings
from app.core.database import close_db, init_db
from app.core.logging import get_logger, setup_logging

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifecycle — setup and teardown."""
    # ─── Startup ──────────────────────────────────────────────────
    setup_logging(debug=settings.debug)
    logger = get_logger("creator")
    logger.info(
        "server.starting",
        app=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )

    # Initialize database
    await init_db()
    logger.info("database.initialized")

    # Log available LLM providers
    providers = settings.available_cloud_providers
    logger.info(
        "llm.configured",
        default_model=settings.default_model,
        cloud_providers=providers or ["none — using Ollama only"],
    )

    yield

    # ─── Shutdown ─────────────────────────────────────────────────
    await close_db()
    logger.info("server.stopped")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Creator — Personal AI SaaS Factory. "
            "A multi-agent system that validates, designs, builds, "
            "and deploys SaaS products from natural language descriptions."
        ),
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # ─── CORS ─────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ─── Routes ───────────────────────────────────────────────────
    app.include_router(api_router)

    # ─── Health Check ─────────────────────────────────────────────
    @app.get("/health", tags=["system"])
    async def health_check():
        """Deep health check — verifies database and LLM proxy connectivity."""
        from app.core.database import _get_engine
        from app.llm import get_llm_provider

        checks: dict = {"status": "healthy", "service": settings.app_name, "version": settings.app_version}
        overall_healthy = True

        # Check database
        try:
            engine = _get_engine()
            async with engine.connect() as conn:
                await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
            checks["database"] = "connected"
        except Exception as e:
            checks["database"] = f"error: {e}"
            overall_healthy = False

        # Check LLM proxy
        try:
            llm = get_llm_provider()
            llm_ok = await llm.health_check()
            checks["llm_proxy"] = "connected" if llm_ok else "unreachable"
            if not llm_ok:
                overall_healthy = False
        except Exception as e:
            checks["llm_proxy"] = f"error: {e}"
            overall_healthy = False

        if not overall_healthy:
            checks["status"] = "degraded"

        return checks

    return app


app = create_app()
