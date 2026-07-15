"""
Enum definitions for the application.
"""

from __future__ import annotations

import enum


class Environment(str, enum.Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class UserRole(str, enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MANAGER = "manager"
    MEMBER = "member"
    VIEWER = "viewer"


class StoreStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    DISCONNECTED = "disconnected"


class ProductStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    ARCHIVED = "archived"
    HIDDEN = "hidden"
    RECALLED = "recalled"


class MatchStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FALSE_POSITIVE = "false_positive"
    UNDER_REVIEW = "under_review"
    ESCALATED = "escalated"


class MatchStage(str, enum.Enum):
    EXACT_IDENTIFIER = "exact_identifier"
    FUZZY_TEXT = "fuzzy_text"
    TOKEN_NORMALIZATION = "token_normalization"
    MANUFACTURER = "manufacturer"
    SEMANTIC_EMBEDDING = "semantic_embedding"
    HUMAN_REVIEW = "human_review"


class RiskLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecallSource(str, enum.Enum):
    CPSC = "cpsc"
    EU_SAFETY_GATE = "eu_safety_gate"
    HEALTH_CANADA = "health_canada"
    ACCC = "accc"
    UK_OPSS = "uk_opss"
    FDA = "fda"
    NHTSA = "nhtsa"
    USDA = "usda"
    OTHER = "other"


class AlertType(str, enum.Enum):
    NEW_MATCH = "new_match"
    CONFIRMED_MATCH = "confirmed_match"
    RISK_ESCALATION = "risk_escalation"
    SYNC_COMPLETE = "sync_complete"
    SYNC_FAILED = "sync_failed"
    BILLING_ISSUE = "billing_issue"


class MerchantAction(str, enum.Enum):
    TAG_PRODUCT = "tag_product"
    HIDE_PRODUCT = "hide_product"
    ARCHIVE_PRODUCT = "archive_product"
    DISMISS = "dismiss"
    MARK_FALSE_POSITIVE = "mark_false_positive"
    REQUEST_REVIEW = "request_review"


class SubscriptionStatus(str, enum.Enum):
    TRIALING = "trialing"
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    UNPAID = "unpaid"
    PAUSED = "paused"


class PlanType(str, enum.Enum):
    FREE = "free"
    STARTER = "starter"
    GROWTH = "growth"
    ENTERPRISE = "enterprise"


class JobStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"
    RETRYING = "retrying"


class DataType(str, enum.Enum):
    RSS = "rss"
    JSON_API = "json_api"
    XML = "xml"
    CSV = "csv"
    HTML = "html"
    PDF = "pdf"
    ZIP = "zip"
