"""
Audit logging middleware - records all mutating operations.
"""

from __future__ import annotations

import time
import uuid
from typing import Callable

import structlog
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = structlog.get_logger(__name__)

MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class AuditLogMiddleware(BaseHTTPMiddleware):
    """
    Automatically logs all mutating API operations to the audit_logs table.

    Captures:
    - Organization and user from JWT
    - Entity type and ID from URL path
    - Action from HTTP method
    - Request/response metadata
    """

    SKIP_PATHS = {"/health", "/docs", "/redoc", "/openapi.json"}

    ENTITY_MAP = {
        "stores": "store",
        "products": "product",
        "recalls": "recall_record",
        "matches": "matching_result",
        "users": "user",
        "api-keys": "api_key",
        "sources": "recall_source",
    }

    ACTION_MAP = {
        "POST": "create",
        "PUT": "update",
        "PATCH": "update",
        "DELETE": "delete",
    }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)

        if request.method not in MUTATING_METHODS:
            return await call_next(request)

        start_time = time.monotonic()
        response = await call_next(request)
        duration_ms = int((time.monotonic() - start_time) * 1000)

        try:
            path_parts = [p for p in request.url.path.split("/") if p]
            entity_type = None
            entity_id = None

            if len(path_parts) >= 3 and path_parts[0] == "api" and path_parts[1] == "v1":
                resource = path_parts[2]
                entity_type = self.ENTITY_MAP.get(resource, resource)
                if len(path_parts) >= 4:
                    try:
                        entity_id = uuid.UUID(path_parts[3])
                    except ValueError:
                        pass

            org_id = None
            user_id = None
            auth_header = request.headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                from backend.app.core.security import decode_token
                token = auth_header[7:]
                payload = decode_token(token)
                if payload:
                    org_id = payload.get("org")
                    user_id = payload.get("sub")

            action = self.ACTION_MAP.get(request.method, request.method.lower())

            from backend.app.core.database import db_manager
            from backend.app.models.matching import AuditLog

            async with db_manager.session() as session:
                log_entry = AuditLog(
                    organization_id=uuid.UUID(org_id) if org_id else None,
                    user_id=uuid.UUID(user_id) if user_id else None,
                    entity_type=entity_type or "unknown",
                    entity_id=entity_id,
                    action=action,
                    ip_address=request.client.host if request.client else None,
                    user_agent=request.headers.get("user-agent", ""),
                    request_id=request.state.request_id if hasattr(request.state, "request_id") else None,
                    metadata_extra={
                        "method": request.method,
                        "path": request.url.path,
                        "status_code": response.status_code,
                        "duration_ms": duration_ms,
                    },
                )
                session.add(log_entry)

        except Exception as e:
            logger.warning("audit_log_failed", error=str(e))

        return response
