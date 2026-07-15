"""
Authentication schemas.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from backend.app.schemas.user import UserResponse


class RegisterRequest(BaseModel):
    """User registration request."""

    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=255)
    organization_name: str = Field(..., min_length=1, max_length=255)


class LoginRequest(BaseModel):
    """User login request."""

    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    """Token refresh request."""

    refresh_token: str


class TokenResponse(BaseModel):
    """Token pair response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class LoginResponse(BaseModel):
    """Login success response."""

    user: UserResponse
    tokens: TokenResponse


class ApiKeyCreate(BaseModel):
    """API key creation request."""

    name: str = Field(..., min_length=1, max_length=255)
    permissions: list[str] = Field(default=["read"])
    expires_in_days: int | None = Field(default=None, ge=1, le=365)


class ApiKeyResponse(BaseModel):
    """API key response (only shown on creation)."""

    id: UUID
    name: str
    key_prefix: str
    key_secret: str | None = None
    permissions: list[str]
    expires_at: str | None = None
    is_active: bool

    model_config = {"from_attributes": True}
