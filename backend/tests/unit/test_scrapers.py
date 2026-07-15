"""
Unit tests for recall scrapers.
"""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.services.scrapers.cpsc import CPSCScraper
from backend.app.services.scrapers.registry import get_scraper, get_all_active_slugs


class TestCPSCScraper:
    def setup_method(self):
        self.scraper = CPSCScraper()

    def test_source_slug(self):
        assert self.scraper.source_slug == "cpsc"

    def test_normalize_api_item(self):
        item = {
            "recallNumber": "24-001",
            "title": "Test Recall",
            "description": "Test description",
            "manufacturer": "Test Mfr",
            "brand": "Test Brand",
            "productName": "Test Product",
            "hazard": "Fire",
            "upc": "012345678901",
            "modelNumbers": ["M1"],
            "images": [],
            "url": "https://example.com",
            "recallDate": "2024-01-15",
        }
        result = self.scraper._normalize_api_item(item)
        assert result["external_id"] == "cpsc-24-001"
        assert result["title"] == "Test Recall"
        assert result["metadata"]["recall_number"] == "24-001"
        assert result["metadata"]["upc"] == "012345678901"

    def test_serialize_item(self):
        item = {"title": "Test", "content": "Content"}
        result = self.scraper._serialize_item(item)
        assert isinstance(result, str)
        assert "Test" in result

    def test_parse_date_valid(self):
        result = self.scraper._parse_date("2024-01-15")
        assert result is not None

    def test_parse_date_none(self):
        assert self.scraper._parse_date(None) is None

    def test_parse_date_invalid(self):
        assert self.scraper._parse_date("not-a-date") is None


class TestScraperRegistry:
    def test_get_all_active_slugs(self):
        slugs = get_all_active_slugs()
        assert isinstance(slugs, list)
        assert len(slugs) > 0
        assert "cpsc" in slugs

    def test_get_scraper_cpsc(self):
        scraper = get_scraper("cpsc")
        assert scraper is not None
        assert isinstance(scraper, CPSCScraper)

    def test_get_scraper_unknown(self):
        scraper = get_scraper("unknown_source")
        assert scraper is None

    def test_all_slugs_have_scrapers(self):
        slugs = get_all_active_slugs()
        for slug in slugs:
            scraper = get_scraper(slug)
            assert scraper is not None, f"No scraper for {slug}"


class TestFDAscraper:
    def test_get_scraper_fda_food(self):
        scraper = get_scraper("fda_food")
        assert scraper is not None

    def test_get_scraper_fda_drug(self):
        scraper = get_scraper("fda_drug")
        assert scraper is not None

    def test_get_scraper_fda_device(self):
        scraper = get_scraper("fda_device")
        assert scraper is not None


class TestOtherScrapers:
    def test_eu_safety_gate(self):
        scraper = get_scraper("eu_safety_gate")
        assert scraper is not None

    def test_health_canada(self):
        scraper = get_scraper("health_canada")
        assert scraper is not None

    def test_accc(self):
        scraper = get_scraper("accc")
        assert scraper is not None

    def test_nhtsa(self):
        scraper = get_scraper("nhtsa")
        assert scraper is not None

    def test_uk_opss(self):
        scraper = get_scraper("uk_opss")
        assert scraper is not None
