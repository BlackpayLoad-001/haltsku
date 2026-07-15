"""
Scrapers package.
"""

from backend.app.services.scrapers.registry import (
    get_all_active_slugs,
    get_all_scrapers,
    get_scraper,
)

__all__ = [
    "get_all_active_slugs",
    "get_all_scrapers",
    "get_scraper",
]
