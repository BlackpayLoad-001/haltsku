"""
Product catalog models synced from Shopify stores.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import BaseModel


class Product(BaseModel):
    """Product from a Shopify store catalog."""

    __tablename__ = "products"
    __table_args__ = (
        Index("ix_products_store_id", "store_id"),
        Index("ix_products_shopify_product_id", "shopify_product_id"),
        Index("ix_products_vendor", "vendor"),
        Index("ix_products_product_type", "product_type"),
        Index("ix_products_status", "status"),
        Index("ix_products_gtin", "gtin"),
        Index("ix_products_upc", "upc"),
        Index("ix_products_ean", "ean"),
        Index("ix_products_asin", "asin"),
        Index("ix_products_model_number", "model_number"),
        Index("ix_products_sku", "sku"),
        Index("ix_products_title_search", "title", postgresql_using="gin", postgresql_ops={"title": "gin_trgm_ops"}),
    )

    shopify_product_id: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    body_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    vendor: Mapped[str | None] = mapped_column(String(255), nullable=True)
    product_type: Mapped[str | None] = mapped_column(String(255), nullable=True)
    handle: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="active", nullable=False)
    tags: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    images: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Product identifiers
    gtin: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    upc: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    ean: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    asin: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    sku: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    model_number: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    isbn: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mpn: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Manufacturer info
    manufacturer: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    brand: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

    # Normalized fields for matching
    normalized_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    normalized_tokens: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    embedding_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding: Mapped[list | None] = mapped_column(ARRAY(Float), nullable=True)

    # Recall status
    is_recalled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    recall_tag: Mapped[str | None] = mapped_column(String(100), nullable=True)
    recall_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Sync metadata
    shopify_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Relationships
    store_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="CASCADE"),
        nullable=False,
    )
    store: Mapped["Store"] = relationship("Store", back_populates="products")
    variants: Mapped[list["ProductVariant"]] = relationship(
        "ProductVariant", back_populates="product", lazy="selectin", cascade="all, delete-orphan"
    )
    collections: Mapped[list["ProductCollection"]] = relationship(
        "ProductCollection", back_populates="product", lazy="noload"
    )
    matching_results: Mapped[list["MatchingResult"]] = relationship(
        "MatchingResult", back_populates="product", lazy="noload"
    )


class ProductVariant(BaseModel):
    """Product variant with its own identifiers."""

    __tablename__ = "product_variants"
    __table_args__ = (
        Index("ix_product_variants_product_id", "product_id"),
        Index("ix_product_variants_shopify_variant_id", "shopify_variant_id"),
        Index("ix_product_variants_sku", "sku"),
        Index("ix_product_variants_barcode", "barcode"),
    )

    shopify_variant_id: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    sku: Mapped[str | None] = mapped_column(String(255), nullable=True)
    barcode: Mapped[str | None] = mapped_column(String(255), nullable=True)
    price: Mapped[str | None] = mapped_column(String(50), nullable=True)
    compare_at_price: Mapped[str | None] = mapped_column(String(50), nullable=True)
    weight: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_unit: Mapped[str | None] = mapped_column(String(10), nullable=True)
    option1: Mapped[str | None] = mapped_column(String(255), nullable=True)
    option2: Mapped[str | None] = mapped_column(String(255), nullable=True)
    option3: Mapped[str | None] = mapped_column(String(255), nullable=True)
    inventory_quantity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    requires_shipping: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    gtin: Mapped[str | None] = mapped_column(String(255), nullable=True)
    upc: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ean: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mpn: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )
    product: Mapped["Product"] = relationship("Product", back_populates="variants")


class Collection(BaseModel):
    """Shopify collection."""

    __tablename__ = "collections"
    __table_args__ = (
        Index("ix_collections_store_id", "store_id"),
        Index("ix_collections_shopify_collection_id", "shopify_collection_id"),
    )

    shopify_collection_id: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    handle: Mapped[str | None] = mapped_column(String(255), nullable=True)
    body_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    collection_type: Mapped[str] = mapped_column(String(50), default="custom", nullable=False)
    sort_order: Mapped[str | None] = mapped_column(String(50), nullable=True)
    image: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    products_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    store_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="CASCADE"),
        nullable=False,
    )

    products: Mapped[list["ProductCollection"]] = relationship(
        "ProductCollection", back_populates="collection", lazy="noload"
    )


class ProductCollection(BaseModel):
    """Many-to-many relationship between products and collections."""

    __tablename__ = "product_collections"
    __table_args__ = (
        Index("ix_product_collections_product_id", "product_id"),
        Index("ix_product_collections_collection_id", "collection_id"),
        Index("ix_product_collections_unique", "product_id", "collection_id", unique=True),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )
    collection_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("collections.id", ondelete="CASCADE"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    product: Mapped["Product"] = relationship("Product", back_populates="collections")
    collection: Mapped["Collection"] = relationship("Collection", back_populates="products")
