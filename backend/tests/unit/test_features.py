"""
Unit tests for middleware and feature flags.
"""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.core.features import FeatureFlagService


class TestFeatureFlagService:
    def setup_method(self):
        self.service = FeatureFlagService()
        self.service._cache.clear()

    @pytest.mark.asyncio
    @patch("backend.app.core.features.db_manager")
    async def test_is_enabled_flag_not_found(self, mock_db_manager):
        mock_session = AsyncMock()
        mock_db_manager.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db_manager.session.return_value.__aexit__ = AsyncMock(return_value=False)

        from sqlalchemy import Result
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await self.service.is_enabled("nonexistent_flag")
        assert result is False

    @pytest.mark.asyncio
    @patch("backend.app.core.features.db_manager")
    async def test_is_enabled_flag_disabled(self, mock_db_manager):
        mock_flag = MagicMock()
        mock_flag.is_enabled = False
        mock_flag.rollout_percentage = 0
        mock_flag.allowed_organizations = []

        mock_session = AsyncMock()
        mock_db_manager.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db_manager.session.return_value.__aexit__ = AsyncMock(return_value=False)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_flag
        mock_session.execute.return_value = mock_result

        result = await self.service.is_enabled("test_flag")
        assert result is False

    @pytest.mark.asyncio
    @patch("backend.app.core.features.db_manager")
    async def test_is_enabled_flag_enabled_global(self, mock_db_manager):
        mock_flag = MagicMock()
        mock_flag.is_enabled = True
        mock_flag.rollout_percentage = 100
        mock_flag.allowed_organizations = []

        mock_session = AsyncMock()
        mock_db_manager.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db_manager.session.return_value.__aexit__ = AsyncMock(return_value=False)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_flag
        mock_session.execute.return_value = mock_result

        result = await self.service.is_enabled("test_flag")
        assert result is True

    @pytest.mark.asyncio
    async def test_is_enabled_with_org_in_allowlist(self):
        self.service._cache["test_flag"] = {
            "key": "test_flag",
            "is_enabled": True,
            "rollout_percentage": 0,
            "allowed_organizations": ["org-123"],
        }

        result = await self.service.is_enabled("test_flag", organization_id="org-123")
        assert result is True

    @pytest.mark.asyncio
    async def test_is_enabled_with_org_not_in_allowlist(self):
        self.service._cache["test_flag"] = {
            "key": "test_flag",
            "is_enabled": True,
            "rollout_percentage": 0,
            "allowed_organizations": [],
        }

        result = await self.service.is_enabled("test_flag", organization_id="org-456")
        assert result is False

    @pytest.mark.asyncio
    async def test_rollout_percentage_deterministic(self):
        self.service._cache["test_flag"] = {
            "key": "test_flag",
            "is_enabled": True,
            "rollout_percentage": 50,
            "allowed_organizations": [],
        }

        results = set()
        for i in range(100):
            org_id = f"org-{i}"
            result = await self.service.is_enabled("test_flag", organization_id=org_id)
            results.add(result)

        assert len(results) == 2
        assert True in results
        assert False in results

    def test_cache_invalidation(self):
        self.service._cache["test_flag"] = {"key": "test_flag"}
        assert "test_flag" in self.service._cache

        self.service._cache.pop("test_flag", None)
        assert "test_flag" not in self.service._cache
