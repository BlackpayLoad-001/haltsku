"""
Unit tests for the Shopify service.
"""

from __future__ import annotations

import hashlib
import hmac
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.services.shopify.service import ShopifyService


class TestShopifyService:
    def setup_method(self):
        self.service = ShopifyService()

    def test_get_oauth_url(self):
        url = self.service.get_oauth_url("test-store.myshopify.com", "test-state")
        assert "test-store.myshopify.com" in url
        assert "admin/oauth/authorize" in url
        assert "test-state" in url
        assert "client_id=" in url
        assert "scope=" in url

    def test_verify_state_valid(self):
        assert self.service.verify_state("abc123", "abc123") is True

    def test_verify_state_invalid(self):
        assert self.service.verify_state("abc123", "xyz789") is False


class TestWebhookVerification:
    def setup_method(self):
        self.service = ShopifyService()

    @patch("backend.app.services.shopify.service.settings")
    def test_verify_webhook_valid(self, mock_settings):
        mock_settings.SHOPIFY_WEBHOOK_HMAC_SECRET = "test-secret"
        data = b'{"test": "data"}'

        expected_hmac = hmac.new(
            b"test-secret", data, hashlib.sha256
        ).digest()
        import base64
        expected_b64 = base64.b64encode(expected_hmac).decode("utf-8")

        assert self.service.verify_webhook(data, expected_b64) is True

    @patch("backend.app.services.shopify.service.settings")
    def test_verify_webhook_invalid(self, mock_settings):
        mock_settings.SHOPIFY_WEBHOOK_HMAC_SECRET = "test-secret"
        data = b'{"test": "data"}'
        assert self.service.verify_webhook(data, "invalid-hmac") is False


class TestShopifyServiceInit:
    def test_default_client_none(self):
        service = ShopifyService()
        assert service._client is None

    @pytest.mark.asyncio
    async def test_initialize_creates_client(self):
        service = ShopifyService()
        await service.initialize()
        assert service._client is not None
        await service.close()

    @pytest.mark.asyncio
    async def test_close_cleans_up(self):
        service = ShopifyService()
        await service.initialize()
        await service.close()
        assert service._client is None
