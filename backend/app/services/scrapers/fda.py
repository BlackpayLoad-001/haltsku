"""
FDA recall scraper for food, drug, and medical device recalls.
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

FDA_RECALL_API = "https://api.fda.gov/food/enforcement.json"
FDA_DRUG_API = "https://api.fda.gov/drug/enforcement.json"
FDA_DEVICE_API = "https://api.fda.gov/device/enforcement.json"


class FDAScraper(BaseIngestionPipeline):
    """
    Scraper for FDA recall data (food, drugs, medical devices).

    Uses the openFDA API which provides structured JSON data.
    Supports limit/skip pagination for large datasets.
    """

    def __init__(self, category: str = "food") -> None:
        self._category = category
        slug = f"fda_{category}"
        super().__init__(source_slug=slug)

    async def fetch_items(self, last_fetched_at: datetime | None = None) -> list[dict[str, Any]]:
        """Fetch recent FDA enforcement reports."""
        api_url = {
            "food": FDA_RECALL_API,
            "drug": FDA_DRUG_API,
            "device": FDA_DEVICE_API,
        }.get(self._category, FDA_RECALL_API)

        all_items: list[dict[str, Any]] = []
        limit = 100
        skip = 0

        while True:
            try:
                params: dict[str, Any] = {"limit": limit, "skip": skip}
                if last_fetched_at:
                    date_str = last_fetched_at.strftime("%Y%m%d")
                    params["search"] = f"report_date:[{date_str}+TO+*]"

                response = await http_client.get_json(api_url, params=params)
                results = response.get("results", [])

                if not results:
                    break

                for item in results:
                    all_items.append(self._normalize_item(item))

                skip += limit
                if skip >= response.get("meta", {}).get("results", {}).get("total", 0):
                    break

                if skip >= 1000:
                    break

            except Exception as e:
                self.logger.warning("fda_fetch_page_failed", skip=skip, error=str(e))
                break

        return all_items

    def _normalize_item(self, item: dict[str, Any]) -> dict[str, Any]:
        recall_number = item.get("recall_number", "")
        product_description = item.get("product_description", "")
        reason = item.get("reason_for_recall", "")

        return {
            "external_id": f"fda_{self._category}-{recall_number}",
            "title": product_description[:500],
            "content": f"{product_description}\n\nReason: {reason}\n\nClass: {item.get('classification', '')}",
            "url": item.get("report_date", ""),
            "published_at": item.get("report_date", ""),
            "content_type": "json_api",
            "metadata": {
                "recall_number": recall_number,
                "classification": item.get("classification", ""),
                "product_type": self._category,
                "brand": item.get("brand_name", ""),
                "manufacturer": item.get("recalling_firm", ""),
                "product_description": product_description,
                "hazard": reason,
                "status": item.get("status", ""),
                "distribution_pattern": item.get("distribution_pattern", ""),
                "code_info": item.get("code_info", ""),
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

    async def _get_source_id(self, session) -> uuid.UUID:
        from backend.app.models.recall import RecallSource, Country
        from sqlalchemy import select

        result = await session.execute(
            select(RecallSource).where(RecallSource.slug == f"fda_{self._category}")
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
                name=f"FDA {self._category.title()} Enforcement",
                slug=f"fda_{self._category}",
                source_url="https://open.fda.gov",
                feed_url={"food": FDA_RECALL_API, "drug": FDA_DRUG_API, "device": FDA_DEVICE_API}.get(
                    self._category, FDA_RECALL_API
                ),
                data_type="json_api",
                country_id=country.id,
                is_active=True,
                polling_interval_minutes=120,
            )
            session.add(source)
            await session.flush()
        return source.id
