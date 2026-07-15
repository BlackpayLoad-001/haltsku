"""
Unit tests for HTTP client and ingestion pipeline.
"""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.services.ingestion.http_client import HttpClient, RateLimiter
from backend.app.services.ingestion.base import BaseIngestionPipeline, IngestionBatch, IngestionResult


class TestRateLimiter:
    @pytest.mark.asyncio
    async def test_acquire_allows_requests(self):
        limiter = RateLimiter(requests_per_second=10, burst=10)
        await limiter.acquire("example.com")

    @pytest.mark.asyncio
    async def test_acquire_respects_rate(self):
        limiter = RateLimiter(requests_per_second=1, burst=2)
        await limiter.acquire("example.com")
        await limiter.acquire("example.com")


class TestHttpClient:
    def setup_method(self):
        self.client = HttpClient()

    def test_default_state(self):
        assert self.client._client is None

    @pytest.mark.asyncio
    async def test_initialize_creates_client(self):
        await self.client.initialize()
        assert self.client._client is not None
        await self.client.close()

    @pytest.mark.asyncio
    async def test_close_cleans_up(self):
        await self.client.initialize()
        await self.client.close()
        assert self.client._client is None


class TestIngestionResult:
    def test_success_result(self):
        result = IngestionResult(success=True, content_hash="abc123")
        assert result.success is True
        assert result.error_message is None

    def test_failure_result(self):
        result = IngestionResult(success=False, content_hash="abc123", error_message="Error")
        assert result.success is False
        assert result.error_message == "Error"

    def test_metadata(self):
        result = IngestionResult(success=True, metadata={"key": "value"})
        assert result.metadata["key"] == "value"


class TestIngestionBatch:
    def test_batch_defaults(self):
        batch = IngestionBatch(source_slug="test")
        assert batch.total_items == 0
        assert batch.processed_items == 0
        assert batch.failed_items == 0

    def test_batch_with_items(self):
        batch = IngestionBatch(
            source_slug="test",
            items=[{"content": "item1"}, {"content": "item2"}],
            total_items=2,
        )
        assert len(batch.items) == 2
        assert batch.total_items == 2
