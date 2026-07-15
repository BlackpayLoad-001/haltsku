"""
Rate limiting middleware using Redis sliding window.
"""

from __future__ import annotations

import time
from typing import Any, Callable

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from backend.app.core.config import get_settings
from backend.app.core.redis import redis_manager

logger = structlog.get_logger(__name__)
settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Sliding window rate limiter using Redis.

    Tracks requests per IP address with two windows:
    - Per-minute limit
    - Per-hour limit

    Returns 429 with Retry-After header when exceeded.
    """

    SKIP_PATHS = {"/health", "/docs", "/redoc", "/openapi.json"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        api_key = request.headers.get("X-API-Key")
        identifier = f"apikey:{api_key}" if api_key else f"ip:{client_ip}"

        now = time.time()

        minute_key = f"ratelimit:{identifier}:minute:{int(now // 60)}"
        hour_key = f"ratelimit:{identifier}:hour:{int(now // 3600)}"

        try:
            minute_count = await redis_manager.incr(minute_key)
            if minute_count == 1:
                await redis_manager.expire(minute_key, 60)

            hour_count = await redis_manager.incr(hour_key)
            if hour_count == 1:
                await redis_manager.expire(hour_key, 3600)

            if minute_count > settings.RATE_LIMIT_PER_MINUTE:
                retry_after = 60 - (now % 60)
                return Response(
                    content='{"error": "Rate limit exceeded", "code": "RATE_LIMITED"}',
                    status_code=429,
                    media_type="application/json",
                    headers={
                        "Retry-After": str(int(retry_after)),
                        "X-Rate-Limit-Remaining": "0",
                    },
                )

            if hour_count > settings.RATE_LIMIT_PER_HOUR:
                retry_after = 3600 - (now % 3600)
                return Response(
                    content='{"error": "Rate limit exceeded", "code": "RATE_LIMITED"}',
                    status_code=429,
                    media_type="application/json",
                    headers={
                        "Retry-After": str(int(retry_after)),
                        "X-Rate-Limit-Remaining": "0",
                    },
                )

            response = await call_next(request)
            response.headers["X-Rate-Limit-Remaining"] = str(
                settings.RATE_LIMIT_PER_MINUTE - minute_count
            )
            return response

        except Exception:
            return await call_next(request)
