"""
Scraper registry - central registration of all recall source scrapers.
"""

from __future__ import annotations

from typing import Any

import structlog

from backend.app.services.ingestion.base import BaseIngestionPipeline

logger = structlog.get_logger(__name__)

_SCRAPER_REGISTRY: dict[str, type[BaseIngestionPipeline]] = {}


def register_scraper(slug: str):
    """Decorator to register a scraper class."""
    def decorator(cls: type[BaseIngestionPipeline]):
        _SCRAPER_REGISTRY[slug] = cls
        return cls
    return decorator


def get_scraper(slug: str) -> BaseIngestionPipeline | None:
    """Get a scraper instance by source slug."""
    cls = _SCRAPER_REGISTRY.get(slug)
    if cls is None:
        return None
    return cls()


def get_all_active_slugs() -> list[str]:
    """Get all registered scraper slugs."""
    return list(_SCRAPER_REGISTRY.keys())


def get_all_scrapers() -> dict[str, BaseIngestionPipeline]:
    """Instantiate all registered scrapers."""
    return {slug: cls() for slug, cls in _SCRAPER_REGISTRY.items()}


def _register_all_scrapers() -> None:
    """Import and register all built-in scrapers."""
    from backend.app.services.scrapers.cpsc import CPSCScraper
    from backend.app.services.scrapers.eu_safety_gate import EUSafetyGateScraper
    from backend.app.services.scrapers.fda import FDAScraper
    from backend.app.services.scrapers.health_canada import HealthCanadaScraper
    from backend.app.services.scrapers.accc import ACCCScraper
    from backend.app.services.scrapers.nhtsa import NHTSAScraper
    from backend.app.services.scrapers.uk_opss import UKOPSSScraper

    _SCRAPER_REGISTRY["cpsc"] = CPSCScraper
    _SCRAPER_REGISTRY["eu_safety_gate"] = EUSafetyGateScraper
    _SCRAPER_REGISTRY["fda_food"] = lambda: FDAScraper(category="food")
    _SCRAPER_REGISTRY["fda_drug"] = lambda: FDAScraper(category="drug")
    _SCRAPER_REGISTRY["fda_device"] = lambda: FDAScraper(category="device")
    _SCRAPER_REGISTRY["health_canada"] = HealthCanadaScraper
    _SCRAPER_REGISTRY["accc"] = ACCCScraper
    _SCRAPER_REGISTRY["nhtsa"] = NHTSAScraper
    _SCRAPER_REGISTRY["uk_opss"] = UKOPSSScraper

    logger.info("scrapers_registered", count=len(_SCRAPER_REGISTRY), slugs=list(_SCRAPER_REGISTRY.keys()))


_register_all_scrapers()
