"""
Application configuration using Pydantic Settings.

Centralizes all configuration with validation, type casting, and environment variable binding.
Every setting has a sensible default or is required.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from pydantic import Field, PostgresDsn, RedisDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Main application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "haltsku"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = Field(default="development", pattern="^(development|staging|production)$")
    DEBUG: bool = False
    LOG_LEVEL: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")
    SECRET_KEY: str = Field(..., min_length=32)
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]

    # Database
    DATABASE_URL: PostgresDsn
    DATABASE_POOL_SIZE: int = Field(default=20, ge=1, le=100)
    DATABASE_MAX_OVERFLOW: int = Field(default=10, ge=0, le=50)
    DATABASE_POOL_TIMEOUT: int = Field(default=30, ge=5, le=120)
    DATABASE_ECHO: bool = False

    # Redis
    REDIS_URL: RedisDsn = "redis://localhost:6379/0"
    REDIS_MAX_CONNECTIONS: int = Field(default=50, ge=1, le=500)

    # Celery
    CELERY_BROKER_URL: RedisDsn = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: RedisDsn = "redis://localhost:6379/2"
    CELERY_TASK_SERIALIZER: str = "json"
    CELERY_RESULT_SERIALIZER: str = "json"
    CELERY_ACCEPT_CONTENT: list[str] = ["json"]
    CELERY_TIMEZONE: str = "UTC"

    # JWT
    JWT_SECRET_KEY: str = Field(..., min_length=32)
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, ge=1, le=1440)
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7, ge=1, le=90)

    # Shopify
    SHOPIFY_API_KEY: str = ""
    SHOPIFY_API_SECRET: str = ""
    SHOPIFY_SCOPES: str = "read_products,write_products,read_content,write_content"
    SHOPIFY_APP_URL: str = ""
    SHOPIFY_WEBHOOK_HMAC_SECRET: str = ""

    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"
    OPENAI_MAX_TOKENS: int = Field(default=4000, ge=256, le=128000)
    OPENAI_TEMPERATURE: float = Field(default=0.1, ge=0.0, le=2.0)

    # Stripe
    STRIPE_SECRET_KEY: str = ""
    STRIPE_PUBLISHABLE_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""
    STRIPE_PRICE_ID_MONTHLY: str = ""
    STRIPE_PRICE_ID_YEARLY: str = ""

    # Security
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]
    RATE_LIMIT_PER_MINUTE: int = Field(default=60, ge=1, le=10000)
    RATE_LIMIT_PER_HOUR: int = Field(default=1000, ge=1, le=1000000)
    ENCRYPTION_KEY: str = Field(..., min_length=32)

    # Scraper
    SCRAPER_PROXY_URL: str | None = None
    SCRAPER_USER_AGENT: str = "HaltSKU/1.0 (Product Recall Monitor)"
    SCRAPER_TIMEOUT: int = Field(default=30, ge=5, le=300)
    SCRAPER_MAX_RETRIES: int = Field(default=3, ge=0, le=10)
    SCRAPER_CONCURRENT_REQUESTS: int = Field(default=10, ge=1, le=100)

    # Matching
    MATCHING_EXACT_THRESHOLD: float = Field(default=0.95, ge=0.0, le=1.0)
    MATCHING_FUZZY_THRESHOLD: float = Field(default=0.75, ge=0.0, le=1.0)
    MATCHING_EMBEDDING_THRESHOLD: float = Field(default=0.85, ge=0.0, le=1.0)
    MATCHING_BATCH_SIZE: int = Field(default=1000, ge=1, le=100000)
    MATCHING_MAX_WORKERS: int = Field(default=4, ge=1, le=32)

    # Monitoring
    SENTRY_DSN: str | None = None
    PROMETHEUS_ENABLED: bool = True
    OPENTELEMETRY_ENDPOINT: str | None = None

    # Storage
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_S3_BUCKET: str = "haltsku-recall-documents"
    AWS_REGION: str = "us-east-1"

    # Email (SendGrid)
    SENDGRID_API_KEY: str = ""
    SENDGRID_FROM_EMAIL: str = "notifications@haltsku.com"

    @field_validator("ALLOWED_HOSTS", mode="before")
    @classmethod
    def parse_allowed_hosts(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            return [h.strip() for h in v.split(",") if h.strip()]
        return v

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v

    @field_validator("CELERY_ACCEPT_CONTENT", mode="before")
    @classmethod
    def parse_accept_content(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def database_url_sync(self) -> str:
        return str(self.DATABASE_URL).replace("+asyncpg", "")

    @property
    def database_url_async(self) -> str:
        return str(self.DATABASE_URL)

    @property
    def redis_max_connections(self) -> int:
        return self.REDIS_MAX_CONNECTIONS

    @property
    def shopify_scopes_list(self) -> list[str]:
        return [s.strip() for s in self.SHOPIFY_SCOPES.split(",")]


@lru_cache
def get_settings() -> Settings:
    """Cached singleton for application settings."""
    return Settings()
