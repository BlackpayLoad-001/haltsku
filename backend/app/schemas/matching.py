"""
Matching and merchant action schemas.
"""

from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class CheckRecallRequest(BaseModel):
    """Request to check a product against recalls."""

    product_id: UUID | None = None
    product_title: str | None = None
    product_vendor: str | None = None
    product_gtin: str | None = None
    product_upc: str | None = None
    product_ean: str | None = None
    product_asin: str | None = None
    product_sku: str | None = None
    product_model: str | None = None
    store_id: UUID


class CheckRecallResponse(BaseModel):
    """Recall check result."""

    product_id: UUID | None = None
    matches_found: int
    matches: list["MatchingResultResponse"]
    checked_at: str


class MatchingResultResponse(BaseModel):
    """Matching result response."""

    id: UUID
    product_id: UUID
    recall_record_id: UUID
    store_id: UUID
    confidence_score: float
    matching_stage: str
    status: str
    match_details: dict
    matched_identifiers: dict
    score_breakdown: dict
    matched_at: str
    recall_title: str | None = None
    recall_number: str | None = None
    risk_level: str | None = None

    model_config = {"from_attributes": True}


class MerchantActionCreate(BaseModel):
    """Merchant action request."""

    action_type: str = Field(
        ...,
        description="Action type: tag_product, hide_product, archive_product, dismiss, mark_false_positive",
    )
    notes: str | None = None


class MerchantActionResponse(BaseModel):
    """Merchant action response."""

    id: UUID
    matching_result_id: UUID
    action_type: str
    action_details: dict
    is_success: bool
    error_message: str | None = None
    performed_at: str

    model_config = {"from_attributes": True}


class RecallSearchRequest(BaseModel):
    """Recall search request."""

    query: str = Field(..., min_length=1, max_length=500)
    country: str | None = None
    risk_level: str | None = None
    category: str | None = None
    brand: str | None = None
    manufacturer: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=200)
