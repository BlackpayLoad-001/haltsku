"""
Unit tests for the LLM normalization pipeline.
"""

from __future__ import annotations

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.services.normalization.llm_pipeline import NormalizationPipeline


class TestValidation:
    def setup_method(self):
        self.pipeline = NormalizationPipeline()

    def test_clean_string_normal(self):
        assert self.pipeline._clean_string("  Hello World  ") == "Hello World"

    def test_clean_string_null_values(self):
        assert self.pipeline._clean_string("null") is None
        assert self.pipeline._clean_string("none") is None
        assert self.pipeline._clean_string("N/A") is None
        assert self.pipeline._clean_string("") is None
        assert self.pipeline._clean_string(None) is None

    def test_clean_list_normal(self):
        assert self.pipeline._clean_list(["a", "b", "c"]) == ["a", "b", "c"]

    def test_clean_list_with_none(self):
        assert self.pipeline._clean_list([None, "a", "", "b"]) == ["a", "b"]

    def test_clean_list_none_input(self):
        assert self.pipeline._clean_list(None) == []

    def test_clean_identifiers_upc(self):
        result = self.pipeline._clean_identifiers(["012345678901"], 12)
        assert result == ["012345678901"]

    def test_clean_identifiers_short_rejected(self):
        result = self.pipeline._clean_identifiers(["123"], 12)
        assert result == []

    def test_validate_risk_level_valid(self):
        assert self.pipeline._validate_risk_level("high") == "high"
        assert self.pipeline._validate_risk_level("CRITICAL") == "critical"

    def test_validate_risk_level_invalid(self):
        assert self.pipeline._validate_risk_level("invalid") == "medium"
        assert self.pipeline._validate_risk_level(None) == "medium"

    def test_validate_country_code(self):
        assert self.pipeline._validate_country_code("us") == "US"
        assert self.pipeline._validate_country_code("DE") == "DE"

    def test_validate_language_code(self):
        assert self.pipeline._validate_language_code("EN") == "en"
        assert self.pipeline._validate_language_code("fr") == "fr"


class TestFallbackExtraction:
    def setup_method(self):
        self.pipeline = NormalizationPipeline()

    def test_extracts_upc_codes(self):
        text = "Product with UPC 012345678901 and another 123456789012"
        result = self.pipeline._fallback_extraction(text)
        assert "012345678901" in result["upc_codes"]
        assert "123456789012" in result["upc_codes"]

    def test_extracts_gtin_codes(self):
        text = "Product GTIN: 01234567890123"
        result = self.pipeline._fallback_extraction(text)
        assert "01234567890123" in result["gtin_codes"]

    def test_extracts_model_numbers(self):
        text = "Model: ABC-123 or model# XYZ789"
        result = self.pipeline._fallback_extraction(text)
        assert len(result["model_numbers"]) > 0

    def test_low_confidence_flagged(self):
        text = "Some random text without identifiers"
        result = self.pipeline._fallback_extraction(text)
        assert result["confidence_score"] == 0.2
        assert result["needs_human_review"] is True


class TestValidateExtraction:
    def setup_method(self):
        self.pipeline = NormalizationPipeline()

    def test_validates_complete_data(self):
        data = {
            "brand": "Test Brand",
            "manufacturer": "Test Mfr",
            "product_name": "Test Product",
            "category": "Electronics",
            "model_numbers": ["M1", "M2"],
            "serial_numbers": [],
            "upc_codes": ["012345678901"],
            "gtin_codes": [],
            "ean_codes": [],
            "asin_codes": [],
            "sku_codes": [],
            "hazard": "Fire risk",
            "risk_level": "high",
            "recall_number": "CPSC-2024-001",
            "recall_date": "2024-01-15",
            "corrective_action": "Stop use immediately",
            "images": ["https://example.com/img.jpg"],
            "country": "US",
            "language": "en",
            "translated_title": None,
            "translated_description": None,
            "product_aliases": [],
            "confidence_score": 0.95,
            "field_confidences": {},
            "needs_human_review": False,
        }
        result = self.pipeline._validate_extraction(data)
        assert result["brand"] == "Test Brand"
        assert result["risk_level"] == "high"
        assert result["upc_codes"] == ["012345678901"]
        assert result["confidence_score"] == 0.95

    def test_strips_invalid_images(self):
        data = {
            "images": ["https://valid.com/img.jpg", "not-a-url", ""],
            "confidence_score": 0.5,
        }
        result = self.pipeline._validate_extraction(data)
        assert len(result["images"]) == 1
        assert result["images"][0] == "https://valid.com/img.jpg"


class TestBuildEmbeddingText:
    def setup_method(self):
        self.pipeline = NormalizationPipeline()

    def test_builds_text_from_data(self):
        data = {
            "brand": "Acme",
            "manufacturer": "Acme Corp",
            "product_name": "Widget",
            "category": "Toys",
            "hazard": "Choking",
            "model_numbers": ["W1", "W2"],
            "upc_codes": ["123456789012"],
            "gtin_codes": [],
        }
        result = self.pipeline._build_embedding_text(data)
        assert "Acme" in result
        assert "Widget" in result
        assert "Choking" in result
        assert "W1" in result

    def test_handles_none_values(self):
        data = {}
        result = self.pipeline._build_embedding_text(data)
        assert "unknown" in result


class TestNormalizeTokens:
    def setup_method(self):
        self.pipeline = NormalizationPipeline()

    def test_builds_tokens_from_data(self):
        data = {
            "brand": "Acme Corp",
            "manufacturer": "Acme",
            "product_name": "Red Widget",
            "category": "Toys",
            "hazard": None,
            "model_numbers": ["M1", "M2"],
            "upc_codes": ["123456789012"],
            "gtin_codes": [],
        }
        result = self.pipeline._build_normalized_tokens(data)
        assert "acme" in result
        assert "corp" in result
        assert "widget" in result
        assert "m1" in result
        assert "123456789012" in result
