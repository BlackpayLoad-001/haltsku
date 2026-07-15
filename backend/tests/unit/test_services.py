"""
Unit tests for notification and storage services.
"""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.services.notifications.service import NotificationService
from backend.app.services.storage.service import StorageService


class TestNotificationService:
    def setup_method(self):
        self.service = NotificationService()

    @pytest.mark.asyncio
    @patch("backend.app.services.notifications.service.db_manager")
    async def test_send_email_notification_user_not_found(self, mock_db_manager):
        import uuid
        mock_session = AsyncMock()
        mock_db_manager.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db_manager.session.return_value.__aexit__ = AsyncMock(return_value=False)

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        mock_session.get.return_value = None

        with pytest.raises(ValueError, match="not found"):
            await self.service.send_email_notification(
                user_id=uuid.uuid4(),
                subject="Test",
                body="<p>Test</p>",
            )


class TestStorageService:
    def setup_method(self):
        self.service = StorageService()

    def test_default_client_none(self):
        assert self.service._client is None

    @pytest.mark.asyncio
    @patch("backend.app.services.storage.service.settings")
    async def test_health_check_no_client(self, mock_settings):
        mock_settings.AWS_ACCESS_KEY_ID = ""
        mock_settings.AWS_SECRET_ACCESS_KEY = ""
        mock_settings.AWS_S3_BUCKET = "test"
        mock_settings.AWS_REGION = "us-east-1"

        result = await self.service.health_check()
        assert result is False
