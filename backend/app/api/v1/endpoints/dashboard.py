"""
Dashboard aggregation endpoints.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select

from backend.app.core.database import db_manager
from backend.app.api.v1.dependencies import get_current_active_user
from backend.app.models.matching import MatchingResult
from backend.app.models.product import Product
from backend.app.models.recall import RecallRecord
from backend.app.models.store import Store

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("")
async def get_dashboard(
    store_id: str | None = None,
    current_user: dict = Depends(get_current_active_user),
):
    """Get dashboard summary statistics."""
    org_id = current_user.get("org")

    async with db_manager.session() as session:
        store_query = select(Store).where(Store.organization_id == uuid.UUID(org_id))
        if store_id:
            store_query = store_query.where(Store.id == uuid.UUID(store_id))
        stores_result = await session.execute(store_query)
        stores = stores_result.scalars().all()
        store_ids = [s.id for s in stores]

        total_products = 0
        total_recalled_products = 0
        total_matches = 0
        pending_matches = 0

        for sid in store_ids:
            product_count = await session.execute(
                select(func.count()).select_from(Product).where(
                    Product.store_id == sid, Product.is_deleted == False
                )
            )
            total_products += product_count.scalar() or 0

            recalled_count = await session.execute(
                select(func.count()).select_from(Product).where(
                    Product.store_id == sid, Product.is_recalled == True
                )
            )
            total_recalled_products += recalled_count.scalar() or 0

            match_count = await session.execute(
                select(func.count()).select_from(MatchingResult).where(
                    MatchingResult.store_id == sid
                )
            )
            total_matches += match_count.scalar() or 0

            pending_count = await session.execute(
                select(func.count()).select_from(MatchingResult).where(
                    MatchingResult.store_id == sid, MatchingResult.status == "pending"
                )
            )
            pending_matches += pending_count.scalar() or 0

        active_recalls = await session.execute(
            select(func.count()).select_from(RecallRecord).where(
                RecallRecord.is_active == True
            )
        )

        thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
        new_recalls_30d = await session.execute(
            select(func.count()).select_from(RecallRecord).where(
                RecallRecord.created_at >= thirty_days_ago
            )
        )

        return {
            "total_stores": len(stores),
            "total_products": total_products,
            "total_recalled_products": total_recalled_products,
            "total_matches": total_matches,
            "pending_matches": pending_matches,
            "active_recalls": active_recalls.scalar() or 0,
            "new_recalls_30d": new_recalls_30d.scalar() or 0,
        }


@router.get("/activity")
async def get_activity(
    store_id: str | None = None,
    days: int = Query(30, ge=1, le=365),
    current_user: dict = Depends(get_current_active_user),
):
    """Get recent matching activity."""
    org_id = current_user.get("org")
    since = datetime.now(timezone.utc) - timedelta(days=days)

    async with db_manager.session() as session:
        store_query = select(Store).where(Store.organization_id == uuid.UUID(org_id))
        if store_id:
            store_query = store_query.where(Store.id == uuid.UUID(store_id))
        stores_result = await session.execute(store_query)
        store_ids = [s.id for s in stores_result.scalars().all()]

        matches_result = await session.execute(
            select(MatchingResult)
            .where(MatchingResult.store_id.in_(store_ids))
            .where(MatchingResult.matched_at >= since)
            .order_by(MatchingResult.matched_at.desc())
            .limit(100)
        )
        matches = matches_result.scalars().all()

        return {
            "activity": [
                {
                    "id": str(m.id),
                    "product_id": str(m.product_id),
                    "recall_record_id": str(m.recall_record_id),
                    "confidence_score": m.confidence_score,
                    "matching_stage": m.matching_stage,
                    "status": m.status,
                    "matched_at": m.matched_at.isoformat(),
                }
                for m in matches
            ],
            "total": len(matches),
        }
