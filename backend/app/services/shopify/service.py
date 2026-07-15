"""
Shopify OAuth and API integration service.
"""

from __future__ import annotations

import hashlib
import hmac
import time
import urllib.parse
import uuid
from datetime import datetime, timezone
from typing import Any

import httpx
import structlog

from backend.app.core.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()

SHOPIFY_API_VERSION = "2024-10"


class ShopifyService:
    """
    Handles Shopify OAuth flow, API calls, and webhook verification.
    """

    def __init__(self) -> None:
        self._client: httpx.AsyncClient | None = None

    async def initialize(self) -> None:
        self._client = httpx.AsyncClient(timeout=30.0)

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    def get_oauth_url(self, shop_domain: str, state: str) -> str:
        """Generate Shopify OAuth authorization URL."""
        scopes = settings.SHOPIFY_SCOPES
        redirect_uri = f"{settings.SHOPIFY_APP_URL}/api/v1/auth/shopify/callback"

        params = {
            "client_id": settings.SHOPIFY_API_KEY,
            "scope": scopes,
            "redirect_uri": redirect_uri,
            "state": state,
        }

        return f"https://{shop_domain}/admin/oauth/authorize?{urllib.parse.urlencode(params)}"

    async def exchange_token(
        self, shop_domain: str, code: str
    ) -> dict[str, Any]:
        """Exchange authorization code for access token."""
        url = f"https://{shop_domain}/admin/oauth/access_token"
        payload = {
            "client_id": settings.SHOPIFY_API_KEY,
            "client_secret": settings.SHOPIFY_API_SECRET,
            "code": code,
        }

        response = await self._client.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    async def get_shop_info(self, access_token: str, shop_domain: str) -> dict[str, Any]:
        """Fetch shop information."""
        url = f"https://{shop_domain}/admin/api/{SHOPIFY_API_VERSION}/shop.json"
        headers = {"X-Shopify-Access-Token": access_token}

        response = await self._client.get(url, headers=headers)
        response.raise_for_status()
        return response.json()["shop"]

    async def graphql(
        self, access_token: str, shop_domain: str, query: str, variables: dict | None = None
    ) -> dict[str, Any]:
        """Execute GraphQL query against Shopify Admin API."""
        url = f"https://{shop_domain}/admin/api/{SHOPIFY_API_VERSION}/graphql.json"
        headers = {
            "X-Shopify-Access-Token": access_token,
            "Content-Type": "application/json",
        }
        payload = {"query": query}
        if variables:
            payload["variables"] = variables

        response = await self._client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        return response.json()

    async def get_products(
        self, access_token: str, shop_domain: str, first: int = 50, after: str | None = None
    ) -> dict[str, Any]:
        """Fetch products via GraphQL with pagination."""
        query = """
        query GetProducts($first: Int!, $after: String) {
            products(first: $first, after: $after) {
                pageInfo {
                    hasNextPage
                    endCursor
                }
                edges {
                    node {
                        id
                        title
                        descriptionHtml
                        vendor
                        productType
                        handle
                        status
                        tags
                        images(first: 10) {
                            edges {
                                node {
                                    url
                                    altText
                                    width
                                    height
                                }
                            }
                        }
                        variants(first: 100) {
                            edges {
                                node {
                                    id
                                    title
                                    sku
                                    barcode
                                    price
                                    compareAtPrice
                                    weight
                                    weightUnit
                                    inventoryQuantity
                                    selectedOptions {
                                        name
                                        value
                                    }
                                }
                            }
                        }
                        metafields(identifiers: [
                            {namespace: "haltSKU", key: "recall_status"},
                            {namespace: "haltSKU", key: "recall_id"}
                        ]) {
                            edges {
                                node {
                                    namespace
                                    key
                                    value
                                }
                            }
                        }
                    }
                }
            }
        }
        """
        variables = {"first": first}
        if after:
            variables["after"] = after

        return await self.graphql(access_token, shop_domain, query, variables)

    async def update_product_metafields(
        self,
        access_token: str,
        shop_domain: str,
        product_gid: str,
        metafields: list[dict[str, str]],
    ) -> dict[str, Any]:
        """Update product metafields."""
        mutation = """
        mutation UpdateMetafields($input: ProductInput!) {
            productUpdate(input: $input) {
                product {
                    id
                    metafields(first: 10) {
                        edges {
                            node {
                                namespace
                                key
                                value
                            }
                        }
                    }
                }
                userErrors {
                    field
                    message
                }
            }
        }
        """
        input_data = {
            "id": product_gid,
            "metafields": [
                {"namespace": m["namespace"], "key": m["key"], "value": m["value"], "type": "single_line_text_field"}
                for m in metafields
            ],
        }
        return await self.graphql(access_token, shop_domain, mutation, {"input": input_data})

    async def archive_product(
        self, access_token: str, shop_domain: str, product_gid: str
    ) -> dict[str, Any]:
        """Archive a product."""
        mutation = """
        mutation ArchiveProduct($input: ProductInput!) {
            productUpdate(input: $input) {
                product {
                    id
                    status
                }
                userErrors {
                    field
                    message
                }
            }
        }
        """
        return await self.graphql(
            access_token, shop_domain, mutation,
            {"input": {"id": product_gid, "status": "ARCHIVED"}},
        )

    async def unarchive_product(
        self, access_token: str, shop_domain: str, product_gid: str
    ) -> dict[str, Any]:
        """Unarchive a product."""
        mutation = """
        mutation UnarchiveProduct($input: ProductInput!) {
            productUpdate(input: $input) {
                product {
                    id
                    status
                }
                userErrors {
                    field
                    message
                }
            }
        }
        """
        return await self.graphql(
            access_token, shop_domain, mutation,
            {"input": {"id": product_gid, "status": "ACTIVE"}},
        )

    async def register_webhooks(
        self, shop_domain: str, access_token: str
    ) -> list[str]:
        """Register webhooks for products and app uninstall events."""
        topics = ["products/create", "products/update", "products/delete", "app/uninstalled"]
        callback_url = f"{settings.SHOPIFY_APP_URL}/api/v1/webhooks/shopify"
        headers = {"X-Shopify-Access-Token": access_token}
        webhook_ids: list[str] = []

        for topic in topics:
            try:
                url = f"https://{shop_domain}/admin/api/{SHOPIFY_API_VERSION}/webhooks.json"
                payload = {"webhook": {"topic": topic, "address": callback_url, "format": "json"}}
                response = await self._client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                webhook_id = response.json()["webhook"]["id"]
                webhook_ids.append(str(webhook_id))
                logger.info("webhook_registered", shop=shop_domain, topic=topic, webhook_id=webhook_id)
            except Exception as e:
                logger.error("webhook_registration_failed", shop=shop_domain, topic=topic, error=str(e))

        return webhook_ids

    def verify_webhook(self, data: bytes, hmac_header: str) -> bool:
        """Verify Shopify webhook HMAC."""
        secret = settings.SHOPIFY_WEBHOOK_HMAC_SECRET
        computed = hmac.new(
            secret.encode("utf-8"), data, hashlib.sha256
        ).digest()
        import base64
        computed_b64 = base64.b64encode(computed).decode("utf-8")
        return hmac.compare_digest(computed_b64, hmac_header)

    def verify_state(self, state: str, stored_state: str) -> bool:
        """Verify OAuth state parameter."""
        return hmac.compare_digest(state, stored_state)


shopify_service = ShopifyService()
