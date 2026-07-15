"""
Recall record endpoints.
"""

from __future__ import annotations

import uuid

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select

from backend.app.core.database import db_manager
from backend.app.api.v1.dependencies import get_current_active_user
from backend.app.models.recall import RecallRecord
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.recall import RecallRecordResponse

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("", response_model=PaginatedResponse[RecallRecordResponse])
async def list_recalls(
    search: str | None = None,
    country: str | None = None,
    risk_level: str | None = None,
    brand: str | None = None,
    is_active: bool | None = True,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(get_current_active_user),
):
    """List recall records with filtering."""
    async with db_manager.session() as session:
        query = select(RecallRecord)

        if search:
            query = query.where(
                or_(
                    RecallRecord.title.ilike(f"%{search}%"),
                    RecallRecord.brand.ilike(f"%{search}%"),
                    RecallRecord.manufacturer.ilike(f"%{search}%"),
                    RecallRecord.recall_number.ilike(f"%{search}%"),
                )
            )
        if country:
            query = query.join(RecallRecord.country).filter(
                RecallRecord.country.has(code=country.upper())
            )
        if risk_level:
            query = query.where(RecallRecord.risk_level == risk_level)
        if brand:
            query = query.where(RecallRecord.brand.ilike(f"%{brand}%"))
        if is_active is not None:
            query = query.where(RecallRecord.is_active == is_active)

        total_result = await session.execute(select(func.count()).select_from(query.subquery()))
        total = total_result.scalar()

        query = query.order_by(RecallRecord.recalled_at.desc().nullslast())
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await session.execute(query)
        records = result.scalars().all()

        items = [
            RecallRecordResponse(
                id=r.id,
                source_id=r.source_id,
                recall_number=r.recall_number,
                title=r.title,
                description=r.description,
                brand=r.brand,
                manufacturer=r.manufacturer,
                product_name=r.product_name,
                hazard=r.hazard,
                risk_level=r.risk_level,
                category=r.category,
                model_numbers=r.model_numbers or [],
                upc_codes=r.upc_codes or [],
                gtin_codes=r.gtin_codes or [],
                ean_codes=r.ean_codes or [],
                asin_codes=r.asin_codes or [],
                sku_codes=r.sku_codes or [],
                recalled_at=r.recalled_at.isoformat() if r.recalled_at else None,
                source_url=r.source_url,
                images=r.images or [],
                corrective_action=r.corrective_action,
                country_id=r.country_id,
                is_active=r.is_active,
                confidence_score=r.confidence_score,
                language=r.language,
                created_at=r.created_at.isoformat(),
            )
            for r in records
        ]

        return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.get("/{recall_id}", response_model=RecallRecordResponse)
async def get_recall(
    recall_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Get recall record details."""
    async with db_manager.session() as session:
        result = await session.execute(
            select(RecallRecord).where(RecallRecord.id == uuid.UUID(recall_id))
        )
        record = result.scalar_one_or_none()
        if record is None:
            raise HTTPException(status_code=404, detail="Recall record not found")

        return RecallRecordResponse(
            id=record.id,
            source_id=record.source_id,
            recall_number=record.recall_number,
            title=record.title,
            description=record.description,
            brand=record.brand,
            manufacturer=record.manufacturer,
            product_name=record.product_name,
            hazard=record.hazard,
            risk_level=record.risk_level,
            category=record.category,
            model_numbers=record.model_numbers or [],
            upc_codes=record.upc_codes or [],
            gtin_codes=record.gtin_codes or [],
            ean_codes=record.ean_codes or [],
            asin_codes=record.asin_codes or [],
            sku_codes=record.sku_codes or [],
            recalled_at=record.recalled_at.isoformat() if record.recalled_at else None,
            source_url=record.source_url,
            images=record.images or [],
            corrective_action=record.corrective_action,
            country_id=record.country_id,
            is_active=record.is_active,
            confidence_score=record.confidence_score,
            language=record.language,
            created_at=record.created_at.isoformat(),
        )
