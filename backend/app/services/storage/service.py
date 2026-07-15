"""
S3-compatible storage service for recall images and documents.
"""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

import structlog
from backend.app.core.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()


class StorageService:
    """
    S3-compatible storage for recall images and documents.

    Features:
    - Content-addressable storage via SHA-256 hashing
    - Duplicate detection
    - Pre-signed URL generation
    - Organized by entity type
    """

    def __init__(self) -> None:
        self._client = None

    async def _get_client(self):
        if self._client is None:
            import aioboto3
            session = aioboto3.Session()
            self._client = session.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_REGION,
            )
        return self._client

    async def upload_image(
        self,
        content: bytes,
        content_type: str = "image/jpeg",
        entity_type: str = "recall",
        entity_id: str | None = None,
    ) -> dict[str, Any]:
        """Upload an image to S3 with content-addressable key."""
        content_hash = hashlib.sha256(content).hexdigest()

        key = f"images/{entity_type}/{entity_id or 'unknown'}/{content_hash}.jpg"

        try:
            client = await self._get_client()
            await client.put_object(
                Bucket=settings.AWS_S3_BUCKET,
                Key=key,
                Body=content,
                ContentType=content_type,
                Metadata={"content_hash": content_hash},
            )

            logger.info("image_uploaded", key=key, size=len(content))
            return {"key": key, "content_hash": content_hash, "size": len(content)}

        except Exception as e:
            logger.error("image_upload_failed", error=str(e))
            raise

    async def get_presigned_url(
        self, key: str, expires_in: int = 3600
    ) -> str:
        """Generate a pre-signed URL for accessing an object."""
        try:
            client = await self._get_client()
            url = await client.generate_presigned_url(
                "get_object",
                Params={"Bucket": settings.AWS_S3_BUCKET, "Key": key},
                ExpiresIn=expires_in,
            )
            return url

        except Exception as e:
            logger.error("presigned_url_failed", key=key, error=str(e))
            raise

    async def download_image(self, key: str) -> bytes | None:
        """Download an image from S3."""
        try:
            client = await self._get_client()
            response = await client.get_object(
                Bucket=settings.AWS_S3_BUCKET, Key=key
            )
            async with response["Body"] as stream:
                return await stream.read()

        except Exception as e:
            logger.error("image_download_failed", key=key, error=str(e))
            return None

    async def delete_object(self, key: str) -> bool:
        """Delete an object from S3."""
        try:
            client = await self._get_client()
            await client.delete_object(Bucket=settings.AWS_S3_BUCKET, Key=key)
            return True

        except Exception as e:
            logger.error("object_delete_failed", key=key, error=str(e))
            return False

    async def health_check(self) -> bool:
        """Check S3 connectivity."""
        try:
            client = await self._get_client()
            await client.head_bucket(Bucket=settings.AWS_S3_BUCKET)
            return True

        except Exception:
            return False


storage_service = StorageService()
