"""
Feature flag enforcement utilities.
"""

from __future__ import annotations

import hashlib
import uuid
from typing import Any

import structlog
from backend.app.core.database import db_manager

logger = structlog.get_logger(__name__)


class FeatureFlagService:
    """
    Feature flag service for gradual rollouts.

    Checks:
    - Global enable/disable
    - Percentage-based rollouts (deterministic via org ID hash)
    - Organization-level allowlists
    """

    _cache: dict[str, dict[str, Any]] = {}
    _cache_ttl: int = 300

    async def is_enabled(
        self,
        key: str,
        organization_id: str | None = None,
    ) -> bool:
        """Check if a feature flag is enabled for an organization."""
        flag = await self._get_flag(key)
        if flag is None:
            return False

        if not flag["is_enabled"]:
            return False

        allowed_orgs = flag.get("allowed_organizations", [])
        if allowed_orgs:
            if organization_id and organization_id in allowed_orgs:
                return True
            return False

        rollout_pct = flag.get("rollout_percentage", 0)
        if rollout_pct >= 100:
            return True

        if rollout_pct > 0 and organization_id:
            hash_val = int(
                hashlib.md5(f"{key}:{organization_id}".encode()).hexdigest()[:8], 16
            )
            return (hash_val % 100) < rollout_pct

        return False

    async def _get_flag(self, key: str) -> dict[str, Any] | None:
        """Get feature flag from database or cache."""
        if key in self._cache:
            return self._cache[key]

        try:
            from backend.app.models.system import FeatureFlag
            from sqlalchemy import select

            async with db_manager.session() as session:
                result = await session.execute(
                    select(FeatureFlag).where(FeatureFlag.key == key)
                )
                flag = result.scalar_one_or_none()
                if flag is None:
                    return None

                flag_data = {
                    "key": flag.key,
                    "is_enabled": flag.is_enabled,
                    "rollout_percentage": flag.rollout_percentage,
                    "allowed_organizations": flag.allowed_organizations or [],
                }
                self._cache[key] = flag_data
                return flag_data

        except Exception as e:
            logger.warning("feature_flag_lookup_failed", key=key, error=str(e))
            return None

    async def set_enabled(self, key: str, enabled: bool) -> None:
        """Enable or disable a feature flag."""
        from backend.app.models.system import FeatureFlag
        from sqlalchemy import select

        async with db_manager.session() as session:
            result = await session.execute(
                select(FeatureFlag).where(FeatureFlag.key == key)
            )
            flag = result.scalar_one_or_none()
            if flag is None:
                flag = FeatureFlag(key=key, is_enabled=enabled)
                session.add(flag)
            else:
                flag.is_enabled = enabled

            self._cache.pop(key, None)

    async def set_rollout(self, key: str, percentage: int) -> None:
        """Set rollout percentage for a feature flag."""
        from backend.app.models.system import FeatureFlag
        from sqlalchemy import select

        async with db_manager.session() as session:
            result = await session.execute(
                select(FeatureFlag).where(FeatureFlag.key == key)
            )
            flag = result.scalar_one_or_none()
            if flag is None:
                flag = FeatureFlag(key=key, is_enabled=True, rollout_percentage=percentage)
                session.add(flag)
            else:
                flag.rollout_percentage = percentage
                flag.is_enabled = True

            self._cache.pop(key, None)


feature_flags = FeatureFlagService()
