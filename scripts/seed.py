"""
Seed script for initial data setup.
Run: python -m scripts.seed
"""

from __future__ import annotations

import asyncio
import uuid


async def seed_countries():
    """Seed reference country data."""
    from backend.app.core.database import db_manager
    from backend.app.models.recall import Country
    from sqlalchemy import select

    await db_manager.initialize()

    countries = [
        ("United States", "US", "North America"),
        ("Canada", "CA", "North America"),
        ("United Kingdom", "GB", "Europe"),
        ("European Union", "EU", "Europe"),
        ("Germany", "DE", "Europe"),
        ("France", "FR", "Europe"),
        ("Australia", "AU", "Oceania"),
        ("Japan", "JP", "Asia"),
        ("China", "CN", "Asia"),
        ("South Korea", "KR", "Asia"),
    ]

    async with db_manager.session() as session:
        for name, code, region in countries:
            existing = await session.execute(
                select(Country).where(Country.code == code)
            )
            if existing.scalar_one_or_none() is None:
                country = Country(name=name, code=code, region=region)
                session.add(country)
                print(f"  Created country: {name} ({code})")

        await session.commit()
    print("Countries seeded.")


async def seed_recall_sources():
    """Seed government recall source configurations."""
    from backend.app.core.database import db_manager
    from backend.app.models.recall import RecallSource, Country
    from sqlalchemy import select

    sources = [
        {
            "name": "US Consumer Product Safety Commission",
            "slug": "cpsc",
            "source_url": "https://www.cpsc.gov",
            "feed_url": "https://www.cpsc.gov/api/recalls",
            "data_type": "json_api",
            "country_code": "US",
            "polling_interval_minutes": 60,
        },
        {
            "name": "FDA Food Enforcement",
            "slug": "fda_food",
            "source_url": "https://open.fda.gov",
            "feed_url": "https://api.fda.gov/food/enforcement.json",
            "data_type": "json_api",
            "country_code": "US",
            "polling_interval_minutes": 120,
        },
        {
            "name": "FDA Drug Enforcement",
            "slug": "fda_drug",
            "source_url": "https://open.fda.gov",
            "feed_url": "https://api.fda.gov/drug/enforcement.json",
            "data_type": "json_api",
            "country_code": "US",
            "polling_interval_minutes": 120,
        },
        {
            "name": "FDA Device Enforcement",
            "slug": "fda_device",
            "source_url": "https://open.fda.gov",
            "feed_url": "https://api.fda.gov/device/enforcement.json",
            "data_type": "json_api",
            "country_code": "US",
            "polling_interval_minutes": 120,
        },
        {
            "name": "National Highway Traffic Safety Administration",
            "slug": "nhtsa",
            "source_url": "https://www.nhtsa.gov",
            "feed_url": "https://api.nhtsa.gov/recalls/recallsByManufacturer",
            "data_type": "json_api",
            "country_code": "US",
            "polling_interval_minutes": 60,
        },
        {
            "name": "EU Safety Gate (RAPEX)",
            "slug": "eu_safety_gate",
            "source_url": "https://ec.europa.eu/safety-gate-alerts/screen/webReport",
            "feed_url": "https://ec.europa.eu/safety-gate-alerts/screen/webReport/rss",
            "data_type": "rss",
            "country_code": "EU",
            "polling_interval_minutes": 60,
        },
        {
            "name": "Health Canada Recalls",
            "slug": "health_canada",
            "source_url": "https://recalls-rappels.canada.ca",
            "feed_url": "https://recalls-rappels.canada.ca/api/en/rss",
            "data_type": "rss",
            "country_code": "CA",
            "polling_interval_minutes": 60,
        },
        {
            "name": "Australian Competition and Consumer Commission",
            "slug": "accc",
            "source_url": "https://www.productrecalls.gov.au",
            "feed_url": "https://www.productrecalls.gov.au/rss",
            "data_type": "rss",
            "country_code": "AU",
            "polling_interval_minutes": 60,
        },
        {
            "name": "UK Office for Product Safety and Standards",
            "slug": "uk_opss",
            "source_url": "https://www.gov.uk/product-safety",
            "feed_url": "https://www.gov.uk/product-safety/atom",
            "data_type": "rss",
            "country_code": "GB",
            "polling_interval_minutes": 60,
        },
    ]

    async with db_manager.session() as session:
        for source_data in sources:
            existing = await session.execute(
                select(RecallSource).where(RecallSource.slug == source_data["slug"])
            )
            if existing.scalar_one_or_none() is not None:
                continue

            country_result = await session.execute(
                select(Country).where(Country.code == source_data["country_code"])
            )
            country = country_result.scalar_one_or_none()
            if country is None:
                print(f"  Warning: Country {source_data['country_code']} not found, skipping {source_data['name']}")
                continue

            source = RecallSource(
                name=source_data["name"],
                slug=source_data["slug"],
                source_url=source_data["source_url"],
                feed_url=source_data["feed_url"],
                data_type=source_data["data_type"],
                country_id=country.id,
                is_active=True,
                polling_interval_minutes=source_data["polling_interval_minutes"],
            )
            session.add(source)
            print(f"  Created source: {source_data['name']}")

        await session.commit()
    print("Recall sources seeded.")


async def seed_feature_flags():
    """Seed default feature flags."""
    from backend.app.core.database import db_manager
    from backend.app.models.system import FeatureFlag
    from sqlalchemy import select

    flags = [
        ("enable_product_sync", "Enable automatic product sync from Shopify", True, 100),
        ("enable_matching", "Enable recall matching engine", True, 100),
        ("enable_email_notifications", "Enable email notifications", True, 100),
        ("enable_embedding_search", "Enable pgvector embedding search", True, 50),
        ("enable_bulk_operations", "Enable bulk product operations", False, 0),
    ]

    async with db_manager.session() as session:
        for key, desc, enabled, rollout in flags:
            existing = await session.execute(
                select(FeatureFlag).where(FeatureFlag.key == key)
            )
            if existing.scalar_one_or_none() is not None:
                continue

            flag = FeatureFlag(
                key=key,
                description=desc,
                is_enabled=enabled,
                rollout_percentage=rollout,
            )
            session.add(flag)
            print(f"  Created feature flag: {key}")

        await session.commit()
    print("Feature flags seeded.")


async def main():
    print("Seeding HaltSKU database...")
    await seed_countries()
    await seed_recall_sources()
    await seed_feature_flags()
    print("Seeding complete!")


if __name__ == "__main__":
    asyncio.run(main())
