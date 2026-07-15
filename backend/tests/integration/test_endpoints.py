"""
Integration tests for store, product, and matching endpoints.
"""

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.integration
class TestProductEndpoints:
    @pytest.mark.asyncio
    async def test_list_products_empty(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/products",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_list_products_unauthenticated(self, client: AsyncClient):
        response = await client.get("/api/v1/products")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_get_product_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/products/00000000-0000-0000-0000-000000000000",
            headers=auth_headers,
        )
        assert response.status_code == 404


@pytest.mark.integration
class TestRecallEndpoints:
    @pytest.mark.asyncio
    async def test_list_recalls_empty(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/recalls",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "items" in data

    @pytest.mark.asyncio
    async def test_get_recall_not_found(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/recalls/00000000-0000-0000-0000-000000000000",
            headers=auth_headers,
        )
        assert response.status_code == 404


@pytest.mark.integration
class TestMatchingEndpoints:
    @pytest.mark.asyncio
    async def test_list_matches_empty(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/matches",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["items"] == []

    @pytest.mark.asyncio
    async def test_check_recall_no_matches(self, client: AsyncClient, auth_headers, test_org):
        import uuid
        response = await client.post(
            "/api/v1/matches/check",
            json={
                "product_title": "Test Product",
                "store_id": str(uuid.uuid4()),
            },
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["matches_found"] == 0


@pytest.mark.integration
class TestDashboardEndpoints:
    @pytest.mark.asyncio
    async def test_get_dashboard(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/dashboard",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "total_stores" in data
        assert "total_products" in data
        assert "active_recalls" in data

    @pytest.mark.asyncio
    async def test_get_activity(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/dashboard/activity",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "activity" in data


@pytest.mark.integration
class TestSearchEndpoints:
    @pytest.mark.asyncio
    async def test_search_empty(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/search?q=test",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0

    @pytest.mark.asyncio
    async def test_search_missing_query(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/search",
            headers=auth_headers,
        )
        assert response.status_code == 422


@pytest.mark.integration
class TestAdminEndpoints:
    @pytest.mark.asyncio
    async def test_list_sources(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/admin/sources",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "sources" in data

    @pytest.mark.asyncio
    async def test_list_jobs(self, client: AsyncClient, auth_headers):
        response = await client.get(
            "/api/v1/admin/jobs",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "jobs" in data


@pytest.mark.integration
class TestWebhookEndpoints:
    @pytest.mark.asyncio
    async def test_test_webhook(self, client: AsyncClient, auth_headers):
        response = await client.post(
            "/api/v1/webhooks/test",
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
