"""
Authentication endpoints: register, login, refresh, API keys, Shopify OAuth.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select

from backend.app.core.database import db_manager
from backend.app.core.security import (
    create_access_token,
    create_api_key_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from backend.app.models.user import ApiKey, Organization, User
from backend.app.schemas.auth import (
    ApiKeyCreate,
    ApiKeyResponse,
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
)
from backend.app.schemas.user import UserResponse
from backend.app.api.v1.dependencies import get_current_active_user

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.post("/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED)
async def register(request: RegisterRequest):
    """Register a new user and organization."""
    async with db_manager.session() as session:
        existing = await session.execute(
            select(User).where(User.email == request.email)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered",
            )

        org = Organization(
            name=request.organization_name,
            slug=request.organization_name.lower().replace(" ", "-")[:50],
            plan_type="free",
            subscription_status="trialing",
        )
        session.add(org)
        await session.flush()

        user = User(
            email=request.email,
            hashed_password=hash_password(request.password),
            full_name=request.full_name,
            role="owner",
            is_active=True,
            is_verified=False,
            organization_id=org.id,
        )
        session.add(user)
        await session.flush()

        tokens = TokenResponse(
            access_token=create_access_token({"sub": str(user.id), "org": str(org.id)}),
            refresh_token=create_refresh_token({"sub": str(user.id), "org": str(org.id)}),
            token_type="bearer",
            expires_in=1800,
        )

        return LoginResponse(
            user=UserResponse(
                id=user.id,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                is_active=user.is_active,
                is_verified=user.is_verified,
                organization_id=org.id,
                created_at=user.created_at.isoformat(),
            ),
            tokens=tokens,
        )


@router.post("/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Authenticate user and return tokens."""
    async with db_manager.session() as session:
        result = await session.execute(
            select(User).where(User.email == request.email)
        )
        user = result.scalar_one_or_none()

        if user is None or not verify_password(request.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account deactivated",
            )

        tokens = TokenResponse(
            access_token=create_access_token({"sub": str(user.id), "org": str(user.organization_id)}),
            refresh_token=create_refresh_token({"sub": str(user.id), "org": str(user.organization_id)}),
            token_type="bearer",
            expires_in=1800,
        )

        return LoginResponse(
            user=UserResponse(
                id=user.id,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                is_active=user.is_active,
                is_verified=user.is_verified,
                organization_id=user.organization_id,
                created_at=user.created_at.isoformat(),
            ),
            tokens=tokens,
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshTokenRequest):
    """Refresh access token using refresh token."""
    payload = decode_token(request.refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    tokens = TokenResponse(
        access_token=create_access_token({"sub": payload["sub"], "org": payload.get("org", "")}),
        refresh_token=create_refresh_token({"sub": payload["sub"], "org": payload.get("org", "")}),
        token_type="bearer",
        expires_in=1800,
    )
    return tokens


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_active_user)):
    """Get current authenticated user."""
    user = current_user.get("user")
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        is_verified=user.is_verified,
        organization_id=user.organization_id,
        created_at=user.created_at.isoformat(),
    )


@router.post("/api-keys", response_model=ApiKeyResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    request: ApiKeyCreate,
    current_user: dict = Depends(get_current_active_user),
):
    """Create a new API key."""
    import secrets
    import hashlib

    key_secret = secrets.token_urlsafe(32)
    key_prefix = key_secret[:8]

    async with db_manager.session() as session:
        api_key = ApiKey(
            name=request.name,
            key_hash=hashlib.sha256(key_secret.encode()).hexdigest(),
            key_prefix=key_prefix,
            permissions=request.permissions,
            is_active=True,
            user_id=uuid.UUID(current_user["sub"]),
        )
        session.add(api_key)
        await session.flush()

        return ApiKeyResponse(
            id=api_key.id,
            name=api_key.name,
            key_prefix=api_key.key_prefix,
            key_secret=key_secret,
            permissions=api_key.permissions,
            is_active=api_key.is_active,
        )


@router.get("/shopify")
async def shopify_oauth_init(
    shop: str,
    current_user: dict = Depends(get_current_active_user),
):
    """Initiate Shopify OAuth flow."""
    from jose import jwt
    from backend.app.core.config import get_settings
    from backend.app.services.shopify import shopify_service

    settings = get_settings()
    state = jwt.encode(
        {
            "sub": current_user["sub"],
            "type": "shopify_oauth",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
            "iat": datetime.now(timezone.utc),
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    oauth_url = shopify_service.get_oauth_url(shop, state)
    return {"oauth_url": oauth_url, "state": state}


@router.get("/shopify/callback")
async def shopify_oauth_callback(
    code: str = Query(...),
    shop: str = Query(...),
    state: str = Query(...),
    hmac: str | None = Query(None),
):
    """Handle Shopify OAuth callback."""
    from jose import JWTError, jwt
    from backend.app.core.config import get_settings
    from backend.app.services.shopify import shopify_service
    from backend.app.models.store import Store, OAuthToken

    settings = get_settings()
    try:
        payload = jwt.decode(
            state,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        if payload.get("type") != "shopify_oauth":
            raise ValueError("Invalid state token type")
        user_id = payload["sub"]
    except (JWTError, ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state",
        )

    try:
        token_data = await shopify_service.exchange_token(shop, code)
        access_token = token_data["access_token"]
        scope = token_data.get("scope", "")

        shop_info = await shopify_service.get_shop_info(access_token, shop)
    except Exception as e:
        logger.error("shopify_oauth_failed", shop=shop, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to complete Shopify OAuth: {str(e)}",
        )

    async with db_manager.session() as session:
        user = await session.get(User, uuid.UUID(user_id))
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        existing = await session.execute(
            select(Store).where(Store.shopify_domain == shop)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Store already connected",
            )

        store = Store(
            shopify_domain=shop,
            shopify_store_gid=shop_info.get("id"),
            store_name=shop_info.get("name", shop),
            status="active",
            is_active=True,
            scopes=scope.split(",") if scope else [],
            installed_at=datetime.now(timezone.utc),
            organization_id=user.organization_id,
        )
        session.add(store)
        await session.flush()

        oauth_token = OAuthToken(
            access_token=access_token,
            token_type="offline",
            scope=scope,
            store_id=store.id,
        )
        session.add(oauth_token)

        await shopify_service.register_webhooks(shop, access_token)

        try:
            from backend.app.tasks.celery_app import sync_store_products_task
            sync_store_products_task.delay(str(store.id))
        except Exception:
            logger.warning("sync_store_products_skipped", store_id=str(store.id))

        return {
            "message": "Store connected successfully",
            "store_id": str(store.id),
            "shop": shop,
            "store_name": shop_info.get("name", shop),
        }
