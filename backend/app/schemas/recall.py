"""
Recall record schemas.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class RecallRecordCreate(BaseModel):
    """Recall record creation request."""

    source_id: UUID
    recall_number: str
    title: str = Field(..., max_length=1000)
    description: str
    brand: str | None = None
    manufacturer: str | None = None
    product_name: str | None = None
    hazard: str | None = None
    risk_level: str = "medium"
    category: str | None = None
    model_numbers: list[str] = []
    serial_numbers: list[str] = []
    upc_codes: list[str] = []
    gtin_codes: list[str] = []
    ean_codes: list[str] = []
    asin_codes: list[str] = []
    sku_codes: list[str] = []
    recalled_at: str | None = None
    source_url: str | None = None
    images: list[dict] = []
    corrective_action: str | None = None
    country_id: UUID
    language: str = "en"
    confidence_score: float = 1.0


class RecallRecordUpdate(BaseModel):
    """Recall record update request."""

    title: str | None = Field(default=None, max_length=1000)
    description: str | None = None
    brand: str | None = None
    manufacturer: str | None = None
    product_name: str | None = None
    hazard: str | None = None
    risk_level: str | None = None
    is_active: bool | None = None
    confidence_score: float | None = None


class RecallRecordResponse(BaseModel):
    """Recall record response model."""

    id: UUID
    source_id: UUID
    recall_number: str
    title: str
    description: str
    brand: str | None = None
    manufacturer: str | None = None
    product_name: str | None = None
    hazard: str | None = None
    risk_level: str
    category: str | None = None
    model_numbers: list[str]
    upc_codes: list[str]
    gtin_codes: list[str]
    ean_codes: list[str]
    asin_codes: list[str]
    sku_codes: list[str]
    recalled_at: str | None = None
    source_url: str | None = None
    images: list[dict]
    corrective_action: str | None = None
    country_id: UUID
    is_active: bool
    confidence_score: float
    language: str
    created_at: str

    model_config = {"from_attributes": True}
