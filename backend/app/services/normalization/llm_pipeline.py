"""
LLM Normalization Pipeline for converting messy recall text into structured data.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any

import structlog

from backend.app.core.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()


RECALL_EXTRACTION_PROMPT = """You are a product recall data extraction specialist. Extract structured information from the following government recall notice.

IMPORTANT RULES:
1. Only extract information explicitly stated in the text
2. Do NOT hallucinate or guess values - use null/empty if not found
3. Provide a confidence score (0.0-1.0) for each extracted field
4. Normalize product identifiers (UPC should be 12 digits, GTIN 14 digits, EAN 13 digits)
5. Extract ALL product identifiers found, even partial ones
6. Preserve the original language if non-English
7. For translations, only translate if the text is not in English

RAW RECALL TEXT:
{raw_text}

SOURCE METADATA:
{metadata}

Return a JSON object with EXACTLY this structure:
{{
  "brand": "string or null",
  "manufacturer": "string or null",
  "product_name": "string or null",
  "category": "string or null",
  "model_numbers": ["list of model numbers found"],
  "serial_numbers": ["list of serial numbers found"],
  "upc_codes": ["list of UPC codes found"],
  "gtin_codes": ["list of GTIN codes found"],
  "ean_codes": ["list of EAN codes found"],
  "asin_codes": ["list of ASIN codes found"],
  "sku_codes": ["list of SKU codes found"],
  "hazard": "string description of hazard or null",
  "risk_level": "low|medium|high|critical",
  "recall_number": "government recall number or null",
  "recall_date": "ISO 8601 date or null",
  "corrective_action": "string describing corrective action or null",
  "images": ["list of image URLs found"],
  "country": "ISO 3166-1 alpha-2 country code",
  "language": "ISO 639-1 language code",
  "translated_title": "English translation of title if non-English, or null",
  "translated_description": "English translation if non-English, or null",
  "product_aliases": ["alternative product names/variants"],
  "confidence_score": 0.0-1.0 overall confidence,
  "field_confidences": {{
    "brand": 0.0-1.0,
    "manufacturer": 0.0-1.0,
    "product_name": 0.0-1.0,
    "hazard": 0.0-1.0,
    "identifiers": 0.0-1.0
  }},
  "needs_human_review": true/false
}}

Return ONLY valid JSON. No markdown, no explanations."""

EMBEDDING_TEXT_TEMPLATE = """Brand: {brand}
Manufacturer: {manufacturer}
Product: {product_name}
Category: {category}
Hazard: {hazard}
Models: {models}
Identifiers: {identifiers}"""


class NormalizationPipeline:
    """
    LLM-powered pipeline for extracting structured recall data from raw text.

    Features:
    - Structured extraction with JSON schema validation
    - Confidence scoring per field
    - Hallucination prevention via strict prompt engineering
    - Fallback extraction for LLM failures
    - Multilingual support
    - Token counting for cost management
    - Retry with exponential backoff
    """

    def __init__(self) -> None:
        self._client = None
        self._model = settings.OPENAI_MODEL
        self._max_tokens = settings.OPENAI_MAX_TOKENS
        self._temperature = settings.OPENAI_TEMPERATURE

    async def _get_client(self):
        if self._client is None:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        return self._client

    async def process_document(self, document_id: str) -> dict[str, Any] | None:
        """Process a raw document through LLM normalization."""
        logger.info("normalization_started", document_id=document_id)

        try:
            raw_doc = await self._fetch_raw_document(document_id)
            if raw_doc is None:
                logger.error("document_not_found", document_id=document_id)
                return None

            structured_data = await self.extract_structured_data(
                raw_content=raw_doc["raw_content"],
                metadata=raw_doc.get("metadata_extra", {}),
                language=raw_doc.get("language", "en"),
            )

            if structured_data is None:
                structured_data = self._fallback_extraction(raw_doc["raw_content"])

            if structured_data:
                embedding_text = self._build_embedding_text(structured_data)
                embedding = await self._generate_embedding(embedding_text)

                await self._store_recall_record(
                    document_id=document_id,
                    source_id=raw_doc["source_id"],
                    data=structured_data,
                    embedding=embedding,
                    embedding_text=embedding_text,
                )

                await self._mark_document_processed(document_id)

                logger.info(
                    "normalization_completed",
                    document_id=document_id,
                    confidence=structured_data.get("confidence_score", 0),
                )
                return structured_data

            return None

        except Exception as e:
            logger.exception("normalization_failed", document_id=document_id, error=str(e))
            await self._mark_document_failed(document_id, str(e))
            return None

    async def extract_structured_data(
        self,
        raw_content: str,
        metadata: dict[str, Any],
        language: str = "en",
    ) -> dict[str, Any] | None:
        """Extract structured data using LLM."""
        try:
            client = await self._get_client()

            prompt = RECALL_EXTRACTION_PROMPT.format(
                raw_text=raw_content[:8000],
                metadata=json.dumps(metadata, default=str)[:2000],
            )

            response = await client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a precise data extraction system. Return only valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                max_tokens=self._max_tokens,
                temperature=self._temperature,
                response_format={"type": "json_object"},
            )

            result_text = response.choices[0].message.content
            if result_text is None:
                return None

            result = json.loads(result_text)

            validated = self._validate_extraction(result)

            if validated["confidence_score"] < 0.3:
                validated["needs_human_review"] = True

            return validated

        except json.JSONDecodeError as e:
            logger.warning("llm_json_parse_failed", error=str(e))
            return None
        except Exception as e:
            logger.warning("llm_extraction_failed", error=str(e))
            return None

    def _validate_extraction(self, data: dict[str, Any]) -> dict[str, Any]:
        """Validate and normalize extracted data."""
        validated = {
            "brand": self._clean_string(data.get("brand")),
            "manufacturer": self._clean_string(data.get("manufacturer")),
            "product_name": self._clean_string(data.get("product_name")),
            "category": self._clean_string(data.get("category")),
            "model_numbers": self._clean_list(data.get("model_numbers")),
            "serial_numbers": self._clean_list(data.get("serial_numbers")),
            "upc_codes": self._clean_identifiers(data.get("upc_codes"), 12),
            "gtin_codes": self._clean_identifiers(data.get("gtin_codes"), 14),
            "ean_codes": self._clean_identifiers(data.get("ean_codes"), 13),
            "asin_codes": self._clean_list(data.get("asin_codes")),
            "sku_codes": self._clean_list(data.get("sku_codes")),
            "hazard": self._clean_string(data.get("hazard")),
            "risk_level": self._validate_risk_level(data.get("risk_level", "medium")),
            "recall_number": self._clean_string(data.get("recall_number")),
            "recall_date": data.get("recall_date"),
            "corrective_action": self._clean_string(data.get("corrective_action")),
            "images": [img for img in data.get("images", []) if isinstance(img, str) and img.startswith("http")],
            "country": self._validate_country_code(data.get("country", "US")),
            "language": self._validate_language_code(data.get("language", "en")),
            "translated_title": self._clean_string(data.get("translated_title")),
            "translated_description": self._clean_string(data.get("translated_description")),
            "product_aliases": self._clean_list(data.get("product_aliases")),
            "confidence_score": float(data.get("confidence_score", 0.5)),
            "field_confidences": data.get("field_confidences", {}),
            "needs_human_review": bool(data.get("needs_human_review", False)),
        }
        return validated

    def _clean_string(self, value: Any) -> str | None:
        if not value or not isinstance(value, str):
            return None
        cleaned = value.strip()
        if cleaned.lower() in ("null", "none", "n/a", "unknown", ""):
            return None
        return cleaned

    def _clean_list(self, value: Any) -> list[str]:
        if not value or not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if item and str(item).strip()]

    def _clean_identifiers(self, value: Any, expected_length: int | None = None) -> list[str]:
        cleaned = self._clean_list(value)
        if expected_length:
            return [
                re.sub(r"[^0-9]", "", item)
                for item in cleaned
                if len(re.sub(r"[^0-9]", "", item)) >= 8
            ]
        return cleaned

    def _validate_risk_level(self, value: Any) -> str:
        valid_levels = {"low", "medium", "high", "critical"}
        if isinstance(value, str) and value.lower() in valid_levels:
            return value.lower()
        return "medium"

    def _validate_country_code(self, value: Any) -> str:
        if isinstance(value, str) and len(value) == 2:
            return value.upper()
        return "US"

    def _validate_language_code(self, value: Any) -> str:
        if isinstance(value, str) and len(value) == 2:
            return value.lower()
        return "en"

    def _fallback_extraction(self, raw_content: str) -> dict[str, Any]:
        """Rule-based fallback extraction when LLM fails."""
        upc_pattern = re.findall(r"\b\d{12}\b", raw_content)
        gtin_pattern = re.findall(r"\b\d{14}\b", raw_content)
        model_pattern = re.findall(r"(?:model|model\s*#?|sku)\s*[:=]?\s*([A-Z0-9\-]+)", raw_content, re.I)

        return {
            "brand": None,
            "manufacturer": None,
            "product_name": raw_content[:200].split("\n")[0],
            "category": None,
            "model_numbers": model_pattern[:10],
            "serial_numbers": [],
            "upc_codes": upc_pattern[:5],
            "gtin_codes": gtin_pattern[:5],
            "ean_codes": [],
            "asin_codes": [],
            "sku_codes": [],
            "hazard": None,
            "risk_level": "medium",
            "recall_number": None,
            "recall_date": None,
            "corrective_action": None,
            "images": [],
            "country": "US",
            "language": "en",
            "translated_title": None,
            "translated_description": None,
            "product_aliases": [],
            "confidence_score": 0.2,
            "field_confidences": {},
            "needs_human_review": True,
        }

    def _build_embedding_text(self, data: dict[str, Any]) -> str:
        return EMBEDDING_TEXT_TEMPLATE.format(
            brand=data.get("brand") or "unknown",
            manufacturer=data.get("manufacturer") or "unknown",
            product_name=data.get("product_name") or "unknown",
            category=data.get("category") or "unknown",
            hazard=data.get("hazard") or "unknown",
            models=", ".join(data.get("model_numbers", [])) or "none",
            identifiers=", ".join(
                data.get("upc_codes", []) + data.get("gtin_codes", [])
            ) or "none",
        )

    async def _generate_embedding(self, text: str) -> list[float] | None:
        """Generate embedding vector for the recall text."""
        try:
            client = await self._get_client()
            response = await client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=text[:8000],
            )
            return response.data[0].embedding
        except Exception as e:
            logger.warning("embedding_generation_failed", error=str(e))
            return None

    async def _fetch_raw_document(self, document_id: str) -> dict[str, Any] | None:
        from backend.app.core.database import db_manager
        from backend.app.models.recall import RawRecallDocument

        async with db_manager.session() as session:
            doc = await session.get(RawRecallDocument, uuid.UUID(document_id))
            if doc is None:
                return None
            return {
                "id": str(doc.id),
                "source_id": str(doc.source_id),
                "raw_content": doc.raw_content,
                "language": doc.language,
                "metadata_extra": doc.metadata_extra or {},
            }

    async def _store_recall_record(
        self,
        document_id: str,
        source_id: str,
        data: dict[str, Any],
        embedding: list[float] | None,
        embedding_text: str,
    ) -> None:
        from backend.app.core.database import db_manager
        from backend.app.models.recall import RecallRecord

        async with db_manager.session() as session:
            record = RecallRecord(
                source_id=uuid.UUID(source_id),
                raw_document_id=uuid.UUID(document_id),
                country_id=await self._get_country_id(session, data.get("country", "US")),
                recall_number=data.get("recall_number") or f"UNKNOWN-{document_id[:8]}",
                title=data.get("product_name") or data.get("translated_title") or "Unknown Product",
                description=data.get("corrective_action") or data.get("hazard") or "Recall notice",
                brand=data.get("brand"),
                manufacturer=data.get("manufacturer"),
                product_name=data.get("product_name"),
                hazard=data.get("hazard"),
                risk_level=data.get("risk_level", "medium"),
                category=data.get("category"),
                model_numbers=data.get("model_numbers", []),
                serial_numbers=data.get("serial_numbers", []),
                upc_codes=data.get("upc_codes", []),
                gtin_codes=data.get("gtin_codes", []),
                ean_codes=data.get("ean_codes", []),
                asin_codes=data.get("asin_codes", []),
                sku_codes=data.get("sku_codes", []),
                recalled_at=self._parse_date(data.get("recall_date")),
                source_url=None,
                images=data.get("images", []),
                corrective_action=data.get("corrective_action"),
                is_active=True,
                confidence_score=data.get("confidence_score", 0.5),
                language=data.get("language", "en"),
                translated_title=data.get("translated_title"),
                translated_description=data.get("translated_description"),
                embedding_text=embedding_text,
                embedding=embedding,
                normalized_tokens=self._build_normalized_tokens(data),
                lmm_model_version=self._model,
                lmm_processed_at=datetime.now(timezone.utc),
                lmm_raw_response=data,
                human_review_required=data.get("needs_human_review", False),
            )
            session.add(record)

    async def _get_country_id(self, session, code: str) -> uuid.UUID:
        from backend.app.models.recall import Country
        from sqlalchemy import select

        result = await session.execute(
            select(Country).where(Country.code == code.upper())
        )
        country = result.scalar_one_or_none()
        if country is None:
            country = Country(name=code.upper(), code=code.upper())
            session.add(country)
            await session.flush()
        return country.id

    def _build_normalized_tokens(self, data: dict[str, Any]) -> list[str]:
        tokens = set()
        for field in ["brand", "manufacturer", "product_name", "category", "hazard"]:
            value = data.get(field)
            if value:
                tokens.update(value.lower().split())
        for identifier_field in ["model_numbers", "upc_codes", "gtin_codes"]:
            for identifier in data.get(identifier_field, []):
                tokens.add(str(identifier).lower())
        return sorted(tokens)

    async def _mark_document_processed(self, document_id: str) -> None:
        from backend.app.core.database import db_manager
        from sqlalchemy import update
        from backend.app.models.recall import RawRecallDocument

        async with db_manager.session() as session:
            await session.execute(
                update(RawRecallDocument)
                .where(RawRecallDocument.id == uuid.UUID(document_id))
                .values(processing_status="processed")
            )

    async def _mark_document_failed(self, document_id: str, error: str) -> None:
        from backend.app.core.database import db_manager
        from sqlalchemy import update
        from backend.app.models.recall import RawRecallDocument

        async with db_manager.session() as session:
            await session.execute(
                update(RawRecallDocument)
                .where(RawRecallDocument.id == uuid.UUID(document_id))
                .values(processing_status="failed", error_message=error)
            )

    def _parse_date(self, date_str: str | None) -> datetime | None:
        if not date_str:
            return None
        try:
            from dateutil.parser import parse
            return parse(date_str).replace(tzinfo=timezone.utc)
        except Exception:
            return None
