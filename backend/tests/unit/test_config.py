"""
Unit tests for configuration.
"""

from __future__ import annotations

import os

import pytest


class TestSettings:
    def test_settings_load_from_env(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "a" * 32)
        monkeypatch.setenv("JWT_SECRET_KEY", "b" * 32)
        monkeypatch.setenv("ENCRYPTION_KEY", "c" * 32)
        monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")

        from backend.app.core.config import Settings
        settings = Settings()
        assert settings.SECRET_KEY == "a" * 32
        assert settings.APP_NAME == "haltsku"

    def test_database_url_async_property(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "a" * 32)
        monkeypatch.setenv("JWT_SECRET_KEY", "b" * 32)
        monkeypatch.setenv("ENCRYPTION_KEY", "c" * 32)
        monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")

        from backend.app.core.config import Settings
        settings = Settings()
        assert "+asyncpg" in str(settings.database_url_async)

    def test_shopify_scopes_list(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "a" * 32)
        monkeypatch.setenv("JWT_SECRET_KEY", "b" * 32)
        monkeypatch.setenv("ENCRYPTION_KEY", "c" * 32)
        monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")
        monkeypatch.setenv("SHOPIFY_SCOPES", "read_products,write_products")

        from backend.app.core.config import Settings
        settings = Settings()
        assert settings.shopify_scopes_list == ["read_products", "write_products"]

    def test_is_production(self, monkeypatch):
        monkeypatch.setenv("SECRET_KEY", "a" * 32)
        monkeypatch.setenv("JWT_SECRET_KEY", "b" * 32)
        monkeypatch.setenv("ENCRYPTION_KEY", "c" * 32)
        monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://test:test@localhost/test")
        monkeypatch.setenv("APP_ENV", "production")

        from backend.app.core.config import Settings
        settings = Settings()
        assert settings.is_production is True
