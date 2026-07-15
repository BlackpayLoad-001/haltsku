"""
User schemas.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    """User creation request."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=255)
    role: str = Field(default="member")


class UserUpdate(BaseModel):
    """User update request."""

    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    role: str | None = None
    is_active: bool | None = None
    preferences: dict | None = None


class UserResponse(BaseModel):
    """User response model."""

    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    organization_id: UUID
    created_at: str

    model_config = {"from_attributes": True}
