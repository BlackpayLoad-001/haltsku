"""
CPSC (Consumer Product Safety Commission) scraper.
Fetches recall data from CPSCE.gov API and RSS feeds.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import structlog

from backend.app.core.config import get_settings
from backend.app.services.ingestion.base import (
    BaseIngestionPipeline,
    IngestionResult,
    compute_content_hash,
)
from backend.app.services.ingestion.http_client import http_client

logger = structlog.get_logger(__name__)
settings = get_settings()

CPSC_API_BASE = "https://www.cpsc.gov/cgibin/CPSCUpcWS/CPSCUpcSvc.asmx"
CPSC_RECALL_API = "https://www.cpsc.gov/api/recalls"
CPSC_RSS_URL = "https://www.cpsc.gov/Feeds/Recalls"
CPSC_RECALL_JSON = "https://www.cpsc.gov/cgibin/CPSCUpcWS/CPSCUpcSvc.asmx/GetRecallsByDate"


class CPSCScraper(BaseIngestionPipeline):
    """
    Scraper for US Consumer Product Safety Commission recall data.

    Sources:
    - REST API: https://www.cpsc.gov/api/recalls
    - RSS Feed: https://www.cpsc.gov/Feeds/Recalls
    - UPC API: https://www.cpsc.gov/cgibin/CPSCUpcWS/CPSCUpcSvc.asmx

    Strategy:
    1. Fetch latest recalls from JSON API
    2. Fall back to RSS if API unavailable
    3. Content-hash each recall to prevent duplicates
    4. Store raw document for LLM normalization
    """

    def __init__(self) -> None:
        super().__init__(source_slug="cpsc")

    async def initialize(self) -> None:
        await http_client.initialize()

    async def fetch_items(self, last_fetched_at: datetime | None = None) -> list[dict[str, Any]]:
        """Fetch recent recalls from CPSC API."""
        try:
            items = await self._fetch_json_api(last_fetched_at)
            if items:
                return items
        except Exception as e:
            self.logger.warning("json_api_failed", error=str(e))

        return await self._fetch_rss_fallback()

    async def _fetch_json_api(self, last_fetched_at: datetime | None) -> list[dict[str, Any]]:
        """Fetch from CPSC JSON API."""
        params: dict[str, Any] = {}
        if last_fetched_at:
            params["dateRange"] = "30"

        response = await http_client.get_json(
            CPSC_RECALL_JSON,
            params=params,
        )

        items = response.get("results", response.get("recalls", []))
        if isinstance(response, list):
            items = response

        return [self._normalize_api_item(item) for item in items]

    async def _fetch_rss_fallback(self) -> list[dict[str, Any]]:
        """Fallback: parse RSS feed."""
        import feedparser

        content = await http_client.get_text(CPSC_RSS_URL)
        feed = feedparser.parse(content)

        items = []
        for entry in feed.entries:
            items.append({
                "external_id": entry.get("id", entry.get("link", "")),
                "title": entry.get("title", ""),
                "content": entry.get("summary", entry.get("description", "")),
                "url": entry.get("link", ""),
                "published_at": entry.get("published", ""),
                "content_type": "rss",
                "metadata": {
                    "tags": [t.get("term", "") for t in entry.get("tags", [])],
                },
            })
        return items

    def _normalize_api_item(self, item: dict[str, Any]) -> dict[str, Any]:
        """Normalize API response to standard format."""
        recall_number = item.get("recallNumber", item.get("recall_number", ""))
        title = item.get("title", item.get("productDescription", ""))
        description = item.get("description", item.get("recallDescription", ""))

        return {
            "external_id": f"cpsc-{recall_number}",
            "title": title,
            "content": f"{title}\n\n{description}",
            "url": item.get("url", item.get("recallUrl", "")),
            "published_at": item.get("recallDate", item.get("date", "")),
            "content_type": "json_api",
            "metadata": {
                "recall_number": recall_number,
                "manufacturer": item.get("manufacturer", ""),
                "brand": item.get("brand", ""),
                "product_name": item.get("productName", item.get("product", "")),
                "hazard": item.get("hazard", item.get("hazardType", "")),
                "upc": item.get("upc", ""),
                "model_numbers": item.get("modelNumbers", []),
                "images": item.get("images", []),
            },
        }

    async def process_item(self, item: dict[str, Any]) -> IngestionResult:
        """Process a CPSC recall item."""
        start_time = datetime.now(timezone.utc)
        content_hash = compute_content_hash(item.get("content", item["title"]))

        try:
            raw_content = self._serialize_item(item)
            content_hash = compute_content_hash(raw_content)

            document_id = await self.store_document(item, content_hash)

            processing_time = int(
                (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            )

            return IngestionResult(
                success=True,
                document_id=document_id,
                content_hash=content_hash,
                processing_time_ms=processing_time,
                metadata=item.get("metadata", {}),
            )
        except Exception as e:
            return IngestionResult(
                success=False,
                content_hash=content_hash,
                error_message=str(e),
                retry_count=0,
            )

    async def _get_source_id(self, session) -> uuid.UUID:
        """Get or create the CPSC source record."""
        from backend.app.models.recall import RecallSource, Country
        from sqlalchemy import select

        result = await session.execute(
            select(RecallSource).where(RecallSource.slug == "cpsc")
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
                name="US Consumer Product Safety Commission",
                slug="cpsc",
                source_url="https://www.cpsc.gov",
                feed_url=CPSC_RECALL_JSON,
                data_type="json_api",
                country_id=country.id,
                is_active=True,
                polling_interval_minutes=60,
            )
            session.add(source)
            await session.flush()
        return source.id
