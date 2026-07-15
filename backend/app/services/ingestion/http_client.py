"""
HTTP client with retry, rate limiting, and connection pooling.
"""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict
from typing import Any

import httpx
import structlog
from tenacity import (
    RetryError,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from backend.app.core.config import get_settings

logger = structlog.get_logger(__name__)


class RateLimiter:
    """Token bucket rate limiter per host."""

    def __init__(self, requests_per_second: float = 5.0, burst: int = 10) -> None:
        self._rate = requests_per_second
        self._burst = burst
        self._tokens: dict[str, float] = defaultdict(lambda: float(burst))
        self._last_refill: dict[str, float] = defaultdict(time.monotonic)
        self._lock = asyncio.Lock()

    async def acquire(self, host: str) -> None:
        """Wait until a token is available for the given host."""
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_refill[host]
            self._tokens[host] = min(
                self._burst, self._tokens[host] + elapsed * self._rate
            )
            self._last_refill[host] = now

            if self._tokens[host] < 1:
                wait_time = (1 - self._tokens[host]) / self._rate
                await asyncio.sleep(wait_time)
                self._tokens[host] = 1
                self._last_refill[host] = time.monotonic()

            self._tokens[host] -= 1


class HttpClient:
    """Production HTTP client with retry, rate limiting, and connection pooling."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client: httpx.AsyncClient | None = None
        self._rate_limiter = RateLimiter(
            requests_per_second=min(settings.SCRAPER_CONCURRENT_REQUESTS / 2, 10),
            burst=settings.SCRAPER_CONCURRENT_REQUESTS,
        )
        self._timeout = settings.SCRAPER_TIMEOUT
        self._max_retries = settings.SCRAPER_MAX_RETRIES
        self._user_agent = settings.SCRAPER_USER_AGENT
        self._proxy_url = settings.SCRAPER_PROXY_URL

    async def initialize(self) -> None:
        """Create the HTTP client."""
        transport_kwargs: dict[str, Any] = {}
        if self._proxy_url:
            transport_kwargs["proxy"] = self._proxy_url

        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout),
            limits=httpx.Limits(
                max_connections=50,
                max_keepalive_connections=20,
                keepalive_expiry=30,
            ),
            headers={"User-Agent": self._user_agent},
            follow_redirects=True,
            **transport_kwargs,
        )

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    @retry(
        retry=retry_if_exception_type((httpx.HTTPStatusError, httpx.TransportError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=30),
        reraise=True,
    )
    async def get(
        self,
        url: str,
        headers: dict[str, str] | None = None,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Make a GET request with rate limiting and retries."""
        if self._client is None:
            await self.initialize()

        from urllib.parse import urlparse
        host = urlparse(url).hostname or "unknown"
        await self._rate_limiter.acquire(host)

        assert self._client is not None
        response = await self._client.get(url, headers=headers, params=params)
        response.raise_for_status()
        return response

    async def get_json(self, url: str, **kwargs: Any) -> Any:
        """Make a GET request and return parsed JSON."""
        response = await self.get(url, **kwargs)
        return response.json()

    async def get_text(self, url: str, **kwargs: Any) -> str:
        """Make a GET request and return text content."""
        response = await self.get(url, **kwargs)
        return response.text

    async def get_bytes(self, url: str, **kwargs: Any) -> bytes:
        """Make a GET request and return bytes."""
        response = await self.get(url, **kwargs)
        return response.content


http_client = HttpClient()
