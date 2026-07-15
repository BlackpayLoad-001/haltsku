"""
Store management endpoints.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select

from backend.app.core.database import db_manager
from backend.app.api.v1.dependencies import get_current_active_user
from backend.app.models.store import OAuthToken, Store
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.store import StoreCreate, StoreResponse, StoreUpdate

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("", response_model=PaginatedResponse[StoreResponse])
async def list_stores(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(get_current_active_user),
):
    """List all stores for the current organization."""
    org_id = current_user.get("org")

    async with db_manager.session() as session:
        query = select(Store).where(Store.organization_id == uuid.UUID(org_id))
        total_result = await session.execute(select(func.count()).select_from(query.subquery()))
        total = total_result.scalar()

        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await session.execute(query)
        stores = result.scalars().all()

        items = [
            StoreResponse(
                id=s.id,
                shopify_domain=s.shopify_domain,
                store_name=s.store_name,
                status=s.status,
                is_active=s.is_active,
                product_count=s.product_count,
                last_sync_at=s.last_sync_at.isoformat() if s.last_sync_at else None,
                sync_status=s.sync_status,
                organization_id=s.organization_id,
                created_at=s.created_at.isoformat(),
            )
            for s in stores
        ]

        return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=StoreResponse, status_code=status.HTTP_201_CREATED)
async def create_store(
    request: StoreCreate,
    current_user: dict = Depends(get_current_active_user),
):
    """Connect a new Shopify store."""
    from backend.app.services.shopify import shopify_service

    org_id = current_user.get("org")

    try:
        token_data = await shopify_service.exchange_token(
            request.shopify_domain, request.shopify_access_token
        )
        access_token = token_data["access_token"]

        shop_info = await shopify_service.get_shop_info(access_token, request.shopify_domain)

    except Exception as e:
        logger.error("shopify_connection_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to connect Shopify store: {str(e)}",
        )

    async with db_manager.session() as session:
        existing = await session.execute(
            select(Store).where(Store.shopify_domain == request.shopify_domain)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Store already connected",
            )

        store = Store(
            shopify_domain=request.shopify_domain,
            store_name=shop_info.get("name", request.shopify_domain),
            status="active",
            is_active=True,
            organization_id=uuid.UUID(org_id),
            installed_at=datetime.now(timezone.utc),
        )
        session.add(store)
        await session.flush()

        oauth_token = OAuthToken(
            access_token=access_token,
            token_type="offline",
            scope=token_data.get("scope", ""),
            store_id=store.id,
        )
        session.add(oauth_token)

        return StoreResponse(
            id=store.id,
            shopify_domain=store.shopify_domain,
            store_name=store.store_name,
            status=store.status,
            is_active=store.is_active,
            product_count=store.product_count,
            last_sync_at=None,
            sync_status=store.sync_status,
            organization_id=store.organization_id,
            created_at=store.created_at.isoformat(),
        )


@router.get("/{store_id}", response_model=StoreResponse)
async def get_store(
    store_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Get store details."""
    org_id = current_user.get("org")

    async with db_manager.session() as session:
        result = await session.execute(
            select(Store).where(
                Store.id == uuid.UUID(store_id),
                Store.organization_id == uuid.UUID(org_id),
            )
        )
        store = result.scalar_one_or_none()
        if store is None:
            raise HTTPException(status_code=404, detail="Store not found")

        return StoreResponse(
            id=store.id,
            shopify_domain=store.shopify_domain,
            store_name=store.store_name,
            status=store.status,
            is_active=store.is_active,
            product_count=store.product_count,
            last_sync_at=store.last_sync_at.isoformat() if store.last_sync_at else None,
            sync_status=store.sync_status,
            organization_id=store.organization_id,
            created_at=store.created_at.isoformat(),
        )


@router.patch("/{store_id}", response_model=StoreResponse)
async def update_store(
    store_id: str,
    request: StoreUpdate,
    current_user: dict = Depends(get_current_active_user),
):
    """Update store settings."""
    org_id = current_user.get("org")

    async with db_manager.session() as session:
        result = await session.execute(
            select(Store).where(
                Store.id == uuid.UUID(store_id),
                Store.organization_id == uuid.UUID(org_id),
            )
        )
        store = result.scalar_one_or_none()
        if store is None:
            raise HTTPException(status_code=404, detail="Store not found")

        if request.settings is not None:
            store.settings = {**store.settings, **request.settings}
        if request.is_active is not None:
            store.is_active = request.is_active

        return StoreResponse(
            id=store.id,
            shopify_domain=store.shopify_domain,
            store_name=store.store_name,
            status=store.status,
            is_active=store.is_active,
            product_count=store.product_count,
            last_sync_at=store.last_sync_at.isoformat() if store.last_sync_at else None,
            sync_status=store.sync_status,
            organization_id=store.organization_id,
            created_at=store.created_at.isoformat(),
        )


@router.delete("/{store_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_store(
    store_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Disconnect and soft-delete a store."""
    org_id = current_user.get("org")

    async with db_manager.session() as session:
        result = await session.execute(
            select(Store).where(
                Store.id == uuid.UUID(store_id),
                Store.organization_id == uuid.UUID(org_id),
            )
        )
        store = result.scalar_one_or_none()
        if store is None:
            raise HTTPException(status_code=404, detail="Store not found")

        from backend.app.models.store import OAuthToken
        tokens_result = await session.execute(
            select(OAuthToken).where(OAuthToken.store_id == store.id)
        )
        for token in tokens_result.scalars().all():
            token.is_active = False

        store.status = "disconnected"
        store.is_active = False
        store.uninstalled_at = datetime.now(timezone.utc)

        from backend.app.models.product import Product
        products_result = await session.execute(
            select(Product).where(Product.store_id == store.id)
        )
        for product in products_result.scalars().all():
            product.is_deleted = True
            product.status = "inactive"
