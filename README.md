# HaltSKU — Automatic Product Recall Detection for E-Commerce

**Stop selling recalled products. HaltSKU monitors 7 government recall databases and automatically matches them against your Shopify catalog — so you don't have to.**

---

## Table of Contents

- [Quick Start](#quick-start)
- [Authentication](#authentication)
- [API Reference](#api-reference)
- [Pricing](#pricing)
- [Data Sources](#data-sources)
- [Webhook Events](#webhook-events)
- [Error Handling](#error-handling)
- [SDKs & Libraries](#sdks--libraries)
- [Links](#links)

---

## Quick Start

Get from zero to your first recall check in under 2 minutes.

```bash
# 1. Register
curl -X POST https://api.haltsku.com/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "you@company.com",
    "password": "securepassword123",
    "full_name": "Jane Smith",
    "organization_name": "Acme E-Commerce"
  }'

# 2. Save your tokens from the response, then login
curl -X POST https://api.haltsku.com/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "you@company.com",
    "password": "securepassword123"
  }'

# 3. Connect your Shopify store
curl -X POST https://api.haltsku.com/api/v1/stores \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "shopify_domain": "your-store.myshopify.com",
    "shopify_access_token": "shpat_xxxxxxxxxxxxxxxx"
  }'

# 4. Check a product against all active recalls
curl -X POST https://api.haltsku.com/api/v1/matches/check \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "store_id": "<STORE_ID>",
    "product_title": "Kids Toy Car Set",
    "product_upc": "012345678901",
    "product_gtin": "00123456789012"
  }'
```

---

## Authentication

HaltSKU uses **JWT Bearer tokens**. Access tokens expire after 30 minutes; refresh tokens last 7 days.

### Get a Token

```bash
curl -X POST https://api.haltsku.com/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "you@company.com", "password": "securepassword123"}'
```

Response:

```json
{
  "user": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "email": "you@company.com",
    "full_name": "Jane Smith",
    "role": "owner",
    "is_active": true,
    "is_verified": false,
    "organization_id": "660e8400-e29b-41d4-a716-446655440001",
    "created_at": "2026-01-15T10:30:00Z"
  },
  "tokens": {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "expires_in": 1800
  }
}
```

### Use the Token

Include the `Authorization` header in all requests:

```
Authorization: Bearer <ACCESS_TOKEN>
```

### Refresh an Expired Token

```bash
curl -X POST https://api.haltsku.com/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "eyJhbGciOiJIUzI1NiIs..."}'
```

### Create an API Key (for server-to-server)

```bash
curl -X POST https://api.haltsku.com/api/v1/auth/api-keys \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name": "CI Pipeline", "permissions": ["read", "check"]}'
```

---

## API Reference

Base URL: `https://api.haltsku.com/api/v1`

All endpoints return JSON. Paginated endpoints use this envelope:

```json
{
  "items": [],
  "total": 100,
  "page": 1,
  "page_size": 50,
  "total_pages": 2,
  "has_next": true,
  "has_previous": false
}
```

---

### Auth

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Create account + organization |
| POST | `/auth/login` | Authenticate, get tokens |
| POST | `/auth/refresh` | Refresh access token |
| GET | `/auth/me` | Get current user |
| POST | `/auth/api-keys` | Create API key |
| GET | `/auth/shopify` | Initiate Shopify OAuth |
| GET | `/auth/shopify/callback` | OAuth callback |

#### Register

```bash
curl -X POST https://api.haltsku.com/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "you@company.com",
    "password": "securepassword123",
    "full_name": "Jane Smith",
    "organization_name": "Acme E-Commerce"
  }'
```

#### Login

```bash
curl -X POST https://api.haltsku.com/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "you@company.com",
    "password": "securepassword123"
  }'
```

#### Refresh Token

```bash
curl -X POST https://api.haltsku.com/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "eyJhbGciOiJIUzI1NiIs..."}'
```

#### Get Current User

```bash
curl https://api.haltsku.com/api/v1/auth/me \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

### Stores

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/stores` | List stores |
| POST | `/stores` | Connect a store |
| GET | `/stores/{store_id}` | Get store details |
| PATCH | `/stores/{store_id}` | Update store settings |
| DELETE | `/stores/{store_id}` | Disconnect store |

#### List Stores

```bash
curl "https://api.haltsku.com/api/v1/stores?page=1&page_size=50" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Response:

```json
{
  "items": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "shopify_domain": "acme-store.myshopify.com",
      "store_name": "Acme Store",
      "status": "active",
      "is_active": true,
      "product_count": 1243,
      "last_sync_at": "2026-07-14T08:00:00Z",
      "sync_status": "completed",
      "organization_id": "660e8400-e29b-41d4-a716-446655440001",
      "created_at": "2026-01-15T10:30:00Z"
    }
  ],
  "total": 1,
  "page": 1,
  "page_size": 50,
  "total_pages": 1,
  "has_next": false,
  "has_previous": false
}
```

#### Connect a Store

```bash
curl -X POST https://api.haltsku.com/api/v1/stores \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "shopify_domain": "your-store.myshopify.com",
    "shopify_access_token": "shpat_xxxxxxxxxxxxxxxx"
  }'
```

#### Disconnect a Store

```bash
curl -X DELETE https://api.haltsku.com/api/v1/stores/550e8400-e29b-41d4-a716-446655440000 \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

### Products

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/products` | List products (paginated, filterable) |
| GET | `/products/{product_id}` | Get product details |
| PATCH | `/products/{product_id}` | Update product |
| DELETE | `/products/{product_id}` | Soft-delete product |

#### List Products

```bash
curl "https://api.haltsku.com/api/v1/products?page=1&page_size=50&status=active&is_recalled=false" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Query parameters:

| Param | Type | Description |
|-------|------|-------------|
| `store_id` | UUID | Filter by store |
| `search` | string | Search title, vendor, brand, or SKU |
| `status` | string | `active`, `draft`, `archived` |
| `is_recalled` | bool | Filter by recall status |
| `page` | int | Page number (default: 1) |
| `page_size` | int | Items per page (default: 50, max: 200) |

Response item fields:

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "shopify_product_id": "8284521376512",
  "title": "Kids Toy Car Set",
  "vendor": "Acme Toys",
  "product_type": "Toys & Games",
  "status": "active",
  "tags": ["toy", "kids"],
  "images": [],
  "url": "https://acme-store.myshopify.com/products/toy-car-set",
  "gtin": "00123456789012",
  "upc": "012345678901",
  "ean": "5901234123457",
  "asin": "B09V3KXJPB",
  "sku": "TOY-CAR-001",
  "model_number": "TC-2000",
  "manufacturer": "Acme Toys Inc.",
  "brand": "Acme",
  "is_recalled": false,
  "recall_tag": null,
  "store_id": "660e8400-e29b-41d4-a716-446655440001",
  "variants": [],
  "created_at": "2026-01-15T10:30:00Z"
}
```

---

### Recalls

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/recalls` | List recall records |
| GET | `/recalls/{recall_id}` | Get recall details |

#### List Recalls

```bash
curl "https://api.haltsku.com/api/v1/recalls?country=US&risk_level=high&is_active=true" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Query parameters:

| Param | Type | Description |
|-------|------|-------------|
| `search` | string | Search title, brand, manufacturer, recall number |
| `country` | string | Country code: `US`, `EU`, `CA`, `AU`, `UK` |
| `risk_level` | string | `high`, `medium`, `low` |
| `brand` | string | Filter by brand name |
| `is_active` | bool | Filter active recalls (default: `true`) |
| `page` | int | Page number |
| `page_size` | int | Items per page |

Response item fields:

```json
{
  "id": "770e8400-e29b-41d4-a716-446655440002",
  "source_id": "880e8400-e29b-41d4-a716-446655440003",
  "recall_number": "CPSC-2026-0421",
  "title": "Toy Car Set - Choking Hazard",
  "description": "The toy car set contains small parts that pose a choking hazard...",
  "brand": "Acme",
  "manufacturer": "Acme Toys Inc.",
  "product_name": "Toy Car Set",
  "hazard": "Choking hazard",
  "risk_level": "high",
  "category": "Toys",
  "model_numbers": ["TC-2000", "TC-2001"],
  "upc_codes": ["012345678901"],
  "gtin_codes": ["00123456789012"],
  "ean_codes": [],
  "asin_codes": [],
  "sku_codes": [],
  "recalled_at": "2026-07-10T00:00:00Z",
  "source_url": "https://www.cpsc.gov/Recalls/2026/acme-toy-car",
  "images": [],
  "corrective_action": "Stop using immediately. Contact manufacturer for refund.",
  "country_id": "990e8400-e29b-41d4-a716-446655440004",
  "is_active": true,
  "confidence_score": 1.0,
  "language": "en",
  "created_at": "2026-07-10T12:00:00Z"
}
```

---

### Matching

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/matches/check` | Check a product against all recalls |
| GET | `/matches` | List matching results |
| POST | `/matches/{match_id}/action` | Take action on a match |

#### Check a Product

```bash
curl -X POST https://api.haltsku.com/api/v1/matches/check \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "store_id": "660e8400-e29b-41d4-a716-446655440001",
    "product_title": "Kids Toy Car Set",
    "product_vendor": "Acme Toys",
    "product_upc": "012345678901",
    "product_gtin": "00123456789012",
    "product_sku": "TOY-CAR-001",
    "product_model": "TC-2000"
  }'
```

You can also pass `product_id` (UUID) instead of individual fields for a check against a known product.

Response:

```json
{
  "product_id": "550e8400-e29b-41d4-a716-446655440000",
  "matches_found": 1,
  "matches": [
    {
      "id": "aa0e8400-e29b-41d4-a716-446655440005",
      "product_id": "550e8400-e29b-41d4-a716-446655440000",
      "recall_record_id": "770e8400-e29b-41d4-a716-446655440002",
      "store_id": "660e8400-e29b-41d4-a716-446655440001",
      "confidence_score": 0.97,
      "matching_stage": "identifier",
      "status": "pending",
      "match_details": {
        "matched_identifiers": {"upc": true, "gtin": true, "model": true},
        "title_similarity": 0.89
      },
      "matched_identifiers": {"upc": "012345678901", "gtin": "00123456789012"},
      "score_breakdown": {
        "identifier": 0.40,
        "fuzzy_text": 0.18,
        "token_overlap": 0.14,
        "manufacturer": 0.13,
        "embedding": 0.09
      },
      "matched_at": "2026-07-14T10:30:00Z",
      "recall_title": "Toy Car Set - Choking Hazard",
      "recall_number": "CPSC-2026-0421",
      "risk_level": "high"
    }
  ],
  "checked_at": "2026-07-14T10:30:00Z"
}
```

#### List Matching Results

```bash
curl "https://api.haltsku.com/api/v1/matches?status=pending&min_confidence=0.75" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Query parameters:

| Param | Type | Description |
|-------|------|-------------|
| `store_id` | UUID | Filter by store |
| `status` | string | `pending`, `confirmed`, `false_positive` |
| `min_confidence` | float | Minimum confidence score (0.0 - 1.0) |
| `page` | int | Page number |
| `page_size` | int | Items per page |

#### Take Action on a Match

```bash
curl -X POST https://api.haltsku.com/api/v1/matches/aa0e8400-e29b-41d4-a716-446655440005/action \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "tag_product",
    "notes": "Tagged for review by compliance team"
  }'
```

Available `action_type` values:

| Action | Effect |
|--------|--------|
| `tag_product` | Adds recall tag, marks match confirmed |
| `hide_product` | Hides product in Shopify, marks match confirmed |
| `archive_product` | Archives product, marks match confirmed |
| `dismiss` | Marks match as false positive |
| `mark_false_positive` | Marks match as false positive |

Response:

```json
{
  "id": "bb0e8400-e29b-41d4-a716-446655440006",
  "matching_result_id": "aa0e8400-e29b-41d4-a716-446655440005",
  "action_type": "tag_product",
  "action_details": {"notes": "Tagged for review by compliance team"},
  "is_success": true,
  "error_message": null,
  "performed_at": "2026-07-14T10:35:00Z"
}
```

---

### Dashboard

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/dashboard` | Summary statistics |
| GET | `/dashboard/activity` | Recent matching activity |

#### Get Dashboard Stats

```bash
curl "https://api.haltsku.com/api/v1/dashboard?store_id=<STORE_ID>" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Response:

```json
{
  "total_stores": 2,
  "total_products": 4521,
  "total_recalled_products": 3,
  "total_matches": 47,
  "pending_matches": 12,
  "active_recalls": 1893,
  "new_recalls_30d": 142
}
```

#### Get Activity Feed

```bash
curl "https://api.haltsku.com/api/v1/dashboard/activity?days=30" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

### Search

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/search` | Global search across products and recalls |

```bash
curl "https://api.haltsku.com/api/v1/search?q=toy+car&entity_type=all" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Query parameters:

| Param | Type | Description |
|-------|------|-------------|
| `q` | string | Search query (1-500 chars) |
| `entity_type` | string | `all`, `products`, or `recalls` |
| `page` | int | Page number |
| `page_size` | int | Items per page |

---

### Admin

> Admin endpoints require the `admin` role. These are for platform operators only.

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/admin/sources` | List recall data sources |
| POST | `/admin/ingest/{source}` | Trigger ingestion for a source |
| POST | `/admin/ingest/all` | Trigger all source ingestion |
| POST | `/admin/match/{store_id}` | Trigger matching for a store |
| POST | `/admin/sync/{store_id}` | Trigger product sync for a store |
| POST | `/admin/embeddings/{store_id}` | Trigger embedding generation |
| GET | `/admin/jobs` | List background jobs |

---

### Billing

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/billing/subscription` | Get current subscription |
| POST | `/billing/checkout` | Create Stripe checkout session |
| POST | `/billing/portal` | Create billing portal session |
| POST | `/billing/webhook` | Stripe webhook handler |

#### Get Subscription

```bash
curl https://api.haltsku.com/api/v1/billing/subscription \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

#### Create Checkout

```bash
curl -X POST "https://api.haltsku.com/api/v1/billing/checkout?plan=starter&billing_cycle=monthly" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

## Pricing

| Plan | Monthly API Calls | Price | Best For |
|------|-------------------|-------|----------|
| **Free** | 100 calls/mo | $0 | Evaluating the API, side projects |
| **Starter** | 10,000 calls/mo | $29/mo | Small stores, < 1,000 products |
| **Growth** | 100,000 calls/mo | $99/mo | Growing brands, multi-store |
| **Enterprise** | Custom | Contact us | High-volume, SLA, dedicated support |

All plans include:

- Access to all 7 government recall databases
- Multi-stage fuzzy + semantic matching engine
- Real-time Shopify webhook integration
- Dashboard and activity monitoring
- Email alerts for new recall matches

Need more? [Contact sales](mailto:sales@haltsku.com) for custom volume pricing.

---

## Data Sources

HaltSKU continuously scrapes and normalizes recall data from these government databases:

| Source | Country | Type | Update Frequency |
|--------|---------|------|------------------|
| **CPSC** (Consumer Product Safety Commission) | US | JSON API + RSS | Every 60 min |
| **FDA Food** (Food Recall Reports) | US | JSON API | Every 120 min |
| **FDA Drug** (Drug Recall Notices) | US | JSON API | Every 120 min |
| **FDA Device** (Medical Device Recalls) | US | JSON API | Every 120 min |
| **NHTSA** (National Highway Traffic Safety Administration) | US | JSON API | Every 60 min |
| **EU Safety Gate** (RAPEX) | EU | RSS | Every 60 min |
| **Health Canada** | CA | RSS | Every 60 min |
| **ACCC** (Australian Competition & Consumer Commission) | AU | RSS | Every 60 min |
| **UK OPSS** (Office for Product Safety & Standards) | UK | Atom | Every 60 min |

Each recall is normalized using GPT-4o to extract structured identifiers (UPC, GTIN, EAN, ASIN, model numbers, brand, manufacturer) and embedded into a vector database for semantic matching.

---

## Webhook Events

HaltSKU listens to these Shopify webhook topics to keep your product catalog in sync:

| Topic | Event |
|-------|-------|
| `products/create` | New product added to your Shopify store |
| `products/update` | Product details changed |
| `products/delete` | Product removed from Shopify |
| `app/uninstalled` | HaltSKU app uninstalled from store |

Webhooks are authenticated via HMAC-SHA256 using your `SHOPIFY_WEBHOOK_HMAC_SECRET`.

**Endpoint:** `POST https://api.haltsku.com/api/v1/webhooks/shopify`

All incoming webhooks are logged and processed asynchronously. Product syncs trigger automatic recall matching when new products are detected.

---

## Error Handling

All errors follow a consistent format:

```json
{
  "detail": "Human-readable error message"
}
```

### Common HTTP Status Codes

| Code | Meaning | Common Cause |
|------|---------|--------------|
| `200` | OK | Request succeeded |
| `201` | Created | Resource created (register, connect store) |
| `204` | No Content | Resource deleted |
| `400` | Bad Request | Invalid input, failed Shopify connection |
| `401` | Unauthorized | Missing or invalid token |
| `403` | Forbidden | Account deactivated or insufficient permissions |
| `404` | Not Found | Resource doesn't exist |
| `409` | Conflict | Duplicate (email already registered, store already connected) |
| `422` | Validation Error | Request body validation failed |
| `429` | Too Many Requests | Rate limit exceeded |
| `500` | Internal Server Error | Unexpected server error |

### Validation Error Example

```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    }
  ]
}
```

### Rate Limits

- **Free:** 10 requests/minute
- **Starter:** 100 requests/minute
- **Growth:** 500 requests/minute
- **Enterprise:** Custom

Rate limit headers are included in every response:

```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 97
X-RateLimit-Reset: 1752489600
```

---

## SDKs & Libraries

### Python

```python
import httpx

BASE_URL = "https://api.haltsku.com/api/v1"

# Login
resp = httpx.post(f"{BASE_URL}/auth/login", json={
    "email": "you@company.com",
    "password": "securepassword123"
})
token = resp.json()["tokens"]["access_token"]

headers = {"Authorization": f"Bearer {token}"}

# Check a product
resp = httpx.post(f"{BASE_URL}/matches/check", headers=headers, json={
    "store_id": "660e8400-e29b-41d4-a716-446655440001",
    "product_title": "Kids Toy Car Set",
    "product_upc": "012345678901"
})

for match in resp.json()["matches"]:
    print(f"Recall: {match['recall_title']} (confidence: {match['confidence_score']})")
```

### Node.js

```javascript
const BASE = "https://api.haltsku.com/api/v1";

// Login
const loginRes = await fetch(`${BASE}/auth/login`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ email: "you@company.com", password: "securepassword123" }),
});
const { tokens } = await loginRes.json();

// Check a product
const checkRes = await fetch(`${BASE}/matches/check`, {
  method: "POST",
  headers: {
    "Content-Type": "application/json",
    Authorization: `Bearer ${tokens.access_token}`,
  },
  body: JSON.stringify({
    store_id: "660e8400-e29b-41d4-a716-446655440001",
    product_title: "Kids Toy Car Set",
    product_upc: "012345678901",
  }),
});

const { matches } = await checkRes.json();
matches.forEach((m) => console.log(`${m.recall_title} (${m.confidence_score})`));
```

### Ruby

```ruby
require "net/http"
require "json"

base = "https://api.haltsku.com/api/v1"

# Login
login = Net::HTTP.post(
  URI("#{base}/auth/login"),
  { email: "you@company.com", password: "securepassword123" }.to_json,
  "Content-Type" => "application/json"
)
token = JSON.parse(login.body)["tokens"]["access_token"]

# Check a product
check = Net::HTTP.post(
  URI("#{base}/matches/check"),
  {
    store_id: "660e8400-e29b-41d4-a716-446655440001",
    product_title: "Kids Toy Car Set",
    product_upc: "012345678901"
  }.to_json,
  "Content-Type" => "application/json",
  "Authorization" => "Bearer #{token}"
)

matches = JSON.parse(check.body)["matches"]
matches.each { |m| puts "#{m['recall_title']} (#{m['confidence_score']})" }
```

---

## Links

| Resource | URL |
|----------|-----|
| API Base URL | `https://api.haltsku.com/api/v1` |
| Interactive API Docs | `https://api.haltsku.com/docs` |
| OpenAPI Schema | `https://api.haltsku.com/openapi.json` |
| Status Page | `https://status.haltsku.com` |
| Support | `mailto:support@haltsku.com` |
| GitHub | `https://github.com/haltsku` |

---

## Matching Engine

HaltSKU uses a 5-stage weighted scoring system to match products against recalls:

| Stage | Weight | Method |
|-------|--------|--------|
| **Identifier Match** | 40% | Exact UPC, GTIN, EAN, ASIN, or model number |
| **Fuzzy Text** | 20% | RapidFuzz (ratio, partial_ratio, token_sort, token_set) |
| **Token Overlap** | 15% | Jaccard similarity + safety-term bonus |
| **Manufacturer** | 15% | Normalized name matching + fuzzy score |
| **Semantic Embedding** | 10% | Cosine similarity via pgvector |

**Confidence thresholds:**

- Exact match: >= 0.95
- Fuzzy match: >= 0.75
- Embedding similarity: >= 0.85

---

## License

Proprietary. All rights reserved.
