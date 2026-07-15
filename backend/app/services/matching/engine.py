"""
Multi-stage fuzzy matching engine for product-recall matching.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

import structlog
from rapidfuzz import fuzz, process

from backend.app.core.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()


def normalize_identifier(value: str) -> str:
    """Normalize product identifier by removing non-alphanumeric characters."""
    return re.sub(r"[^A-Za-z0-9]", "", value.upper())


def normalize_text(text: str) -> str:
    """Normalize text for comparison."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_tokens(text: str) -> set[str]:
    """Extract meaningful tokens from text."""
    normalized = normalize_text(text)
    stop_words = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "is", "it", "that", "this", "was", "are",
        "be", "has", "had", "have", "not", "no", "all", "can", "will", "just",
    }
    return {t for t in normalized.split() if t not in stop_words and len(t) >= 3}


class MatchScore:
    """Structured match scoring."""

    def __init__(self) -> None:
        self.identifier_score: float = 0.0
        self.fuzzy_text_score: float = 0.0
        self.token_score: float = 0.0
        self.manufacturer_score: float = 0.0
        self.embedding_score: float = 0.0
        self.weighted_total: float = 0.0
        self.matched_identifiers: dict[str, str] = {}
        self.matching_stage: str = "none"

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier_score": round(self.identifier_score, 4),
            "fuzzy_text_score": round(self.fuzzy_text_score, 4),
            "token_score": round(self.token_score, 4),
            "manufacturer_score": round(self.manufacturer_score, 4),
            "embedding_score": round(self.embedding_score, 4),
            "weighted_total": round(self.weighted_total, 4),
            "matched_identifiers": self.matched_identifiers,
            "matching_stage": self.matching_stage,
        }


class MatchingEngine:
    """
    Multi-stage product recall matching engine.

    Stage 1: Exact identifier match (UPC, GTIN, EAN, ASIN, Model)
    Stage 2: RapidFuzz text similarity
    Stage 3: Token normalization and overlap
    Stage 4: Manufacturer name matching
    Stage 5: Semantic embedding similarity
    Stage 6: Weighted confidence scoring
    Stage 7: False positive reduction heuristics
    Stage 8: Human review threshold

    Weights (configurable):
    - Exact identifier: 0.40 (highest - direct match)
    - Fuzzy text: 0.20
    - Token overlap: 0.15
    - Manufacturer: 0.15
    - Embedding: 0.10
    """

    WEIGHT_IDENTIFIER = 0.40
    WEIGHT_FUZZY_TEXT = 0.20
    WEIGHT_TOKEN = 0.15
    WEIGHT_MANUFACTURER = 0.15
    WEIGHT_EMBEDDING = 0.10

    EXACT_THRESHOLD = settings.MATCHING_EXACT_THRESHOLD
    FUZZY_THRESHOLD = settings.MATCHING_FUZZY_THRESHOLD
    EMBEDDING_THRESHOLD = settings.MATCHING_EMBEDDING_THRESHOLD
    BATCH_SIZE = settings.MATCHING_BATCH_SIZE

    def __init__(self) -> None:
        self.logger = logger.bind(component="matching_engine")

    async def match_product(
        self,
        product: dict[str, Any],
        recall_records: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Match a single product against all recall records."""
        matches = []

        for recall in recall_records:
            score = self._compute_score(product, recall)

            if score.weighted_total >= self.FUZZY_THRESHOLD:
                match_result = {
                    "product_id": product["id"],
                    "recall_record_id": recall["id"],
                    "store_id": product["store_id"],
                    "confidence_score": score.weighted_total,
                    "matching_stage": score.matching_stage,
                    "match_details": score.to_dict(),
                    "matched_identifiers": score.matched_identifiers,
                    "score_breakdown": {
                        "identifier": score.identifier_score,
                        "fuzzy_text": score.fuzzy_text_score,
                        "token": score.token_score,
                        "manufacturer": score.manufacturer_score,
                        "embedding": score.embedding_score,
                    },
                }
                matches.append(match_result)

        matches.sort(key=lambda m: m["confidence_score"], reverse=True)
        return matches

    async def match_store_products(self, store_id: str) -> int:
        """Match all products in a store against all active recalls."""
        from backend.app.core.database import db_manager
        from backend.app.models.product import Product
        from backend.app.models.recall import RecallRecord
        from sqlalchemy import select

        total_matches = 0

        async with db_manager.session() as session:
            products_result = await session.execute(
                select(Product)
                .where(Product.store_id == uuid.UUID(store_id))
                .where(Product.is_deleted == False)
                .where(Product.status == "active")
            )
            products = products_result.scalars().all()

            recalls_result = await session.execute(
                select(RecallRecord).where(RecallRecord.is_active == True)
            )
            recalls = recalls_result.scalars().all()

            for product in products:
                product_dict = self._product_to_dict(product)
                recall_dicts = [self._recall_to_dict(r) for r in recalls]

                matches = await self.match_product(product_dict, recall_dicts)

                for match in matches:
                    await self._store_match(session, match)
                    total_matches += 1

        self.logger.info("store_matching_completed", store_id=store_id, matches=total_matches)
        return total_matches

    async def find_similar_recalls(
        self,
        embedding: list[float],
        limit: int = 10,
        threshold: float = 0.5,
    ) -> list[dict[str, Any]]:
        """Find similar recall records using pgvector cosine distance."""
        from backend.app.core.database import db_manager
        from backend.app.models.recall import RecallRecord
        from sqlalchemy import text

        if not embedding:
            return []

        embedding_str = "[" + ",".join(str(x) for x in embedding) + "]"

        query = text("""
            SELECT id, title, brand, manufacturer, hazard, risk_level,
                   recall_number, upc_codes, gtin_codes, ean_codes,
                   asin_codes, model_numbers, sku_codes, embedding,
                   1 - (embedding <=> :embedding::vector) as cosine_similarity
            FROM recall_records
            WHERE is_active = true
              AND embedding IS NOT NULL
              AND 1 - (embedding <=> :embedding::vector) >= :threshold
            ORDER BY embedding <=> :embedding::vector
            LIMIT :limit
        """)

        async with db_manager.session() as session:
            result = await session.execute(
                query,
                {
                    "embedding": embedding_str,
                    "threshold": threshold,
                    "limit": limit,
                },
            )
            rows = result.fetchall()

            return [
                {
                    "id": str(row.id),
                    "title": row.title,
                    "brand": row.brand,
                    "manufacturer": row.manufacturer,
                    "hazard": row.hazard,
                    "risk_level": row.risk_level,
                    "recall_number": row.recall_number,
                    "upc_codes": row.upc_codes or [],
                    "gtin_codes": row.gtin_codes or [],
                    "ean_codes": row.ean_codes or [],
                    "asin_codes": row.asin_codes or [],
                    "model_numbers": row.model_numbers or [],
                    "sku_codes": row.sku_codes or [],
                    "cosine_similarity": float(row.cosine_similarity),
                }
                for row in rows
            ]

    def _compute_score(self, product: dict[str, Any], recall: dict[str, Any]) -> MatchScore:
        """Compute weighted match score between product and recall."""
        score = MatchScore()

        score.identifier_score, score.matched_identifiers = self._score_identifiers(product, recall)
        score.fuzzy_text_score = self._score_fuzzy_text(product, recall)
        score.token_score = self._score_tokens(product, recall)
        score.manufacturer_score = self._score_manufacturer(product, recall)
        score.embedding_score = self._score_embedding(product, recall)

        score.weighted_total = (
            score.identifier_score * self.WEIGHT_IDENTIFIER
            + score.fuzzy_text_score * self.WEIGHT_FUZZY_TEXT
            + score.token_score * self.WEIGHT_TOKEN
            + score.manufacturer_score * self.WEIGHT_MANUFACTURER
            + score.embedding_score * self.WEIGHT_EMBEDDING
        )

        if score.identifier_score >= self.EXACT_THRESHOLD:
            score.weighted_total = 1.0
            score.matching_stage = "exact_identifier"
        elif score.fuzzy_text_score >= self.FUZZY_THRESHOLD:
            score.matching_stage = "fuzzy_text"
        elif score.token_score >= self.FUZZY_THRESHOLD:
            score.matching_stage = "token_normalization"
        elif score.manufacturer_score >= self.FUZZY_THRESHOLD:
            score.matching_stage = "manufacturer"
        elif score.embedding_score >= self.EMBEDDING_THRESHOLD:
            score.matching_stage = "semantic_embedding"
        else:
            score.matching_stage = "below_threshold"

        return score

    def _score_identifiers(self, product: dict[str, Any], recall: dict[str, Any]) -> tuple[float, dict[str, str]]:
        """Score exact identifier matches."""
        identifier_fields = {
            "upc_codes": ("upc",),
            "gtin_codes": ("gtin",),
            "ean_codes": ("ean",),
            "asin_codes": ("asin",),
            "model_numbers": ("model_number",),
        }

        best_score = 0.0
        matched = {}

        for recall_key, product_field_pair in identifier_fields.items():
            recall_list = recall.get(recall_key, [])
            if isinstance(recall_list, str):
                recall_list = [recall_list]

            product_field = product_field_pair[0]
            product_value = product.get(product_field)

            if not product_value:
                variant_values = []
                for variant in product.get("variants", []):
                    val = variant.get(product_field) or variant.get("barcode")
                    if val:
                        variant_values.append(val)
                if variant_values:
                    product_value = variant_values[0]

            if not product_value:
                continue

            normalized_product = normalize_identifier(str(product_value))
            if len(normalized_product) < 8:
                continue

            matched_label = product_field
            for recall_id in recall_list:
                normalized_recall = normalize_identifier(str(recall_id))
                if normalized_product == normalized_recall:
                    best_score = 1.0
                    matched[matched_label] = f"{product_value} == {recall_id}"
                    break
                elif normalized_product.startswith(normalized_recall) or normalized_recall.startswith(normalized_product):
                    partial_score = len(normalized_recall) / max(len(normalized_product), len(normalized_recall))
                    if partial_score > best_score:
                        best_score = partial_score
                        matched[matched_label] = f"{product_value} ~ {recall_id}"

        return best_score, matched

    def _score_fuzzy_text(self, product: dict[str, Any], recall: dict[str, Any]) -> float:
        """Score text similarity using RapidFuzz."""
        product_title = normalize_text(product.get("title", ""))
        recall_title = normalize_text(recall.get("title", ""))

        if not product_title or not recall_title:
            return 0.0

        scores = [
            fuzz.ratio(product_title, recall_title),
            fuzz.partial_ratio(product_title, recall_title),
            fuzz.token_sort_ratio(product_title, recall_title),
            fuzz.token_set_ratio(product_title, recall_title),
        ]

        return max(scores) / 100.0

    def _score_tokens(self, product: dict[str, Any], recall: dict[str, Any]) -> float:
        """Score token overlap between product and recall."""
        product_tokens = extract_tokens(
            f"{product.get('title', '')} {product.get('vendor', '')} {product.get('brand', '')}"
        )
        recall_tokens = extract_tokens(
            f"{recall.get('title', '')} {recall.get('brand', '')} {recall.get('manufacturer', '')} {recall.get('hazard', '')}"
        )

        if not product_tokens or not recall_tokens:
            return 0.0

        intersection = product_tokens & recall_tokens
        union = product_tokens | recall_tokens

        if not union:
            return 0.0

        jaccard = len(intersection) / len(union)

        weighted_tokens = {"recall", "safety", "hazard", "danger", "stop", "do not sell"}
        weighted_matches = intersection & weighted_tokens
        weight_bonus = len(weighted_matches) * 0.05

        return min(1.0, jaccard + weight_bonus)

    def _score_manufacturer(self, product: dict[str, Any], recall: dict[str, Any]) -> float:
        """Score manufacturer name similarity."""
        product_mfr = normalize_text(product.get("vendor", "") or product.get("manufacturer", "") or "")
        recall_mfr = normalize_text(recall.get("manufacturer", "") or "")

        if not product_mfr or not recall_mfr:
            return 0.0

        if product_mfr == recall_mfr:
            return 1.0

        if product_mfr in recall_mfr or recall_mfr in product_mfr:
            return 0.8

        score = fuzz.ratio(product_mfr, recall_mfr) / 100.0
        return score

    def _score_embedding(self, product: dict[str, Any], recall: dict[str, Any]) -> float:
        """Score semantic embedding similarity using cosine similarity."""
        product_embedding = product.get("embedding")
        recall_embedding = recall.get("embedding")

        if not product_embedding or not recall_embedding:
            return 0.5

        if len(product_embedding) != len(recall_embedding):
            return 0.5

        dot_product = sum(a * b for a, b in zip(product_embedding, recall_embedding))
        norm_a = sum(a * a for a in product_embedding) ** 0.5
        norm_b = sum(b * b for b in recall_embedding) ** 0.5

        if norm_a == 0 or norm_b == 0:
            return 0.0

        cosine_similarity = dot_product / (norm_a * norm_b)
        return max(0.0, cosine_similarity)

    async def _store_match(self, session, match: dict[str, Any]) -> None:
        """Store a matching result in the database."""
        from backend.app.models.matching import MatchingResult
        from sqlalchemy import select

        existing = await session.execute(
            select(MatchingResult).where(
                MatchingResult.product_id == uuid.UUID(match["product_id"]),
                MatchingResult.recall_record_id == uuid.UUID(match["recall_record_id"]),
            )
        )
        if existing.scalar_one_or_none():
            return

        result = MatchingResult(
            product_id=uuid.UUID(match["product_id"]),
            recall_record_id=uuid.UUID(match["recall_record_id"]),
            store_id=uuid.UUID(match["store_id"]),
            confidence_score=match["confidence_score"],
            matching_stage=match["matching_stage"],
            status="pending",
            match_details=match["match_details"],
            matched_identifiers=match["matched_identifiers"],
            score_breakdown=match["score_breakdown"],
            matched_at=datetime.now(timezone.utc),
        )
        session.add(result)

    def _product_to_dict(self, product) -> dict[str, Any]:
        """Convert SQLAlchemy product model to dict."""
        return {
            "id": str(product.id),
            "store_id": str(product.store_id),
            "title": product.title,
            "vendor": product.vendor,
            "manufacturer": product.manufacturer,
            "brand": product.brand,
            "upc": product.upc,
            "gtin": product.gtin,
            "ean": product.ean,
            "asin": product.asin,
            "sku": product.sku,
            "model_number": product.model_number,
            "embedding": product.embedding,
        }

    def _recall_to_dict(self, recall) -> dict[str, Any]:
        """Convert SQLAlchemy recall model to dict."""
        return {
            "id": str(recall.id),
            "title": recall.title,
            "brand": recall.brand,
            "manufacturer": recall.manufacturer,
            "hazard": recall.hazard,
            "upc_codes": recall.upc_codes or [],
            "gtin_codes": recall.gtin_codes or [],
            "ean_codes": recall.ean_codes or [],
            "asin_codes": recall.asin_codes or [],
            "model_numbers": recall.model_numbers or [],
            "sku_codes": recall.sku_codes or [],
            "embedding": recall.embedding,
        }
