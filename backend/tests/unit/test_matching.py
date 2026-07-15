"""
Unit tests for the matching engine.
"""

from __future__ import annotations

import pytest

from backend.app.services.matching.engine import (
    MatchingEngine,
    normalize_identifier,
    normalize_text,
    extract_tokens,
)


class TestNormalizeIdentifier:
    def test_removes_special_characters(self):
        assert normalize_identifier("0-1234-5678-9") == "0123456789"

    def test_uppercases(self):
        assert normalize_identifier("abc123") == "ABC123"

    def test_preserves_alphanumeric(self):
        assert normalize_identifier("ABC123XYZ") == "ABC123XYZ"

    def test_empty_string(self):
        assert normalize_identifier("") == ""


class TestNormalizeText:
    def test_lowercases(self):
        assert normalize_text("Hello World") == "hello world"

    def test_removes_special_characters(self):
        assert normalize_text("Product #123 (Recalled)!") == "product 123 recalled"

    def test_collapses_whitespace(self):
        assert normalize_text("  too   many   spaces  ") == "too many spaces"

    def test_strips_whitespace(self):
        assert normalize_text("  trimmed  ") == "trimmed"


class TestExtractTokens:
    def test_excludes_stop_words(self):
        tokens = extract_tokens("The quick brown fox")
        assert "the" not in tokens
        assert "quick" in tokens
        assert "brown" in tokens
        assert "fox" in tokens

    def test_filters_short_tokens(self):
        tokens = extract_tokens("a ab abc")
        assert "a" not in tokens
        assert "ab" not in tokens
        assert "abc" in tokens

    def test_returns_set(self):
        tokens = extract_tokens("hello world hello")
        assert isinstance(tokens, set)


class TestMatchingEngine:
    def setup_method(self):
        self.engine = MatchingEngine()

    def test_exact_identifier_match(self):
        product = {
            "id": "p1",
            "store_id": "s1",
            "title": "Widget",
            "upc": "012345678901",
        }
        recall = {
            "id": "r1",
            "title": "Recalled Widget",
            "upc_codes": ["012345678901"],
        }

        score = self.engine._compute_score(product, recall)
        assert score.identifier_score == 1.0
        assert score.matching_stage == "exact_identifier"

    def test_no_identifier_match(self):
        product = {
            "id": "p1",
            "store_id": "s1",
            "title": "Completely Different Product",
            "upc": "999999999999",
        }
        recall = {
            "id": "r1",
            "title": "Recalled Widget",
            "upc_codes": ["012345678901"],
        }

        score = self.engine._compute_score(product, recall)
        assert score.identifier_score == 0.0

    def test_fuzzy_text_match(self):
        product = {
            "id": "p1",
            "store_id": "s1",
            "title": "Safety Recall Widget",
        }
        recall = {
            "id": "r1",
            "title": "Safety Recall - Widget",
        }

        score = self.engine._compute_score(product, recall)
        assert score.fuzzy_text_score > 0.7

    def test_manufacturer_match(self):
        product = {
            "id": "p1",
            "store_id": "s1",
            "title": "Widget",
            "vendor": "Acme Corp",
        }
        recall = {
            "id": "r1",
            "title": "Recalled Widget",
            "manufacturer": "Acme Corp",
        }

        score = self.engine._compute_score(product, recall)
        assert score.manufacturer_score == 1.0

    def test_weighted_total_calculation(self):
        product = {
            "id": "p1",
            "store_id": "s1",
            "title": "Widget",
            "upc": "012345678901",
            "vendor": "Acme Corp",
        }
        recall = {
            "id": "r1",
            "title": "Recalled Widget",
            "upc_codes": ["012345678901"],
            "manufacturer": "Acme Corp",
        }

        score = self.engine._compute_score(product, recall)
        assert score.weighted_total > 0.5
        assert score.matched_identifiers.get("upc") is not None

    @pytest.mark.asyncio
    async def test_match_product_returns_matches_above_threshold(self):
        product = {
            "id": "p1",
            "store_id": "s1",
            "title": "Widget",
            "upc": "012345678901",
        }
        recalls = [
            {
                "id": "r1",
                "title": "Recalled Widget",
                "upc_codes": ["012345678901"],
            },
            {
                "id": "r2",
                "title": "Something Else",
                "upc_codes": ["999999999999"],
            },
        ]

        matches = await self.engine.match_product(product, recalls)
        assert len(matches) == 1
        assert matches[0]["recall_record_id"] == "r1"
        assert matches[0]["confidence_score"] == 1.0
