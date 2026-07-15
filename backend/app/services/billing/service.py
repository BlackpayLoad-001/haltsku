"""
Stripe and Shopify Billing integration.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import structlog
import stripe

from backend.app.core.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()


class BillingService:
    """
    Dual billing integration: Stripe + Shopify Billing API.
    """

    def __init__(self) -> None:
        if settings.STRIPE_SECRET_KEY:
            stripe.api_key = settings.STRIPE_SECRET_KEY

    async def create_stripe_customer(
        self, email: str, name: str, org_id: str
    ) -> dict[str, Any]:
        """Create a Stripe customer."""
        customer = stripe.Customer.create(
            email=email,
            name=name,
            metadata={"organization_id": org_id},
        )
        return {"id": customer.id, "email": customer.email}

    async def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        trial_days: int = 14,
    ) -> dict[str, Any]:
        """Create a Stripe subscription with trial."""
        subscription = stripe.Subscription.create(
            customer=customer_id,
            items=[{"price": price_id}],
            trial_period_days=trial_days,
            payment_behavior="default_incomplete",
            expand=["latest_invoice.payment_intent"],
        )
        return {
            "id": subscription.id,
            "status": subscription.status,
            "trial_end": subscription.trial_end,
            "client_secret": (
                subscription.latest_invoice.payment_intent.client_secret
                if subscription.latest_invoice and subscription.latest_invoice.payment_intent
                else None
            ),
        }

    async def cancel_subscription(self, subscription_id: str) -> dict[str, Any]:
        """Cancel a Stripe subscription."""
        subscription = stripe.Subscription.delete(subscription_id)
        return {"id": subscription.id, "status": subscription.status}

    async def create_billing_portal_session(
        self, customer_id: str, return_url: str
    ) -> dict[str, Any]:
        """Create Stripe billing portal session."""
        session = stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=return_url,
        )
        return {"url": session.url}

    def construct_webhook_event(self, payload: bytes, sig_header: str) -> stripe.Event:
        """Construct and verify Stripe webhook event."""
        return stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )

    async def handle_subscription_updated(self, event: dict[str, Any]) -> None:
        """Handle Stripe subscription updated webhook."""
        subscription = event["data"]["object"]
        customer_id = subscription["customer"]

        from backend.app.core.database import db_manager
        from backend.app.models.user import Organization
        from sqlalchemy import select

        async with db_manager.session() as session:
            result = await session.execute(
                select(Organization).where(Organization.stripe_customer_id == customer_id)
            )
            org = result.scalar_one_or_none()
            if org:
                org.subscription_status = subscription["status"]
                org.subscription_current_period_end = {
                    "timestamp": subscription.get("current_period_end")
                }
                logger.info(
                    "subscription_updated",
                    org_id=str(org.id),
                    status=subscription["status"],
                )

    async def handle_subscription_deleted(self, event: dict[str, Any]) -> None:
        """Handle Stripe subscription deleted webhook."""
        subscription = event["data"]["object"]
        customer_id = subscription["customer"]

        from backend.app.core.database import db_manager
        from backend.app.models.user import Organization
        from sqlalchemy import select

        async with db_manager.session() as session:
            result = await session.execute(
                select(Organization).where(Organization.stripe_customer_id == customer_id)
            )
            org = result.scalar_one_or_none()
            if org:
                org.subscription_status = "canceled"
                org.plan_type = "free"
                logger.info("subscription_canceled", org_id=str(org.id))

    async def handle_invoice_payment_failed(self, event: dict[str, Any]) -> None:
        """Handle failed payment."""
        invoice = event["data"]["object"]
        customer_id = invoice["customer"]

        from backend.app.core.database import db_manager
        from backend.app.models.user import Organization
        from sqlalchemy import select

        async with db_manager.session() as session:
            result = await session.execute(
                select(Organization).where(Organization.stripe_customer_id == customer_id)
            )
            org = result.scalar_one_or_none()
            if org:
                org.subscription_status = "past_due"
                logger.warning("payment_failed", org_id=str(org.id))


billing_service = BillingService()
