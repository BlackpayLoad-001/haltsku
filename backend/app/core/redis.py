"""
Redis client management for caching and message brokering.
"""

from __future__ import annotations

from typing import Any

import redis.asyncio as redis

from backend.app.core.config import get_settings


class RedisManager:
    """Manages Redis connections for caching and queue operations."""

    def __init__(self) -> None:
        self._client: redis.Redis | None = None
        self._pubsub_client: redis.Redis | None = None

    async def initialize(self) -> None:
        """Create Redis connection pool."""
        settings = get_settings()
        self._client = redis.from_url(
            str(settings.REDIS_URL),
            max_connections=settings.REDIS_MAX_CONNECTIONS,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
            retry_on_timeout=True,
        )
        self._pubsub_client = redis.from_url(
            str(settings.REDIS_URL),
            max_connections=10,
            decode_responses=True,
        )

    @property
    def client(self) -> redis.Redis:
        if self._client is None:
            raise RuntimeError("RedisManager not initialized. Call initialize() first.")
        return self._client

    async def get(self, key: str) -> str | None:
        return await self.client.get(key)

    async def set(
        self, key: str, value: str, expire: int | None = None
    ) -> None:
        await self.client.set(key, value, ex=expire)

    async def delete(self, key: str) -> None:
        await self.client.delete(key)

    async def exists(self, key: str) -> bool:
        return bool(await self.client.exists(key))

    async def incr(self, key: str, amount: int = 1) -> int:
        return await self.client.incr(key, amount=amount)

    async def expire(self, key: str, seconds: int) -> None:
        await self.client.expire(key, seconds)

    async def health_check(self) -> bool:
        try:
            return await self.client.ping()
        except redis.ConnectionError:
            return False

    async def close(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None
        if self._pubsub_client:
            await self._pubsub_client.close()
            self._pubsub_client = None


redis_manager = RedisManager()
