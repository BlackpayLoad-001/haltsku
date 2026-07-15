"""
API v1 router - aggregates all endpoint routers.
"""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.api.v1.endpoints import (
    auth,
    products,
    recalls,
    matching,
    stores,
    dashboard,
    billing,
    webhooks,
    admin,
    search,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(stores.router, prefix="/stores", tags=["Stores"])
api_router.include_router(products.router, prefix="/products", tags=["Products"])
api_router.include_router(recalls.router, prefix="/recalls", tags=["Recalls"])
api_router.include_router(matching.router, prefix="/matches", tags=["Matching"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(billing.router, prefix="/billing", tags=["Billing"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["Webhooks"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
api_router.include_router(search.router, prefix="/search", tags=["Search"])
