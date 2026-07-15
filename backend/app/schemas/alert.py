"""
Alert schemas.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel


class AlertCreate(BaseModel):
    """Alert creation request."""

    store_id: UUID
    alert_type: str
    title: str
    message: str
    severity: str = "info"
    data: dict = {}
    action_url: str | None = None


class AlertResponse(BaseModel):
    """Alert response model."""

    id: UUID
    store_id: UUID
    alert_type: str
    title: str
    message: str
    severity: str
    data: dict
    is_read: bool
    action_url: str | None = None
    created_at: str

    model_config = {"from_attributes": True}
