"""
FastAPI application entry point.
"""

from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from backend.app.core.config import get_settings
from backend.app.core.database import db_manager
from backend.app.core.lifespan import lifespan
from backend.app.core.logging import setup_logging
from backend.app.core.redis import redis_manager
from backend.app.api.v1.router import api_router
from backend.app.api.v1.middleware import (
    RateLimitMiddleware,
    AuditLogMiddleware,
    ApiUsageMiddleware,
)
from backend.app.schemas.common import HealthResponse

logger = structlog.get_logger(__name__)
settings = get_settings()


def create_app() -> FastAPI:
    """Application factory."""
    app = FastAPI(
        title="HaltSKU API",
        description="Enterprise product recall detection platform for Shopify merchants",
        version=settings.APP_VERSION,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        openapi_url="/openapi.json" if not settings.is_production else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Rate-Limit-Remaining"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    app.add_middleware(ApiUsageMiddleware)
    app.add_middleware(AuditLogMiddleware)
    app.add_middleware(RateLimitMiddleware)

    @app.middleware("http")
    async def request_middleware(request: Request, call_next):
        request_id = str(uuid.uuid4())
        start_time = time.monotonic()

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
        )

        response = await call_next(request)

        duration_ms = int((time.monotonic() - start_time) * 1000)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{duration_ms}ms"

        logger.info(
            "request_completed",
            status_code=response.status_code,
            duration_ms=duration_ms,
        )
        return response

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.exception("unhandled_exception", error=str(exc))
        return Response(
            content='{"error": "Internal server error", "code": "INTERNAL_ERROR"}',
            status_code=500,
            media_type="application/json",
        )

    app.include_router(api_router, prefix="/api/v1")

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health_check():
        db_status = "healthy"
        redis_status = "healthy"

        try:
            from sqlalchemy import text
            async with db_manager.session() as session:
                await session.execute(text("SELECT 1"))
        except Exception:
            db_status = "unhealthy"

        try:
            if not await redis_manager.health_check():
                redis_status = "unhealthy"
        except Exception:
            redis_status = "unhealthy"

        status = "healthy" if db_status == "healthy" and redis_status == "healthy" else "degraded"

        return HealthResponse(
            status=status,
            version=settings.APP_VERSION,
            database=db_status,
            redis=redis_status,
            uptime_seconds=time.monotonic(),
        )

    return app


app = create_app()
