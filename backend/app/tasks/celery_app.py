"""
Celery task definitions for background ingestion jobs.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone

import structlog
from celery import Celery

from backend.app.core.config import get_settings

logger = structlog.get_logger(__name__)

settings = get_settings()

celery_app = Celery(
    "haltsku",
    broker=str(settings.CELERY_BROKER_URL),
    backend=str(settings.CELERY_RESULT_BACKEND),
)

celery_app.conf.update(
    task_serializer=settings.CELERY_TASK_SERIALIZER,
    result_serializer=settings.CELERY_RESULT_SERIALIZER,
    accept_content=settings.CELERY_ACCEPT_CONTENT,
    timezone=settings.CELERY_TIMEZONE,
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=300,
    task_time_limit=600,
    task_default_retry_delay=60,
    task_max_retries=3,
    worker_max_tasks_per_child=1000,
    worker_max_memory_per_child=512000,
)


def run_async(coro):
    """Run async function in sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, name="ingestion.fetch_source")
def fetch_source_task(self, source_slug: str) -> dict:
    """Fetch recall data from a specific government source."""
    logger.info("fetch_source_started", source_slug=source_slug, task_id=self.request.id)

    async def _fetch():
        from backend.app.services.scrapers.registry import get_scraper
        scraper = get_scraper(source_slug)
        if scraper is None:
            return {"error": f"Unknown source: {source_slug}"}
        batch = await scraper.run()
        return {
            "source": source_slug,
            "batch_id": str(batch.batch_id),
            "total": batch.total_items,
            "processed": batch.processed_items,
            "failed": batch.failed_items,
        }

    try:
        return run_async(_fetch())
    except Exception as exc:
        logger.exception("fetch_source_failed", source_slug=source_slug, error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(bind=True, name="ingestion.fetch_all_sources")
def fetch_all_sources_task(self) -> dict:
    """Fetch from all active sources."""
    logger.info("fetch_all_started", task_id=self.request.id)

    async def _fetch_all():
        from backend.app.services.scrapers.registry import get_all_active_slugs
        slugs = get_all_active_slugs()
        results = []
        for slug in slugs:
            try:
                result = await fetch_source_task.delay(slug).get(timeout=300)
                results.append(result)
            except Exception as e:
                results.append({"source": slug, "error": str(e)})
        return {"results": results, "total_sources": len(slugs)}

    try:
        return run_async(_fetch_all())
    except Exception as exc:
        logger.exception("fetch_all_failed", error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(bind=True, name="ingestion.process_document")
def process_document_task(self, document_id: str, source_slug: str) -> dict:
    """Process a single raw document through LLM normalization."""
    logger.info("process_document_started", document_id=document_id, source_slug=source_slug)

    async def _process():
        from backend.app.services.normalization.llm_pipeline import NormalizationPipeline
        pipeline = NormalizationPipeline()
        result = await pipeline.process_document(document_id)
        return {"document_id": document_id, "success": result is not None}

    try:
        return run_async(_process())
    except Exception as exc:
        logger.exception("process_document_failed", document_id=document_id, error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(bind=True, name="ingestion.run_matching")
def run_matching_task(self, store_id: str) -> dict:
    """Run matching for all products in a store."""
    logger.info("run_matching_started", store_id=store_id)

    async def _match():
        from backend.app.services.matching.engine import MatchingEngine
        engine = MatchingEngine()
        result = await engine.match_store_products(store_id)
        return {"store_id": store_id, "matches_found": result}

    try:
        return run_async(_match())
    except Exception as exc:
        logger.exception("run_matching_failed", store_id=store_id, error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(bind=True, name="ingestion.run_matching_all_stores")
def run_matching_all_stores_task(self) -> dict:
    """Run matching for all active stores."""
    logger.info("run_matching_all_started", task_id=self.request.id)

    async def _match_all():
        from backend.app.core.database import db_manager
        from backend.app.models.store import Store
        from sqlalchemy import select

        async with db_manager.session() as session:
            result = await session.execute(
                select(Store).where(Store.is_active == True, Store.status == "active")
            )
            stores = result.scalars().all()

        total_matches = 0
        results = []
        for store in stores:
            try:
                store_result = run_matching_task.delay(str(store.id)).get(timeout=300)
                total_matches += store_result.get("matches_found", 0)
                results.append({"store_id": str(store.id), "status": "completed"})
            except Exception as e:
                results.append({"store_id": str(store.id), "error": str(e)})

        return {"results": results, "total_stores": len(stores), "total_matches": total_matches}

    try:
        return run_async(_match_all())
    except Exception as exc:
        logger.exception("run_matching_all_failed", error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(bind=True, name="ingestion.sync_store_products")
def sync_store_products_task(self, store_id: str) -> dict:
    """Sync all products from a Shopify store."""
    logger.info("sync_store_products_started", store_id=store_id)

    async def _sync():
        from backend.app.core.database import db_manager
        from backend.app.models.store import Store, OAuthToken
        from backend.app.services.shopify import shopify_service
        from backend.app.services.matching.engine import normalize_identifier
        from sqlalchemy import select
        import json

        async with db_manager.session() as session:
            store = await session.get(Store, uuid.UUID(store_id))
            if store is None:
                return {"error": f"Store {store_id} not found"}

            token_result = await session.execute(
                select(OAuthToken).where(
                    OAuthToken.store_id == store.id,
                    OAuthToken.is_active == True,
                )
            )
            oauth_token = token_result.scalar_one_or_none()
            if oauth_token is None:
                return {"error": "No active OAuth token found"}

            access_token = oauth_token.access_token

        products_synced = 0
        products_created = 0
        products_updated = 0
        cursor = None

        while True:
            try:
                data = await shopify_service.get_products(
                    access_token, store.shopify_domain, first=50, after=cursor
                )
            except Exception as e:
                logger.error("shopify_product_fetch_failed", store_id=store_id, error=str(e))
                break

            products_data = data.get("data", {}).get("products", {})
            edges = products_data.get("edges", [])
            page_info = products_data.get("pageInfo", {})

            if not edges:
                break

            async with db_manager.session() as session:
                from backend.app.models.product import Product, ProductVariant

                for edge in edges:
                    node = edge["node"]
                    shopify_product_id = node["id"].split("/")[-1]

                    existing_result = await session.execute(
                        select(Product).where(Product.shopify_product_id == shopify_product_id)
                    )
                    product = existing_result.scalar_one_or_none()

                    images = [
                        img_edge["node"]
                        for img_edge in node.get("images", {}).get("edges", [])
                    ]

                    variant_data = []
                    for var_edge in node.get("variants", {}).get("edges", []):
                        var_node = var_edge["node"]
                        variant_data.append({
                            "shopify_variant_id": var_node["id"].split("/")[-1],
                            "title": var_node["title"],
                            "sku": var_node.get("sku"),
                            "barcode": var_node.get("barcode"),
                            "price": var_node.get("price"),
                            "compare_at_price": var_node.get("compareAtPrice"),
                            "weight": var_node.get("weight"),
                            "weight_unit": var_node.get("weightUnit"),
                            "inventory_quantity": var_node.get("inventoryQuantity"),
                        })

                    barcode = None
                    for var in variant_data:
                        if var.get("barcode"):
                            barcode = var["barcode"]
                            break

                    upc = None
                    gtin = None
                    ean = None
                    if barcode:
                        normalized = normalize_identifier(barcode)
                        if len(normalized) == 12:
                            upc = barcode
                        elif len(normalized) == 13:
                            ean = barcode
                        elif len(normalized) == 14:
                            gtin = barcode

                    product_data = {
                        "shopify_product_id": shopify_product_id,
                        "title": node["title"],
                        "body_html": node.get("descriptionHtml"),
                        "vendor": node.get("vendor"),
                        "product_type": node.get("productType"),
                        "handle": node.get("handle"),
                        "status": node.get("status", "active").lower(),
                        "tags": node.get("tags", []),
                        "images": [img.get("url", "") for img in images],
                        "upc": upc,
                        "gtin": gtin,
                        "ean": ean,
                        "sku": variant_data[0].get("sku") if variant_data else None,
                        "model_number": None,
                        "store_id": store.id,
                    }

                    if product:
                        for field, value in product_data.items():
                            if field != "store_id":
                                setattr(product, field, value)
                        products_updated += 1
                    else:
                        product = Product(**product_data)
                        session.add(product)
                        products_created += 1

                    products_synced += 1

                await session.flush()

            if not page_info.get("hasNextPage"):
                break
            cursor = page_info.get("endCursor")

        async with db_manager.session() as session:
            store_result = await session.execute(
                select(Store).where(Store.id == uuid.UUID(store_id))
            )
            store = store_result.scalar_one_or_none()
            if store:
                store.product_count = products_synced
                store.last_sync_at = datetime.now(timezone.utc)
                store.sync_status = "completed"

        return {
            "store_id": store_id,
            "products_synced": products_synced,
            "products_created": products_created,
            "products_updated": products_updated,
        }

    try:
        return run_async(_sync())
    except Exception as exc:
        logger.exception("sync_store_products_failed", store_id=store_id, error=str(exc))
        raise self.retry(exc=exc)


@celery_app.task(bind=True, name="ingestion.generate_product_embeddings")
def generate_product_embeddings_task(self, store_id: str) -> dict:
    """Generate embedding vectors for products in a store."""
    logger.info("generate_embeddings_started", store_id=store_id)

    async def _generate():
        from backend.app.core.database import db_manager
        from backend.app.models.product import Product
        from sqlalchemy import select
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

        async with db_manager.session() as session:
            result = await session.execute(
                select(Product).where(
                    Product.store_id == uuid.UUID(store_id),
                    Product.is_deleted == False,
                    Product.status == "active",
                )
            )
            products = result.scalars().all()

            updated = 0
            for product in products:
                if product.embedding:
                    continue

                text = f"Brand: {product.brand or 'unknown'}\n"
                text += f"Vendor: {product.vendor or 'unknown'}\n"
                text += f"Product: {product.title}\n"
                text += f"Type: {product.product_type or 'unknown'}\n"
                if product.sku:
                    text += f"SKU: {product.sku}\n"
                if product.upc:
                    text += f"UPC: {product.upc}\n"
                if product.gtin:
                    text += f"GTIN: {product.gtin}\n"

                try:
                    response = await client.embeddings.create(
                        model=settings.OPENAI_EMBEDDING_MODEL,
                        input=text[:8000],
                    )
                    product.embedding = response.data[0].embedding
                    product.embedding_text = text
                    updated += 1
                except Exception as e:
                    logger.warning("embedding_failed", product_id=str(product.id), error=str(e))

            await session.flush()

        return {"store_id": store_id, "embeddings_generated": updated}

    try:
        return run_async(_generate())
    except Exception as exc:
        logger.exception("generate_embeddings_failed", store_id=store_id, error=str(exc))
        raise self.retry(exc=exc)


# Beat schedule for periodic ingestion
celery_app.conf.beat_schedule = {
    "fetch-all-sources-every-hour": {
        "task": "ingestion.fetch_all_sources",
        "schedule": 3600.0,
    },
    "run-matching-daily": {
        "task": "ingestion.run_matching_all_stores",
        "schedule": 86400.0,
    },
}
