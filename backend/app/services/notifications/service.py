"""
Notification service for email and in-app notifications.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

import structlog

from backend.app.core.database import db_manager
from backend.app.core.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()


class NotificationService:
    """Handles notification creation and delivery tracking."""

    async def send_alert_notification(
        self,
        store_id: uuid.UUID,
        alert_type: str,
        title: str,
        message: str,
        severity: str = "info",
        data: dict[str, Any] | None = None,
    ) -> uuid.UUID:
        """Create an alert notification."""
        from backend.app.models.system import Notification

        async with db_manager.session() as session:
            notification = Notification(
                organization_id=await self._get_org_id(session, store_id),
                channel="in_app",
                subject=title,
                body=message,
                status="delivered",
                sent_at=datetime.now(timezone.utc),
                delivered_at=datetime.now(timezone.utc),
                metadata_extra={
                    "alert_type": alert_type,
                    "severity": severity,
                    "store_id": str(store_id),
                    **(data or {}),
                },
            )
            session.add(notification)
            await session.flush()
            return notification.id

    async def send_email_notification(
        self,
        user_id: uuid.UUID,
        subject: str,
        body: str,
        metadata: dict[str, Any] | None = None,
    ) -> uuid.UUID:
        """Queue email notification for delivery."""
        from backend.app.models.system import Notification
        from backend.app.models.user import User

        async with db_manager.session() as session:
            user = await session.get(User, user_id)
            if user is None:
                raise ValueError(f"User {user_id} not found")

            notification = Notification(
                organization_id=user.organization_id,
                user_id=user_id,
                channel="email",
                subject=subject,
                body=body,
                status="pending",
                metadata_extra=metadata or {},
            )
            session.add(notification)
            await session.flush()

            try:
                await self._send_via_sendgrid(
                    to_email=user.email,
                    subject=subject,
                    html_content=body,
                )
                notification.status = "sent"
                notification.sent_at = datetime.now(timezone.utc)
            except Exception as e:
                logger.error("email_send_failed", user_id=str(user_id), error=str(e))
                notification.status = "failed"
                notification.error_message = str(e)

            return notification.id

    async def _send_via_sendgrid(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        from_email: str = "notifications@haltsku.com",
    ) -> None:
        """Send email via SendGrid API."""
        try:
            import httpx

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.sendgrid.com/v3/mail/send",
                    headers={
                        "Authorization": f"Bearer {settings.SENDGRID_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "personalizations": [
                            {"to": [{"email": to_email}]}
                        ],
                        "from": {"email": from_email, "name": "HaltSKU"},
                        "subject": subject,
                        "content": [
                            {"type": "text/html", "value": html_content}
                        ],
                    },
                    timeout=30.0,
                )
                response.raise_for_status()
                logger.info("email_sent", to=to_email, subject=subject)

        except Exception as e:
            logger.error("sendgrid_error", error=str(e))
            raise

    async def _get_org_id(self, session, store_id: uuid.UUID) -> uuid.UUID:
        from backend.app.models.store import Store
        from sqlalchemy import select

        result = await session.execute(
            select(Store.organization_id).where(Store.id == store_id)
        )
        return result.scalar_one()


notification_service = NotificationService()
