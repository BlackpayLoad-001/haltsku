"""
Recall record models for government recall data storage.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import BaseModel


class Country(BaseModel):
    """Country reference table."""

    __tablename__ = "countries"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(10), nullable=False, unique=True)
    region: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Jurisdiction(BaseModel):
    """Government jurisdiction (state, province, agency)."""

    __tablename__ = "jurisdictions"
    __table_args__ = (
        Index("ix_jurisdictions_country_id", "country_id"),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    agency_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    agency_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    agency_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    country_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("countries.id", ondelete="CASCADE"),
        nullable=False,
    )
    country: Mapped["Country"] = relationship("Country")


class RecallSource(BaseModel):
    """Government recall source configuration."""

    __tablename__ = "recall_sources"
    __table_args__ = (
        Index("ix_recall_sources_name", "name", unique=True),
    )

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    source_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    feed_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    data_type: Mapped[str] = mapped_column(String(50), nullable=False)
    country_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("countries.id", ondelete="CASCADE"),
        nullable=False,
    )
    jurisdiction_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("jurisdictions.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    polling_interval_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    last_fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_successful_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    etag: Mapped[str | None] = mapped_column(String(255), nullable=True)
    last_modified: Mapped[str | None] = mapped_column(String(255), nullable=True)
    config: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    metadata_extra: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    country: Mapped["Country"] = relationship("Country")
    jurisdiction: Mapped["Jurisdiction | None"] = relationship("Jurisdiction")
    raw_documents: Mapped[list["RawRecallDocument"]] = relationship(
        "RawRecallDocument", back_populates="source", lazy="noload"
    )
    recall_records: Mapped[list["RecallRecord"]] = relationship(
        "RecallRecord", back_populates="source", lazy="noload"
    )


class RawRecallDocument(BaseModel):
    """Raw recall document before normalization."""

    __tablename__ = "raw_recall_documents"
    __table_args__ = (
        Index("ix_raw_recall_documents_source_id", "source_id"),
        Index("ix_raw_recall_documents_content_hash", "content_hash", unique=True),
        Index("ix_raw_recall_documents_status", "processing_status"),
        Index("ix_raw_recall_documents_fetched_at", "fetched_at"),
    )

    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recall_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    external_id: Mapped[str | None] = mapped_column(String(500), nullable=True)
    title: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    raw_content: Mapped[str] = mapped_column(Text, nullable=False)
    content_type: Mapped[str] = mapped_column(String(50), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    processing_status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    metadata_extra: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)

    source: Mapped["RecallSource"] = relationship("RecallSource", back_populates="raw_documents")
    recall_record: Mapped["RecallRecord | None"] = relationship(
        "RecallRecord", back_populates="raw_document", uselist=False
    )


class RecallCategory(BaseModel):
    """Product category for recall classification."""

    __tablename__ = "recall_categories"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recall_categories.id", ondelete="SET NULL"),
        nullable=True,
    )
    level: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    parent: Mapped["RecallCategory | None"] = relationship(
        "RecallCategory", remote_side="RecallCategory.id"
    )
    children: Mapped[list["RecallCategory"]] = relationship("RecallCategory", back_populates="parent")


class Hazard(BaseModel):
    """Hazard type reference."""

    __tablename__ = "hazards"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    cpg: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class RecallRecord(BaseModel):
    """Normalized recall record from government sources."""

    __tablename__ = "recall_records"
    __table_args__ = (
        Index("ix_recall_records_source_id", "source_id"),
        Index("ix_recall_records_recall_number", "recall_number"),
        Index("ix_recall_records_country_id", "country_id"),
        Index("ix_recall_records_risk_level", "risk_level"),
        Index("ix_recall_records_recalled_at", "recalled_at"),
        Index("ix_recall_records_brand", "brand"),
        Index("ix_recall_records_manufacturer", "manufacturer"),
        Index("ix_recall_records_is_active", "is_active"),
        Index("ix_recall_records_embedding", "embedding", postgresql_using="ivfflat"),
        Index("ix_recall_records_embedding_cosine", "embedding", postgresql_using="hnsw", postgresql_with={"m": 16, "ef_construction": 64}),
    )

    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recall_sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    raw_document_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("raw_recall_documents.id", ondelete="SET NULL"),
        nullable=True,
    )
    country_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("countries.id", ondelete="CASCADE"),
        nullable=False,
    )
    recall_number: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(1000), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    brand: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    manufacturer: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    product_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    hazard: Mapped[str | None] = mapped_column(String(500), nullable=True)
    risk_level: Mapped[str] = mapped_column(String(50), default="medium", nullable=False, index=True)
    category: Mapped[str | None] = mapped_column(String(255), nullable=True)
    model_numbers: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    serial_numbers: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    upc_codes: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    gtin_codes: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    ean_codes: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    asin_codes: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    sku_codes: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    product_identifiers: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    recalled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    images: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    corrective_action: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    translated_title: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    translated_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    embedding: Mapped[list | None] = mapped_column(ARRAY(Float), nullable=True)
    normalized_tokens: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    metadata_extra: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    lmm_model_version: Mapped[str | None] = mapped_column(String(100), nullable=True)
    lmm_processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lmm_raw_response: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    human_review_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    human_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    human_reviewer_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    source: Mapped["RecallSource"] = relationship("RecallSource", back_populates="recall_records")
    raw_document: Mapped["RawRecallDocument | None"] = relationship(
        "RawRecallDocument", back_populates="recall_record"
    )
    country: Mapped["Country"] = relationship("Country")
    matching_results: Mapped[list["MatchingResult"]] = relationship(
        "MatchingResult", back_populates="recall_record", lazy="noload"
    )
    images_relations: Mapped[list["RecallImage"]] = relationship(
        "RecallImage", back_populates="recall_record", lazy="selectin", cascade="all, delete-orphan"
    )


class RecallImage(BaseModel):
    """Images associated with recall records."""

    __tablename__ = "recall_images"
    __table_args__ = (
        Index("ix_recall_images_recall_record_id", "recall_record_id"),
    )

    recall_record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recall_records.id", ondelete="CASCADE"),
        nullable=False,
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    alt_text: Mapped[str | None] = mapped_column(String(500), nullable=True)
    s3_key: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)

    recall_record: Mapped["RecallRecord"] = relationship("RecallRecord", back_populates="images_relations")
