"""
Unit tests for ingestion base.
"""

from __future__ import annotations

import pytest

from backend.app.services.ingestion.base import (
    compute_content_hash,
    IngestionBatch,
    IngestionResult,
)


class TestComputeContentHash:
    def test_deterministic(self):
        content = "Test recall content"
        hash1 = compute_content_hash(content)
        hash2 = compute_content_hash(content)
        assert hash1 == hash2

    def test_different_content_different_hash(self):
        hash1 = compute_content_hash("Content A")
        hash2 = compute_content_hash("Content B")
        assert hash1 != hash2

    def test_sha256_length(self):
        result = compute_content_hash("test")
        assert len(result) == 64

    def test_empty_string(self):
        result = compute_content_hash("")
        assert len(result) == 64

    def test_unicode_content(self):
        result = compute_content_hash("日本語テスト")
        assert len(result) == 64


class TestIngestionResult:
    def test_success_result(self):
        result = IngestionResult(
            success=True,
            content_hash="abc123",
            processing_time_ms=150,
        )
        assert result.success is True
        assert result.error_message is None

    def test_failure_result(self):
        result = IngestionResult(
            success=False,
            content_hash="abc123",
            error_message="Connection timeout",
        )
        assert result.success is False
        assert result.error_message == "Connection timeout"


class TestIngestionBatch:
    def test_batch_defaults(self):
        batch = IngestionBatch(source_slug="test")
        assert batch.total_items == 0
        assert batch.processed_items == 0
        assert batch.failed_items == 0
        assert batch.source_slug == "test"
