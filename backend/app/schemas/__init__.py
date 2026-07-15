"""
Pydantic schemas package for API request/response validation.
"""

from backend.app.schemas.auth import (
    ApiKeyCreate,
    ApiKeyResponse,
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
)
from backend.app.schemas.user import UserCreate, UserResponse, UserUpdate
from backend.app.schemas.store import StoreCreate, StoreResponse, StoreUpdate
from backend.app.schemas.product import (
    ProductCreate,
    ProductResponse,
    ProductVariantResponse,
    ProductUpdate,
)
from backend.app.schemas.recall import (
    RecallRecordCreate,
    RecallRecordResponse,
    RecallRecordUpdate,
)
from backend.app.schemas.matching import (
    MatchingResultResponse,
    MerchantActionCreate,
    MerchantActionResponse,
)
from backend.app.schemas.alert import AlertCreate, AlertResponse
from backend.app.schemas.common import (
    ErrorResponse,
    MessageResponse,
    PaginatedResponse,
    PaginationParams,
)
