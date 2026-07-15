"""
Unit tests for the billing service.
"""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock, patch

from backend.app.services.billing.service import BillingService


class TestBillingService:
    def setup_method(self):
        with patch("backend.app.services.billing.service.stripe"):
            self.service = BillingService()

    @patch("backend.app.services.billing.service.stripe")
    async def test_create_stripe_customer(self, mock_stripe):
        mock_stripe.Customer.create.return_value = MagicMock(
            id="cus_123", email="test@example.com"
        )

        result = await self.service.create_stripe_customer("test@example.com", "Test User", "org-123")

        assert result["id"] == "cus_123"
        assert result["email"] == "test@example.com"
        mock_stripe.Customer.create.assert_called_once()

    @patch("backend.app.services.billing.service.stripe")
    async def test_create_subscription(self, mock_stripe):
        mock_subscription = MagicMock()
        mock_subscription.id = "sub_123"
        mock_subscription.status = "trialing"
        mock_subscription.trial_end = 1234567890
        mock_subscription.latest_invoice = MagicMock()
        mock_subscription.latest_invoice.payment_intent = MagicMock()
        mock_subscription.latest_invoice.payment_intent.client_secret = "secret_123"
        mock_stripe.Subscription.create.return_value = mock_subscription

        result = await self.service.create_subscription("cus_123", "price_123", trial_days=14)

        assert result["id"] == "sub_123"
        assert result["status"] == "trialing"

    @patch("backend.app.services.billing.service.stripe")
    async def test_cancel_subscription(self, mock_stripe):
        mock_subscription = MagicMock()
        mock_subscription.id = "sub_123"
        mock_subscription.status = "canceled"
        mock_stripe.Subscription.delete.return_value = mock_subscription

        result = await self.service.cancel_subscription("sub_123")

        assert result["status"] == "canceled"

    @patch("backend.app.services.billing.service.stripe")
    async def test_create_billing_portal(self, mock_stripe):
        mock_session = MagicMock()
        mock_session.url = "https://billing.stripe.com/session"
        mock_stripe.billing_portal.Session.create.return_value = mock_session

        result = await self.service.create_billing_portal_session("cus_123", "https://example.com")

        assert "url" in result

    @patch("backend.app.services.billing.service.stripe")
    def test_construct_webhook_event(self, mock_stripe):
        mock_event = MagicMock()
        mock_event.__getitem__ = lambda self, key: {"type": "test.event"}[key]
        mock_stripe.Webhook.construct_event.return_value = mock_event

        result = self.service.construct_webhook_event(b"payload", "sig_header")
        assert result is not None
