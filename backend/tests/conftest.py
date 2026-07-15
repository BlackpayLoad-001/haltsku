"""
Test fixtures and configuration.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timezone

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from backend.app.core.database import Base, db_manager
from backend.app.core.security import hash_password
from backend.app.main import app


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def setup_database():
    """Set up test database."""
    from sqlalchemy.ext.asyncio import create_async_engine

    engine = create_async_engine(
        "postgresql+asyncpg://haltsku:haltsku_secret@localhost:5432/haltsku_test_db",
        echo=False,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(setup_database):
    """Provide a transactional database session for tests."""
    from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

    session_factory = async_sessionmaker(bind=setup_database, class_=AsyncSession)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Provide an async HTTP client for testing."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def test_org(db_session):
    """Create a test organization."""
    from backend.app.models.user import Organization

    org = Organization(
        name="Test Org",
        slug="test-org",
        plan_type="free",
        subscription_status="trialing",
    )
    db_session.add(org)
    await db_session.commit()
    return org


@pytest_asyncio.fixture
async def test_user(db_session, test_org):
    """Create a test user."""
    from backend.app.models.user import User

    user = User(
        email="test@example.com",
        hashed_password=hash_password("TestPassword123!"),
        full_name="Test User",
        role="owner",
        is_active=True,
        is_verified=True,
        organization_id=test_org.id,
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest_asyncio.fixture
async def auth_headers(test_user, test_org):
    """Generate authentication headers for test user."""
    from backend.app.core.security import create_access_token

    token = create_access_token(
        {"sub": str(test_user.id), "org": str(test_org.id)}
    )
    return {"Authorization": f"Bearer {token}"}
