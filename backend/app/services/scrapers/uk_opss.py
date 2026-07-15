"""
UK OPSS (Office for Product Safety and Standards) scraper.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import structlog

from backend.app.services.ingestion.base import (
    BaseIngestionPipeline,
    IngestionResult,
    compute_content_hash,
)
from backend.app.services.ingestion.http_client import http_client

logger = structlog.get_logger(__name__)

UK_OPSS_RSS = "https://www.gov.uk/government/organisations/office-for-product-safety-and-standards.atom"


class UKOPSSScraper(BaseIngestionPipeline):
    """Scraper for UK OPSS product safety recalls."""

    def __init__(self) -> None:
        super().__init__(source_slug="uk_opss")

    async def fetch_items(self, last_fetched_at: datetime | None = None) -> list[dict[str, Any]]:
        try:
            return await self._fetch_atom_feed()
        except Exception as e:
            self.logger.warning("uk_opss_fetch_failed", error=str(e))
            return []

    async def _fetch_atom_feed(self) -> list[dict[str, Any]]:
        import feedparser

        content = await http_client.get_text(UK_OPSS_RSS)
        feed = feedparser.parse(content)

        items = []
        for entry in feed.entries:
            items.append({
                "external_id": entry.get("id", entry.get("link", "")),
                "title": entry.get("title", ""),
                "content": entry.get("summary", entry.get("description", "")),
                "url": entry.get("link", ""),
                "published_at": entry.get("published", entry.get("updated", "")),
                "content_type": "rss",
                "metadata": {},
            })
        return items

    async def process_item(self, item: dict[str, Any]) -> IngestionResult:
        start_time = datetime.now(timezone.utc)
        raw_content = self._serialize_item(item)
        content_hash = compute_content_hash(raw_content)

        try:
            document_id = await self.store_document(item, content_hash)
            processing_time = int(
                (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            )
            return IngestionResult(
                success=True,
                document_id=document_id,
                content_hash=content_hash,
                processing_time_ms=processing_time,
            )
        except Exception as e:
            return IngestionResult(
                success=False,
                content_hash=content_hash,
                error_message=str(e),
            )

    async def store_document(self, item: dict[str, Any], content_hash: str) -> uuid.UUID:
        from backend.app.core.database import db_manager
        from backend.app.models.recall import RawRecallDocument

        async with db_manager.session() as session:
            doc = RawRecallDocument(
                source_id=await self._get_source_id(session),
                external_id=item.get("external_id"),
                title=item.get("title"),
                raw_content=item.get("content", ""),
                content_type=item.get("content_type", "rss"),
                content_hash=content_hash,
                fetched_at=datetime.now(timezone.utc),
                published_at=self._parse_date(item.get("published_at")),
                url=item.get("url"),
                language="en",
                processing_status="pending",
                metadata_extra=item.get("metadata", {}),
            )
            session.add(doc)
            await session.flush()
            return doc.id

    async def mark_completed(self, document_id: uuid.UUID) -> None:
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
        from backend.app.core.database import db_manager
        from backend.app.models.recall import RawRecallDocument

        async with db_manager.session() as session:
            doc = await session.get(RawRecallDocument, document_id)
            if doc:
                doc.processing_status = "failed"
                doc.error_message = error
                doc.retry_count += 1

    async def _get_source_id(self, session) -> uuid.UUID:
        from backend.app.models.recall import RecallSource, Country
        from sqlalchemy import select

        result = await session.execute(
            select(RecallSource).where(RecallSource.slug == "uk_opss")
        )
        source = result.scalar_one_or_none()
        if source is None:
            country_result = await session.execute(
                select(Country).where(Country.code == "GB")
            )
            country = country_result.scalar_one_or_none()
            if country is None:
                country = Country(name="United Kingdom", code="GB", region="Europe")
                session.add(country)
                await session.flush()

            source = RecallSource(
                name="UK Office for Product Safety and Standards",
                slug="uk_opss",
                source_url="https://www.gov.uk/government/organisations/office-for-product-safety-and-standards",
                feed_url=UK_OPSS_RSS,
                data_type="rss",
                country_id=country.id,
                is_active=True,
                polling_interval_minutes=180,
            )
            session.add(source)
            await session.flush()
        return source.id

    def _serialize_item(self, item: dict[str, Any]) -> str:
        import json
        return json.dumps(item, sort_keys=True, default=str)

    def _parse_date(self, date_str: str | None) -> datetime | None:
        if not date_str:
            return None
        try:
            from dateutil.parser import parse
            return parse(date_str).replace(tzinfo=timezone.utc)
        except Exception:
            return None
