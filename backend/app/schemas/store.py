"""
Store schemas.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class StoreCreate(BaseModel):
    """Store connection request."""

    shopify_domain: str = Field(..., description="Shop domain (e.g., my-store.myshopify.com)")
    shopify_access_token: str = Field(..., description="Shopify access token")


class StoreUpdate(BaseModel):
    """Store update request."""

    settings: dict | None = None
    is_active: bool | None = None


class StoreResponse(BaseModel):
    """Store response model."""

    id: UUID
    shopify_domain: str
    store_name: str
    status: str
    is_active: bool
    product_count: int
    last_sync_at: str | None = None
    sync_status: str
    organization_id: UUID
    created_at: str

    model_config = {"from_attributes": True}
