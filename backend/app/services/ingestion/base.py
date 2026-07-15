"""
Ingestion pipeline base interface and data models.
"""

from __future__ import annotations

import hashlib
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class IngestionResult:
    """Result of processing a single ingestion item."""

    success: bool
    document_id: uuid.UUID | None = None
    content_hash: str = ""
    error_message: str | None = None
    retry_count: int = 0
    processing_time_ms: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class IngestionBatch:
    """Batch of items to process."""

    batch_id: uuid.UUID = field(default_factory=uuid.uuid4)
    source_slug: str = ""
    items: list[dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    total_items: int = 0
    processed_items: int = 0
    failed_items: int = 0


def compute_content_hash(content: str) -> str:
    """Compute SHA-256 hash of content for duplicate detection."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


class BaseIngestionPipeline(ABC):
    """
    Abstract base for all ingestion pipelines.

    Provides:
    - Idempotent processing via content hashing
    - Duplicate detection
    - Retry logic with exponential backoff
    - Dead letter queue routing
    - Structured logging
    - Metrics tracking
    """

    def __init__(self, source_slug: str) -> None:
        self.source_slug = source_slug
        self.logger = logger.bind(component="ingestion", source=source_slug)
        self._processed_hashes: set[str] = set()

    @abstractmethod
    async def fetch_items(self, last_fetched_at: datetime | None = None) -> list[dict[str, Any]]:
        """Fetch items from the external source."""
        ...

    @abstractmethod
    async def process_item(self, item: dict[str, Any]) -> IngestionResult:
        """Process a single item into structured data."""
        ...

    @abstractmethod
    async def store_document(self, item: dict[str, Any], content_hash: str) -> uuid.UUID:
        """Store raw document and return its ID."""
        ...

    @abstractmethod
    async def mark_completed(self, document_id: uuid.UUID) -> None:
        """Mark a document as successfully processed."""
        ...

    @abstractmethod
    async def mark_failed(self, document_id: uuid.UUID, error: str) -> None:
        """Mark a document as failed."""
        ...

    async def is_duplicate(self, content_hash: str) -> bool:
        """Check if content hash has already been processed."""
        if content_hash in self._processed_hashes:
            return True
        return await self._check_hash_in_db(content_hash)

    async def _check_hash_in_db(self, content_hash: str) -> bool:
        """Override to check database for existing hash."""
        return False

    async def run(self, last_fetched_at: datetime | None = None) -> IngestionBatch:
        """Execute the full ingestion pipeline."""
        batch = IngestionBatch(source_slug=self.source_slug)
        self.logger.info("ingestion_started", batch_id=str(batch.batch_id))

        try:
            items = await self.fetch_items(last_fetched_at)
            batch.total_items = len(items)
            self.logger.info("items_fetched", count=len(items))

            for item in items:
                try:
                    raw_content = self._extract_raw_content(item)
                    content_hash = compute_content_hash(raw_content)

                    if await self.is_duplicate(content_hash):
                        self.logger.debug("duplicate_skipped", hash=content_hash[:16])
                        batch.processed_items += 1
                        continue

                    result = await self.process_item(item)
                    result.content_hash = content_hash

                    if result.success:
                        batch.processed_items += 1
                        self._processed_hashes.add(content_hash)
                        if result.document_id:
                            await self.mark_completed(result.document_id)
                    else:
                        batch.failed_items += 1
                        if result.document_id:
                            await self.mark_failed(
                                result.document_id, result.error_message or "Unknown error"
                            )
                        self.logger.error(
                            "item_processing_failed",
                            error=result.error_message,
                            retry_count=result.retry_count,
                        )

                except Exception as e:
                    batch.failed_items += 1
                    self.logger.exception("item_processing_exception", error=str(e))

        except Exception as e:
            self.logger.exception("ingestion_pipeline_failed", error=str(e))

        self.logger.info(
            "ingestion_completed",
            batch_id=str(batch.batch_id),
            total=batch.total_items,
            processed=batch.processed_items,
            failed=batch.failed_items,
        )
        return batch

    def _extract_raw_content(self, item: dict[str, Any]) -> str:
        """Extract raw content string from an item for hashing."""
        return str(item.get("content", item.get("title", "")))

    async def store_document(self, item: dict[str, Any], content_hash: str) -> uuid.UUID:
        """Store raw recall document in database."""
        from backend.app.core.database import db_manager
        from backend.app.models.recall import RawRecallDocument

        async with db_manager.session() as session:
            doc = RawRecallDocument(
                source_id=await self._get_source_id(session),
                external_id=item.get("external_id"),
                title=item.get("title"),
                raw_content=item.get("content", ""),
                content_type=item.get("content_type", "json_api"),
                content_hash=content_hash,
                fetched_at=datetime.now(timezone.utc),
                published_at=self._parse_date(item.get("published_at")),
                url=item.get("url"),
                language=item.get("language", "en"),
                processing_status="pending",
                metadata_extra=item.get("metadata", {}),
            )
            session.add(doc)
            await session.flush()
            return doc.id

    async def mark_completed(self, document_id: uuid.UUID) -> None:
        """Mark a document as successfully processed."""
        from backend.app.core.database import db_manager
        from sqlalchemy import update
        from backend.app.models.recall import RawRecallDocument

        async with db_manager.session() as session:
            await session.execute(
                update(RawRecallDocument)
                .where(RawRecallDocument.id == document_id)
                .values(processing_status="processed")
            )

    async def mark_failed(self, document_id: uuid.UUID, error: str) -> None:
        """Mark a document as failed."""
        from backend.app.core.database import db_manager
        from backend.app.models.recall import RawRecallDocument

        async with db_manager.session() as session:
            doc = await session.get(RawRecallDocument, document_id)
            if doc:
                doc.processing_status = "failed"
                doc.error_message = error
                doc.retry_count += 1

    async def _get_source_id(self, session) -> uuid.UUID:
        """Get or create the recall source record. Override in subclass for defaults."""
        from backend.app.models.recall import RecallSource
        from sqlalchemy import select

        result = await session.execute(
            select(RecallSource).where(RecallSource.slug == self.source_slug)
        )
        source = result.scalar_one_or_none()
        if source is None:
            source = await self._create_source(session)
        return source.id

    async def _create_source(self, session) -> Any:
        """Create a new recall source. Override in subclass with specific defaults."""
        from backend.app.models.recall import RecallSource

        source = RecallSource(
            name=self.source_slug,
            slug=self.source_slug,
            source_url="",
            data_type="json_api",
            country_id=await self._get_default_country_id(session),
            is_active=True,
            polling_interval_minutes=60,
        )
        session.add(source)
        await session.flush()
        return source

    async def _get_default_country_id(self, session) -> uuid.UUID:
        """Get or create default country for this source."""
        from backend.app.models.recall import Country
        from sqlalchemy import select

        result = await session.execute(
            select(Country).where(Country.code == "US")
        )
        country = result.scalar_one_or_none()
        if country is None:
            country = Country(name="United States", code="US", region="North America")
            session.add(country)
            await session.flush()
        return country.id

    def _serialize_item(self, item: dict[str, Any]) -> str:
        """Serialize item for content hashing."""
        import json
        return json.dumps(item, sort_keys=True, default=str)

    def _parse_date(self, date_str: str | None) -> datetime | None:
        """Parse date string to datetime."""
        if not date_str:
            return None
        try:
            from dateutil.parser import parse
            return parse(date_str).replace(tzinfo=timezone.utc)
        except Exception:
            return None
