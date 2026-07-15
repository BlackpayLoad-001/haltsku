"""
Matching result models and merchant action tracking.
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
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import BaseModel


class MatchingResult(BaseModel):
    """Result of matching a product against recall records."""

    __tablename__ = "matching_results"
    __table_args__ = (
        Index("ix_matching_results_product_id", "product_id"),
        Index("ix_matching_results_recall_record_id", "recall_record_id"),
        Index("ix_matching_results_store_id", "store_id"),
        Index("ix_matching_results_status", "status"),
        Index("ix_matching_results_confidence", "confidence_score"),
        Index("ix_matching_results_stage", "matching_stage"),
        Index("ix_matching_results_matched_at", "matched_at"),
        Index(
            "ix_matching_results_product_recall_unique",
            "product_id",
            "recall_record_id",
            unique=True,
        ),
    )

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
    )
    recall_record_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("recall_records.id", ondelete="CASCADE"),
        nullable=False,
    )
    store_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="CASCADE"),
        nullable=False,
    )

    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    matching_stage: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False, index=True)
    match_details: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    matched_identifiers: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    score_breakdown: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    matched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_false_positive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    false_positive_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    notification_sent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notification_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    product: Mapped["Product"] = relationship("Product", back_populates="matching_results")
    recall_record: Mapped["RecallRecord"] = relationship("RecallRecord", back_populates="matching_results")
    store: Mapped["Store"] = relationship("Store", back_populates="matching_results")
    merchant_actions: Mapped[list["MerchantAction"]] = relationship(
        "MerchantAction", back_populates="matching_result", lazy="selectin", cascade="all, delete-orphan"
    )


class MerchantAction(BaseModel):
    """Actions taken by merchants on matching results."""

    __tablename__ = "merchant_actions"
    __table_args__ = (
        Index("ix_merchant_actions_matching_result_id", "matching_result_id"),
        Index("ix_merchant_actions_store_id", "store_id"),
        Index("ix_merchant_actions_action_type", "action_type"),
    )

    matching_result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("matching_results.id", ondelete="CASCADE"),
        nullable=False,
    )
    store_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="CASCADE"),
        nullable=False,
    )
    action_type: Mapped[str] = mapped_column(String(50), nullable=False)
    action_details: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    performed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_success: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    rollback_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rollback_data: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    matching_result: Mapped["MatchingResult"] = relationship(
        "MatchingResult", back_populates="merchant_actions"
    )


class Alert(BaseModel):
    """Alerts sent to merchants."""

    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_store_id", "store_id"),
        Index("ix_alerts_alert_type", "alert_type"),
        Index("ix_alerts_is_read", "is_read"),
        Index("ix_alerts_created_at", "created_at"),
    )

    store_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="CASCADE"),
        nullable=False,
    )
    alert_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(50), default="info", nullable=False)
    data: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_dismissed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dismissed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    action_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)

    store: Mapped["Store"] = relationship("Store", back_populates="alerts")


class AuditLog(BaseModel):
    """Immutable audit trail for all significant actions."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_organization_id", "organization_id"),
        Index("ix_audit_logs_user_id", "user_id"),
        Index("ix_audit_logs_entity_type", "entity_type"),
        Index("ix_audit_logs_entity_id", "entity_id"),
        Index("ix_audit_logs_action", "action"),
        Index("ix_audit_logs_created_at", "created_at"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    old_values: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    new_values: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    metadata_extra: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
