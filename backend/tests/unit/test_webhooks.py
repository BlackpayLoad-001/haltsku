"""
Unit tests for webhook handling and middleware.
"""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.api.v1.endpoints.webhooks import (
    _handle_product_create,
    _handle_product_update,
    _handle_product_delete,
    _handle_app_uninstall,
)


class TestWebhookHandlers:
    @pytest.mark.asyncio
    @patch("backend.app.api.v1.endpoints.webhooks.db_manager")
    async def test_handle_product_create(self, mock_db_manager):
        mock_session = AsyncMock()
        mock_db_manager.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db_manager.session.return_value.__aexit__ = AsyncMock(return_value=False)

        from sqlalchemy import Result
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        payload = {
            "id": 123456,
            "title": "New Product",
            "vendor": "Test Vendor",
            "product_type": "Widget",
            "handle": "new-product",
            "status": "active",
            "tags": ["tag1"],
            "images": [{"src": "https://example.com/img.jpg"}],
            "url": "https://example.com/product",
            "body_html": "<p>Description</p>",
        }

        await _handle_product_create("test-store.myshopify.com", payload)

    @pytest.mark.asyncio
    @patch("backend.app.api.v1.endpoints.webhooks.db_manager")
    async def test_handle_product_update(self, mock_db_manager):
        mock_session = AsyncMock()
        mock_db_manager.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db_manager.session.return_value.__aexit__ = AsyncMock(return_value=False)

        mock_product = MagicMock()
        mock_product.title = "Old Title"
        mock_product.vendor = "Old Vendor"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_product
        mock_session.execute.return_value = mock_result

        payload = {
            "id": 123456,
            "title": "Updated Title",
            "vendor": "Updated Vendor",
            "product_type": "Widget",
            "tags": ["tag1"],
            "body_html": "<p>New desc</p>",
            "status": "active",
        }

        await _handle_product_update("test-store.myshopify.com", payload)
        assert mock_product.title == "Updated Title"

    @pytest.mark.asyncio
    @patch("backend.app.api.v1.endpoints.webhooks.db_manager")
    async def test_handle_product_delete(self, mock_db_manager):
        mock_session = AsyncMock()
        mock_db_manager.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db_manager.session.return_value.__aexit__ = AsyncMock(return_value=False)

        mock_product = MagicMock()
        mock_product.is_deleted = False
        mock_product.status = "active"
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_product
        mock_session.execute.return_value = mock_result

        payload = {"id": 123456}
        await _handle_product_delete("test-store.myshopify.com", payload)
        assert mock_product.is_deleted is True
        assert mock_product.status == "inactive"

    @pytest.mark.asyncio
    @patch("backend.app.api.v1.endpoints.webhooks.db_manager")
    async def test_handle_app_uninstall(self, mock_db_manager):
        mock_session = AsyncMock()
        mock_db_manager.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db_manager.session.return_value.__aexit__ = AsyncMock(return_value=False)

        mock_store = MagicMock()
        mock_store.status = "active"
        mock_store.is_active = True
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_store
        mock_session.execute.return_value = mock_result

        await _handle_app_uninstall("test-store.myshopify.com")
        assert mock_store.status == "disconnected"
        assert mock_store.is_active is False
