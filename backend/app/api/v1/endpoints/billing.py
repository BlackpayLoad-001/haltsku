"""
Billing endpoints.
"""

from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request, status

from backend.app.core.config import get_settings
from backend.app.core.database import db_manager
from backend.app.api.v1.dependencies import get_current_active_user
from backend.app.services.billing import billing_service

settings = get_settings()

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get("/subscription")
async def get_subscription(current_user: dict = Depends(get_current_active_user)):
    """Get current subscription details."""
    org_id = current_user.get("org")

    async with db_manager.session() as session:
        from backend.app.models.user import Organization
        from sqlalchemy import select
        import uuid

        result = await session.execute(
            select(Organization).where(Organization.id == uuid.UUID(org_id))
        )
        org = result.scalar_one_or_none()
        if org is None:
            raise HTTPException(status_code=404, detail="Organization not found")

        return {
            "plan": org.plan_type,
            "status": org.subscription_status,
            "stripe_customer_id": org.stripe_customer_id,
            "current_period_end": org.subscription_current_period_end,
        }


@router.post("/checkout")
async def create_checkout(
    plan: str = "starter",
    billing_cycle: str = "monthly",
    current_user: dict = Depends(get_current_active_user),
):
    """Create Stripe checkout session."""
    org_id = current_user.get("org")

    price_id = (
        settings.STRIPE_PRICE_ID_MONTHLY
        if billing_cycle == "monthly"
        else settings.STRIPE_PRICE_ID_YEARLY
    )

    if not price_id:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Billing not configured",
        )

    async with db_manager.session() as session:
        from backend.app.models.user import Organization
        from sqlalchemy import select
        import uuid

        result = await session.execute(
            select(Organization).where(Organization.id == uuid.UUID(org_id))
        )
        org = result.scalar_one_or_none()
        if org is None:
            raise HTTPException(status_code=404, detail="Organization not found")

        if not org.stripe_customer_id:
            import stripe
            customer = stripe.Customer.create(
                email=current_user.get("user", {}).email if current_user.get("user") else "",
                metadata={"organization_id": org_id},
            )
            org.stripe_customer_id = customer.id

        import stripe
        checkout_session = stripe.checkout.Session.create(
            customer=org.stripe_customer_id,
            payment_method_types=["card"],
            line_items=[{"price": price_id, "quantity": 1}],
            mode="subscription",
            success_url=f"{settings.SHOPIFY_APP_URL}/billing/success?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{settings.SHOPIFY_APP_URL}/billing/cancel",
            metadata={"organization_id": org_id, "plan": plan},
        )

        return {"checkout_url": checkout_session.url, "session_id": checkout_session.id}


@router.post("/portal")
async def create_portal(current_user: dict = Depends(get_current_active_user)):
    """Create Stripe billing portal session."""
    org_id = current_user.get("org")

    async with db_manager.session() as session:
        from backend.app.models.user import Organization
        from sqlalchemy import select
        import uuid

        result = await session.execute(
            select(Organization).where(Organization.id == uuid.UUID(org_id))
        )
        org = result.scalar_one_or_none()
        if org is None or not org.stripe_customer_id:
            raise HTTPException(status_code=404, detail="No billing account found")

        portal_data = await billing_service.create_billing_portal_session(
            org.stripe_customer_id,
            f"{settings.SHOPIFY_APP_URL}/dashboard",
        )
        return {"url": portal_data["url"]}


@router.post("/webhook")
async def stripe_webhook(request: Request):
    """Handle Stripe webhook events."""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    try:
        event = billing_service.construct_webhook_event(payload, sig_header)
    except Exception as e:
        logger.warning("stripe_webhook_verification_failed", error=str(e))
        raise HTTPException(status_code=400, detail="Invalid webhook")

    event_type = event["type"]

    if event_type == "customer.subscription.updated":
        await billing_service.handle_subscription_updated(event)
    elif event_type == "customer.subscription.deleted":
        await billing_service.handle_subscription_deleted(event)
    elif event_type == "invoice.payment_failed":
        await billing_service.handle_invoice_payment_failed(event)

    return {"received": True}
