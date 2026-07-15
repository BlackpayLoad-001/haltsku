"""
Shopify Store and OAuth Token models.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import BaseModel


class Store(BaseModel):
    """Shopify store connected to an organization."""

    __tablename__ = "stores"
    __table_args__ = (
        Index("ix_stores_shopify_domain", "shopify_domain", unique=True),
        Index("ix_stores_organization_id", "organization_id"),
        Index("ix_stores_status", "status"),
    )

    shopify_domain: Mapped[str] = mapped_column(String(255), nullable=False)
    shopify_store_gid: Mapped[str | None] = mapped_column(String(255), nullable=True)
    store_name: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    scopes: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    installed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    uninstalled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    settings: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    product_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sync_status: Mapped[str] = mapped_column(String(50), default="idle", nullable=False)
    metadata_extra: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Relationships
    organization: Mapped["Organization"] = relationship("Organization", back_populates="stores")
    oauth_tokens: Mapped[list["OAuthToken"]] = relationship(
        "OAuthToken", back_populates="store", lazy="selectin"
    )
    products: Mapped[list["Product"]] = relationship("Product", back_populates="store", lazy="selectin")
    matching_results: Mapped[list["MatchingResult"]] = relationship(
        "MatchingResult", back_populates="store", lazy="noload"
    )
    alerts: Mapped[list["Alert"]] = relationship("Alert", back_populates="store", lazy="noload")
    webhook_logs: Mapped[list["WebhookLog"]] = relationship(
        "WebhookLog", back_populates="store", lazy="noload"
    )


class OAuthToken(BaseModel):
    """OAuth tokens for Shopify store access."""

    __tablename__ = "oauth_tokens"
    __table_args__ = (
        Index("ix_oauth_tokens_store_id", "store_id"),
        Index("ix_oauth_tokens_token_type", "token_type"),
    )

    access_token: Mapped[str] = mapped_column(Text, nullable=False)
    token_type: Mapped[str] = mapped_column(String(50), nullable=False)
    scope: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    store_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Relationships
    store: Mapped["Store"] = relationship("Store", back_populates="oauth_tokens")
