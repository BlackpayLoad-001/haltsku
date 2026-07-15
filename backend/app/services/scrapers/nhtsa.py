"""
NHTSA (National Highway Traffic Safety Administration) recall scraper.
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

NHTSA_API = "https://api.nhtsa.gov/recalls/recallsByManufacturer"


class NHTSAScraper(BaseIngestionPipeline):
    """Scraper for NHTSA vehicle and equipment recall data."""

    def __init__(self) -> None:
        super().__init__(source_slug="nhtsa")

    async def fetch_items(self, last_fetched_at: datetime | None = None) -> list[dict[str, Any]]:
        all_items: list[dict[str, Any]] = []
        limit = 100
        offset = 0

        while True:
            try:
                params: dict[str, Any] = {"limit": limit, "offset": offset}
                response = await http_client.get_json(NHTSA_API, params=params)
                results = response.get("results", [])

                if not results:
                    break

                for item in results:
                    all_items.append(self._normalize_item(item))

                offset += limit
                if offset >= response.get("count", 0):
                    break
                if offset >= 2000:
                    break

            except Exception as e:
                self.logger.warning("nhtsa_fetch_page_failed", offset=offset, error=str(e))
                break

        return all_items

    def _normalize_item(self, item: dict[str, Any]) -> dict[str, Any]:
        campaign_number = item.get("NHTSACampaignNumber", "")
        summary = item.get("Summary", "")

        return {
            "external_id": f"nhtsa-{campaign_number}",
            "title": item.get("ModelYear", "") + " " + item.get("Make", "") + " " + item.get("Model", ""),
            "content": summary,
            "url": item.get("NHTSAActionNumber", ""),
            "published_at": item.get("ReportReceivedDate", ""),
            "content_type": "json_api",
            "metadata": {
                "campaign_number": campaign_number,
                "manufacturer": item.get("Manufacturer", ""),
                "make": item.get("Make", ""),
                "model": item.get("Model", ""),
                "model_year": item.get("ModelYear", ""),
                "component": item.get("Component", ""),
                "summary": summary,
                "consequence": item.get("Consequence", ""),
                "remedy": item.get("Remedy", ""),
                "hazard": item.get("Component", ""),
            },
        }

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
                content_type=item.get("content_type", "json_api"),
                content_hash=content_hash,
                fetched_at=datetime.now(timezone.utc),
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
            select(RecallSource).where(RecallSource.slug == "nhtsa")
        )
        source = result.scalar_one_or_none()
        if source is None:
            country_result = await session.execute(
                select(Country).where(Country.code == "US")
            )
            country = country_result.scalar_one_or_none()
            if country is None:
                country = Country(name="United States", code="US", region="North America")
                session.add(country)
                await session.flush()

            source = RecallSource(
                name="NHTSA Vehicle Safety",
                slug="nhtsa",
                source_url="https://www.nhtsa.gov/recalls",
                feed_url=NHTSA_API,
                data_type="json_api",
                country_id=country.id,
                is_active=True,
                polling_interval_minutes=360,
            )
            session.add(source)
            await session.flush()
        return source.id

    def _serialize_item(self, item: dict[str, Any]) -> str:
        import json
        return json.dumps(item, sort_keys=True, default=str)
