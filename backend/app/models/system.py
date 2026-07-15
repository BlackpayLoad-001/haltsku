"""
Notification, Webhook, and system models.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import BaseModel


class Notification(BaseModel):
    """Notification records for delivery tracking."""

    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_organization_id", "organization_id"),
        Index("ix_notifications_user_id", "user_id"),
        Index("ix_notifications_channel", "channel"),
        Index("ix_notifications_status", "status"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True, index=True)
    channel: Mapped[str] = mapped_column(String(50), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    opened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    clicked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    metadata_extra: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class WebhookLog(BaseModel):
    """Logs for incoming and outgoing webhooks."""

    __tablename__ = "webhook_logs"
    __table_args__ = (
        Index("ix_webhook_logs_store_id", "store_id"),
        Index("ix_webhook_logs_topic", "topic"),
        Index("ix_webhook_logs_direction", "direction"),
        Index("ix_webhook_logs_status_code", "status_code"),
        Index("ix_webhook_logs_created_at", "created_at"),
    )

    store_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("stores.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    direction: Mapped[str] = mapped_column(String(20), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    headers: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    processing_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_success: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    hmac_valid: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    store: Mapped["Store | None"] = relationship("Store", back_populates="webhook_logs")


class ApiUsageLog(BaseModel):
    """API usage tracking per organization."""

    __tablename__ = "api_usage_logs"
    __table_args__ = (
        Index("ix_api_usage_logs_organization_id", "organization_id"),
        Index("ix_api_usage_logs_endpoint", "endpoint"),
        Index("ix_api_usage_logs_created_at", "created_at"),
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    endpoint: Mapped[str] = mapped_column(String(500), nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    request_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    api_key_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class RateLimit(BaseModel):
    """Rate limit tracking."""

    __tablename__ = "rate_limits"
    __table_args__ = (
        Index("ix_rate_limits_identifier", "identifier"),
        Index("ix_rate_limits_window_start", "window_start"),
        Index("ix_rate_limits_identifier_window", "identifier", "window_start"),
    )

    identifier: Mapped[str] = mapped_column(String(255), nullable=False)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    request_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    limit: Mapped[int] = mapped_column(Integer, nullable=False)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    blocked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FeatureFlag(BaseModel):
    """Feature flags for gradual rollouts."""

    __tablename__ = "feature_flags"
    __table_args__ = (
        Index("ix_feature_flags_key", "key", unique=True),
    )

    key: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rollout_percentage: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    allowed_organizations: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    metadata_extra: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)


class SystemConfig(BaseModel):
    """System configuration key-value store."""

    __tablename__ = "system_config"
    __table_args__ = (
        Index("ix_system_config_key", "key", unique=True),
    )

    key: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[dict] = mapped_column(JSONB, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)


class JobMetadata(BaseModel):
    """Background job tracking and metadata."""

    __tablename__ = "job_metadata"
    __table_args__ = (
        Index("ix_job_metadata_task_id", "task_id", unique=True),
        Index("ix_job_metadata_job_type", "job_type"),
        Index("ix_job_metadata_status", "status"),
        Index("ix_job_metadata_organization_id", "organization_id"),
    )

    task_id: Mapped[str] = mapped_column(String(255), nullable=False)
    job_type: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=3600, nullable=False)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    metadata_extra: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
