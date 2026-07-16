"""
Matching and recall check endpoints.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select

from backend.app.core.database import db_manager
from backend.app.api.v1.dependencies import get_current_active_user
from backend.app.models.matching import MatchingResult, MerchantAction
from backend.app.models.recall import RecallRecord
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.matching import (
    CheckRecallRequest,
    CheckRecallResponse,
    MatchingResultResponse,
    MerchantActionCreate,
    MerchantActionResponse,
)

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.post("/check", response_model=CheckRecallResponse)
async def check_recall(
    request: CheckRecallRequest,
    current_user: dict = Depends(get_current_active_user),
):
    """Check a product against all active recall records."""
    org_id = current_user.get("org")
    if org_id:
        from backend.app.models.user import Organization
        async with db_manager.session() as check_session:
            org = await check_session.get(Organization, uuid.UUID(org_id))
            if org and org.plan_type == "free":
                now = datetime.now(timezone.utc)
                first_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

                count_result = await check_session.execute(
                    select(func.count()).select_from(
                        select(MatchingResult).join(MatchingResult.store).filter(
                            MatchingResult.store.has(organization_id=org.id),
                            MatchingResult.matched_at >= first_of_month,
                        ).subquery()
                    )
                )
                monthly_count = count_result.scalar() or 0
                if monthly_count >= 100:
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Free tier limit reached (100 recalls/month). Upgrade to continue.",
                    )

    from backend.app.services.matching.engine import MatchingEngine

    engine = MatchingEngine()

    product_data = {
        "id": str(request.product_id) if request.product_id else "manual-check",
        "store_id": str(request.store_id),
        "title": request.product_title or "",
        "vendor": request.product_vendor or "",
        "upc": request.product_upc,
        "gtin": request.product_gtin,
        "ean": request.product_ean,
        "asin": request.product_asin,
        "sku": request.product_sku,
        "model_number": request.product_model,
    }

    async with db_manager.session() as session:
        recalls_result = await session.execute(
            select(RecallRecord).where(RecallRecord.is_active == True)
        )
        recalls = recalls_result.scalars().all()

        recall_dicts = [
            {
                "id": str(r.id),
                "title": r.title,
                "brand": r.brand,
                "manufacturer": r.manufacturer,
                "hazard": r.hazard,
                "upc_codes": r.upc_codes or [],
                "gtin_codes": r.gtin_codes or [],
                "ean_codes": r.ean_codes or [],
                "asin_codes": r.asin_codes or [],
                "model_numbers": r.model_numbers or [],
                "sku_codes": r.sku_codes or [],
                "embedding": r.embedding,
            }
            for r in recalls
        ]

    matches = await engine.match_product(product_data, recall_dicts)

    match_responses = [
        MatchingResultResponse(
            product_id=uuid.UUID(m["product_id"]) if m["product_id"] != "manual-check" else uuid.uuid4(),
            recall_record_id=uuid.UUID(m["recall_record_id"]),
            store_id=uuid.UUID(m["store_id"]),
            confidence_score=m["confidence_score"],
            matching_stage=m["matching_stage"],
            status="pending",
            match_details=m["match_details"],
            matched_identifiers=m["matched_identifiers"],
            score_breakdown=m["score_breakdown"],
            matched_at=datetime.now(timezone.utc).isoformat(),
        )
        for m in matches
    ]

    return CheckRecallResponse(
        product_id=request.product_id,
        matches_found=len(matches),
        matches=match_responses,
        checked_at=datetime.now(timezone.utc).isoformat(),
    )


@router.get("", response_model=PaginatedResponse[MatchingResultResponse])
async def list_matches(
    store_id: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
    min_confidence: float | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(get_current_active_user),
):
    """List matching results."""
    org_id = current_user.get("org")

    async with db_manager.session() as session:
        query = select(MatchingResult).join(MatchingResult.store).filter(
            MatchingResult.store.has(organization_id=uuid.UUID(org_id))
        )

        if store_id:
            query = query.where(MatchingResult.store_id == uuid.UUID(store_id))
        if status_filter:
            query = query.where(MatchingResult.status == status_filter)
        if min_confidence is not None:
            query = query.where(MatchingResult.confidence_score >= min_confidence)

        total_result = await session.execute(select(func.count()).select_from(query.subquery()))
        total = total_result.scalar()

        query = query.order_by(MatchingResult.confidence_score.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await session.execute(query)
        matches = result.scalars().all()

        items = []
        for m in matches:
            recall_result = await session.execute(
                select(RecallRecord).where(RecallRecord.id == m.recall_record_id)
            )
            recall = recall_result.scalar_one_or_none()

            items.append(
                MatchingResultResponse(
                    id=m.id,
                    product_id=m.product_id,
                    recall_record_id=m.recall_record_id,
                    store_id=m.store_id,
                    confidence_score=m.confidence_score,
                    matching_stage=m.matching_stage,
                    status=m.status,
                    match_details=m.match_details,
                    matched_identifiers=m.matched_identifiers,
                    score_breakdown=m.score_breakdown,
                    matched_at=m.matched_at.isoformat(),
                    recall_title=recall.title if recall else None,
                    recall_number=recall.recall_number if recall else None,
                    risk_level=recall.risk_level if recall else None,
                )
            )

        return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.post("/{match_id}/action", response_model=MerchantActionResponse)
async def take_action(
    match_id: str,
    request: MerchantActionCreate,
    current_user: dict = Depends(get_current_active_user),
):
    """Take action on a matching result (tag, hide, archive, dismiss)."""
    from datetime import datetime, timezone

    async with db_manager.session() as session:
        result = await session.execute(
            select(MatchingResult).where(MatchingResult.id == uuid.UUID(match_id))
        )
        match = result.scalar_one_or_none()
        if match is None:
            raise HTTPException(status_code=404, detail="Match not found")

        action = MerchantAction(
            matching_result_id=match.id,
            store_id=match.store_id,
            action_type=request.action_type,
            action_details={"notes": request.notes} if request.notes else {},
            performed_by=uuid.UUID(current_user["sub"]),
            performed_at=datetime.now(timezone.utc),
            is_success=True,
        )
        session.add(action)

        if request.action_type == "mark_false_positive":
            match.status = "false_positive"
            match.is_false_positive = True
        elif request.action_type == "dismiss":
            match.status = "false_positive"
        elif request.action_type in ("tag_product", "hide_product", "archive_product"):
            match.status = "confirmed"

        return MerchantActionResponse(
            id=action.id,
            matching_result_id=action.matching_result_id,
            action_type=action.action_type,
            action_details=action.action_details,
            is_success=action.is_success,
            error_message=action.error_message,
            performed_at=action.performed_at.isoformat(),
        )
