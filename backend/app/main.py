"""FastAPI application entry point."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown lifecycle."""
    # Startup
    logger.info("Starting up jobsearch backend")

    from app.config import get_profile
    from app.redis_client import get_redis
    from app.scheduler.setup import setup_scheduler

    # Verify Redis connectivity
    try:
        redis = get_redis()
        await redis.ping()
        logger.info("Redis connected")
    except Exception as exc:
        logger.error("Redis connection failed", error=str(exc))

    # Start scheduler
    profile = get_profile()
    scheduler = setup_scheduler(profile)
    scheduler.start()
    logger.info("Scheduler started")

    yield

    # Shutdown
    scheduler.shutdown(wait=False)
    from app.redis_client import close_redis
    await close_redis()
    logger.info("Shutdown complete")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Job Search Aggregator",
        description="Aggregate job listings across multiple sources",
        version="0.1.0",
        lifespan=lifespan,
    )

    import os
    allowed_origins = os.environ.get(
        "ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "Accept"],
    )

    from app.api.v1.router import router as api_router
    app.include_router(api_router)

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
