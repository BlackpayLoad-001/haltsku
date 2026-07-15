"""
Shopify webhook handler endpoints.
"""

from __future__ import annotations

import hashlib
import hmac

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status

from backend.app.core.config import get_settings
from backend.app.core.database import db_manager
from backend.app.api.v1.dependencies import get_current_active_user

logger = structlog.get_logger(__name__)
settings = get_settings()
router = APIRouter()


@router.post("/shopify")
async def shopify_webhook(request: Request):
    """Handle incoming Shopify webhooks."""
    body = await request.body()
    topic = request.headers.get("X-Shopify-Topic", "")
    shop_domain = request.headers.get("X-Shopify-Shop-Domain", "")
    hmac_header = request.headers.get("X-Shopify-Hmac-Sha256", "")

    if settings.SHOPIFY_WEBHOOK_HMAC_SECRET:
        computed_hmac = hmac.new(
            settings.SHOPIFY_WEBHOOK_HMAC_SECRET.encode("utf-8"),
            body,
            hashlib.sha256,
        ).digest()
        import base64
        computed_b64 = base64.b64encode(computed_hmac).decode("utf-8")

        if not hmac.compare_digest(computed_b64, hmac_header):
            logger.warning("webhook_hmac_invalid", shop=shop_domain, topic=topic)
            raise HTTPException(status_code=401, detail="Invalid HMAC")

    try:
        import json
        payload = json.loads(body)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    logger.info("shopify_webhook_received", topic=topic, shop=shop_domain)

    async with db_manager.session() as session:
        from backend.app.models.store import Store
        from backend.app.models.system import WebhookLog
        from sqlalchemy import select

        webhook_log = WebhookLog(
            topic=topic,
            direction="inbound",
            headers={
                "topic": topic,
                "shop_domain": shop_domain,
            },
            payload=payload,
            hmac_valid=True,
        )

        store_result = await session.execute(
            select(Store).where(Store.shopify_domain == shop_domain)
        )
        store = store_result.scalar_one_or_none()
        if store:
            webhook_log.store_id = store.id
        session.add(webhook_log)

    if topic == "products/update":
        await _handle_product_update(shop_domain, payload)
    elif topic == "products/create":
        await _handle_product_create(shop_domain, payload)
    elif topic == "products/delete":
        await _handle_product_delete(shop_domain, payload)
    elif topic == "app/uninstalled":
        await _handle_app_uninstall(shop_domain)

    return {"received": True}


async def _handle_product_update(shop_domain: str, payload: dict) -> None:
    """Handle product update webhook."""
    from backend.app.models.product import Product
    from sqlalchemy import select

    shopify_product_id = str(payload.get("id", ""))

    async with db_manager.session() as session:
        result = await session.execute(
            select(Product).where(Product.shopify_product_id == shopify_product_id)
        )
        product = result.scalar_one_or_none()
        if product:
            product.title = payload.get("title", product.title)
            product.vendor = payload.get("vendor", product.vendor)
            product.product_type = payload.get("product_type", product.product_type)
            product.tags = payload.get("tags", product.tags)
            product.body_html = payload.get("body_html", product.body_html)
            product.status = payload.get("status", product.status)

            from backend.app.services.ingestion.base import compute_content_hash
            import json
            product.content_hash = compute_content_hash(json.dumps(payload, sort_keys=True, default=str))


async def _handle_product_create(shop_domain: str, payload: dict) -> None:
    """Handle product create webhook."""
    from backend.app.models.product import Product
    from backend.app.models.store import Store
    from sqlalchemy import select
    import uuid

    shopify_product_id = str(payload.get("id", ""))

    async with db_manager.session() as session:
        existing = await session.execute(
            select(Product).where(Product.shopify_product_id == shopify_product_id)
        )
        if existing.scalar_one_or_none():
            return

        store_result = await session.execute(
            select(Store).where(Store.shopify_domain == shop_domain)
        )
        store = store_result.scalar_one_or_none()
        if store is None:
            return

        product = Product(
            shopify_product_id=shopify_product_id,
            title=payload.get("title", ""),
            body_html=payload.get("body_html"),
            vendor=payload.get("vendor"),
            product_type=payload.get("product_type"),
            handle=payload.get("handle"),
            status=payload.get("status", "active"),
            tags=payload.get("tags", []),
            images=[img.get("src", "") for img in payload.get("images", [])],
            url=payload.get("url"),
            store_id=store.id,
        )
        session.add(product)


async def _handle_product_delete(shop_domain: str, payload: dict) -> None:
    """Handle product delete webhook."""
    from backend.app.models.product import Product
    from sqlalchemy import select

    shopify_product_id = str(payload.get("id", ""))

    async with db_manager.session() as session:
        result = await session.execute(
            select(Product).where(Product.shopify_product_id == shopify_product_id)
        )
        product = result.scalar_one_or_none()
        if product:
            product.is_deleted = True
            product.status = "inactive"


async def _handle_app_uninstall(shop_domain: str) -> None:
    """Handle app uninstall."""
    from backend.app.models.store import Store
    from sqlalchemy import select
    from datetime import datetime, timezone

    async with db_manager.session() as session:
        result = await session.execute(
            select(Store).where(Store.shopify_domain == shop_domain)
        )
        store = result.scalar_one_or_none()
        if store:
            store.status = "disconnected"
            store.is_active = False
            store.uninstalled_at = datetime.now(timezone.utc)


@router.post("/test")
async def test_webhook(
    current_user: dict = Depends(get_current_active_user),
):
    """Test webhook endpoint for development."""
    return {"message": "Webhook endpoint is working"}
