"""
Application lifespan and startup/shutdown events.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI

from backend.app.core.config import get_settings
from backend.app.core.database import db_manager
from backend.app.core.logging import setup_logging
from backend.app.core.redis import redis_manager


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage application startup and shutdown."""
    setup_logging()
    settings = get_settings()

    await db_manager.initialize()
    try:
        await redis_manager.initialize()
    except Exception:
        logger.warning("redis_unavailable", msg="Continuing without Redis")

    yield

    try:
        await redis_manager.close()
    except Exception:
        pass
    await db_manager.dispose()
