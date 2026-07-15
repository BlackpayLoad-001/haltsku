"""
API usage logging middleware - tracks all API requests for billing and analytics.
"""

from __future__ import annotations

import time
import uuid
from typing import Callable

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = structlog.get_logger(__name__)


class ApiUsageMiddleware(BaseHTTPMiddleware):
    """
    Tracks API usage per organization for billing and analytics.

    Logs:
    - Endpoint and method
    - Status code and response time
    - Request/response sizes
    - User and API key identification
    """

    SKIP_PATHS = {"/health", "/docs", "/redoc", "/openapi.json"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)

        start_time = time.monotonic()
        request_size = 0
        try:
            body = await request.body()
            request_size = len(body)
        except Exception:
            pass

        response = await call_next(request)

        duration_ms = int((time.monotonic() - start_time) * 1000)

        try:
            org_id = None
            user_id = None
            api_key_id = None
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                from backend.app.core.security import decode_token
                token = auth_header[7:]
                payload = decode_token(token)
                if payload:
                    org_id = payload.get("org")
                    user_id = payload.get("sub")
                    if payload.get("type") == "api_key":
                        api_key_id = payload.get("sub")

            response_size = 0
            try:
                response_size = len(response.body) if hasattr(response, "body") else 0
            except Exception:
                pass

            from backend.app.core.database import db_manager
            from backend.app.models.system import ApiUsageLog

            async with db_manager.session() as session:
                log_entry = ApiUsageLog(
                    organization_id=uuid.UUID(org_id) if org_id else uuid.UUID("00000000-0000-0000-0000-000000000000"),
                    endpoint=request.url.path,
                    method=request.method,
                    status_code=response.status_code,
                    response_time_ms=duration_ms,
                    request_size_bytes=request_size,
                    response_size_bytes=response_size,
                    ip_address=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent", ""),
                    user_id=uuid.UUID(user_id) if user_id else None,
                    api_key_id=uuid.UUID(api_key_id) if api_key_id else None,
                )
                session.add(log_entry)

        except Exception as e:
            logger.warning("api_usage_log_failed", error=str(e))

        return response
