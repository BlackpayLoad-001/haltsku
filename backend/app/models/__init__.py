"""
Models package - exports all SQLAlchemy models for Alembic discovery.
"""

from backend.app.models.base import BaseModel
from backend.app.models.enums import (
    AlertType,
    DataType,
    Environment,
    JobStatus,
    MatchStage,
    MatchStatus,
    MerchantAction,
    PlanType,
    ProductStatus,
    RecallSource,
    RiskLevel,
    StoreStatus,
    SubscriptionStatus,
    UserRole,
)
from backend.app.models.user import ApiKey, Organization, User
from backend.app.models.store import OAuthToken, Store
from backend.app.models.product import (
    Collection,
    Product,
    ProductCollection,
    ProductVariant,
)
from backend.app.models.recall import (
    Country,
    Hazard,
    Jurisdiction,
    RawRecallDocument,
    RecallCategory,
    RecallImage,
    RecallRecord,
    RecallSource as RecallSourceModel,
)
from backend.app.models.matching import (
    Alert,
    AuditLog,
    MatchingResult,
    MerchantAction,
)
from backend.app.models.system import (
    ApiUsageLog,
    FeatureFlag,
    JobMetadata,
    Notification,
    RateLimit,
    SystemConfig,
    WebhookLog,
)

__all__ = [
    "BaseModel",
    "Environment",
    "UserRole",
    "StoreStatus",
    "ProductStatus",
    "MatchStatus",
    "MatchStage",
    "RiskLevel",
    "RecallSource",
    "AlertType",
    "MerchantAction",
    "SubscriptionStatus",
    "PlanType",
    "JobStatus",
    "DataType",
    "Organization",
    "User",
    "ApiKey",
    "Store",
    "OAuthToken",
    "Product",
    "ProductVariant",
    "Collection",
    "ProductCollection",
    "Country",
    "Jurisdiction",
    "RecallSourceModel",
    "RawRecallDocument",
    "RecallCategory",
    "Hazard",
    "RecallRecord",
    "RecallImage",
    "MatchingResult",
    "MerchantAction",
    "Alert",
    "AuditLog",
    "Notification",
    "WebhookLog",
    "ApiUsageLog",
    "RateLimit",
    "FeatureFlag",
    "SystemConfig",
    "JobMetadata",
]
