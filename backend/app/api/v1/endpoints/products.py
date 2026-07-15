"""
Product management endpoints.
"""

from __future__ import annotations

import uuid

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select

from backend.app.core.database import db_manager
from backend.app.api.v1.dependencies import get_current_active_user
from backend.app.models.product import Product
from backend.app.schemas.common import PaginatedResponse
from backend.app.schemas.product import ProductResponse, ProductUpdate

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("", response_model=PaginatedResponse[ProductResponse])
async def list_products(
    store_id: str | None = None,
    search: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
    is_recalled: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(get_current_active_user),
):
    """List products with filtering and pagination."""
    org_id = current_user.get("org")

    async with db_manager.session() as session:
        query = select(Product).join(Product.store).filter(
            Product.store.has(organization_id=uuid.UUID(org_id))
        )

        if store_id:
            query = query.where(Product.store_id == uuid.UUID(store_id))
        if search:
            query = query.where(
                or_(
                    Product.title.ilike(f"%{search}%"),
                    Product.vendor.ilike(f"%{search}%"),
                    Product.brand.ilike(f"%{search}%"),
                    Product.sku.ilike(f"%{search}%"),
                )
            )
        if status_filter:
            query = query.where(Product.status == status_filter)
        if is_recalled is not None:
            query = query.where(Product.is_recalled == is_recalled)

        total_result = await session.execute(select(func.count()).select_from(query.subquery()))
        total = total_result.scalar()

        query = query.order_by(Product.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await session.execute(query)
        products = result.scalars().all()

        items = [
            ProductResponse(
                id=p.id,
                shopify_product_id=p.shopify_product_id,
                title=p.title,
                vendor=p.vendor,
                product_type=p.product_type,
                status=p.status,
                tags=p.tags or [],
                images=p.images or [],
                url=p.url,
                gtin=p.gtin,
                upc=p.upc,
                ean=p.ean,
                asin=p.asin,
                sku=p.sku,
                model_number=p.model_number,
                manufacturer=p.manufacturer,
                brand=p.brand,
                is_recalled=p.is_recalled,
                recall_tag=p.recall_tag,
                store_id=p.store_id,
                variants=[],
                created_at=p.created_at.isoformat(),
            )
            for p in products
        ]

        return PaginatedResponse.create(items=items, total=total, page=page, page_size=page_size)


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Get product details."""
    async with db_manager.session() as session:
        result = await session.execute(
            select(Product).where(Product.id == uuid.UUID(product_id))
        )
        product = result.scalar_one_or_none()
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")

        return ProductResponse(
            id=product.id,
            shopify_product_id=product.shopify_product_id,
            title=product.title,
            vendor=product.vendor,
            product_type=product.product_type,
            status=product.status,
            tags=product.tags or [],
            images=product.images or [],
            url=product.url,
            gtin=product.gtin,
            upc=product.upc,
            ean=product.ean,
            asin=product.asin,
            sku=product.sku,
            model_number=product.model_number,
            manufacturer=product.manufacturer,
            brand=product.brand,
            is_recalled=product.is_recalled,
            recall_tag=product.recall_tag,
            store_id=product.store_id,
            variants=[],
            created_at=product.created_at.isoformat(),
        )


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: str,
    request: ProductUpdate,
    current_user: dict = Depends(get_current_active_user),
):
    """Update product details."""
    async with db_manager.session() as session:
        result = await session.execute(
            select(Product).where(Product.id == uuid.UUID(product_id))
        )
        product = result.scalar_one_or_none()
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")

        update_data = request.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(product, field, value)

        return ProductResponse(
            id=product.id,
            shopify_product_id=product.shopify_product_id,
            title=product.title,
            vendor=product.vendor,
            product_type=product.product_type,
            status=product.status,
            tags=product.tags or [],
            images=product.images or [],
            url=product.url,
            gtin=product.gtin,
            upc=product.upc,
            ean=product.ean,
            asin=product.asin,
            sku=product.sku,
            model_number=product.model_number,
            manufacturer=product.manufacturer,
            brand=product.brand,
            is_recalled=product.is_recalled,
            recall_tag=product.recall_tag,
            store_id=product.store_id,
            variants=[],
            created_at=product.created_at.isoformat(),
        )


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Soft-delete a product."""
    async with db_manager.session() as session:
        result = await session.execute(
            select(Product).where(Product.id == uuid.UUID(product_id))
        )
        product = result.scalar_one_or_none()
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")

        product.is_deleted = True
        product.status = "inactive"
