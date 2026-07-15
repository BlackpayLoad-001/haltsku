"""
Search endpoints.
"""

from __future__ import annotations

import uuid

import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select

from backend.app.core.database import db_manager
from backend.app.api.v1.dependencies import get_current_active_user
from backend.app.models.product import Product
from backend.app.models.recall import RecallRecord

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("")
async def search(
    q: str = Query(..., min_length=1, max_length=500),
    entity_type: str = Query("all", pattern="^(all|products|recalls)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(get_current_active_user),
):
    """Global search across products and recalls."""
    results = {"products": [], "recalls": []}

    async with db_manager.session() as session:
        if entity_type in ("all", "products"):
            org_id = current_user.get("org")
            product_result = await session.execute(
                select(Product)
                .join(Product.store)
                .filter(Product.store.has(organization_id=uuid.UUID(org_id)))
                .where(
                    or_(
                        Product.title.ilike(f"%{q}%"),
                        Product.vendor.ilike(f"%{q}%"),
                        Product.brand.ilike(f"%{q}%"),
                        Product.sku.ilike(f"%{q}%"),
                        Product.gtin.ilike(f"%{q}%"),
                        Product.upc.ilike(f"%{q}%"),
                    )
                )
                .limit(page_size)
            )
            products = product_result.scalars().all()
            results["products"] = [
                {
                    "id": str(p.id),
                    "title": p.title,
                    "vendor": p.vendor,
                    "sku": p.sku,
                    "is_recalled": p.is_recalled,
                    "type": "product",
                }
                for p in products
            ]

        if entity_type in ("all", "recalls"):
            recall_result = await session.execute(
                select(RecallRecord)
                .where(
                    or_(
                        RecallRecord.title.ilike(f"%{q}%"),
                        RecallRecord.brand.ilike(f"%{q}%"),
                        RecallRecord.manufacturer.ilike(f"%{q}%"),
                        RecallRecord.recall_number.ilike(f"%{q}%"),
                        RecallRecord.hazard.ilike(f"%{q}%"),
                    )
                )
                .limit(page_size)
            )
            recalls = recall_result.scalars().all()
            results["recalls"] = [
                {
                    "id": str(r.id),
                    "title": r.title,
                    "brand": r.brand,
                    "recall_number": r.recall_number,
                    "risk_level": r.risk_level,
                    "type": "recall",
                }
                for r in recalls
            ]

    total = len(results["products"]) + len(results["recalls"])

    return {
        "query": q,
        "total": total,
        "results": results,
    }
