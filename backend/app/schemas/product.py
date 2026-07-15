"""
Product schemas.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    """Product creation request (internal use during sync)."""

    shopify_product_id: str
    title: str = Field(..., max_length=500)
    body_html: str | None = None
    vendor: str | None = None
    product_type: str | None = None
    handle: str | None = None
    status: str = "active"
    tags: list[str] = []
    images: list[dict] = []
    url: str | None = None
    gtin: str | None = None
    upc: str | None = None
    ean: str | None = None
    asin: str | None = None
    sku: str | None = None
    model_number: str | None = None
    manufacturer: str | None = None
    brand: str | None = None


class ProductUpdate(BaseModel):
    """Product update request."""

    title: str | None = Field(default=None, max_length=500)
    body_html: str | None = None
    vendor: str | None = None
    product_type: str | None = None
    status: str | None = None
    tags: list[str] | None = None
    images: list[dict] | None = None
    gtin: str | None = None
    upc: str | None = None
    ean: str | None = None
    asin: str | None = None
    sku: str | None = None
    model_number: str | None = None
    manufacturer: str | None = None
    brand: str | None = None


class ProductVariantResponse(BaseModel):
    """Product variant response."""

    id: UUID
    shopify_variant_id: str
    title: str
    sku: str | None = None
    barcode: str | None = None
    price: str | None = None
    inventory_quantity: int | None = None

    model_config = {"from_attributes": True}


class ProductResponse(BaseModel):
    """Product response model."""

    id: UUID
    shopify_product_id: str
    title: str
    vendor: str | None = None
    product_type: str | None = None
    status: str
    tags: list[str]
    images: list[dict]
    url: str | None = None
    gtin: str | None = None
    upc: str | None = None
    ean: str | None = None
    asin: str | None = None
    sku: str | None = None
    model_number: str | None = None
    manufacturer: str | None = None
    brand: str | None = None
    is_recalled: bool
    recall_tag: str | None = None
    store_id: UUID
    variants: list[ProductVariantResponse] = []
    created_at: str

    model_config = {"from_attributes": True}
