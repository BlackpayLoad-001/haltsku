# RapidAPI Listing Configuration: HaltSKU

---

## 1. API Title

**HaltSKU - Product Recall Detection API**

---

## 2. Description

**Automatic product recall monitoring for e-commerce businesses.** HaltSKU scans 7 major government recall databases — CPSC (US Consumer Product Safety), FDA (US Food & Drug Administration), NHTSA (US National Highway Traffic Safety), EU Safety Gate (RAPEX), Health Canada, ACCC (Australian Competition & Consumer Commission), and UK OPSS (Office for Product Safety & Standards) — using AI-powered semantic matching to detect whether any product in your catalog has been recalled. Stop manually checking government websites. HaltSKU automates the entire compliance workflow so you can focus on selling.

**Built for Shopify merchants, e-commerce platforms, and compliance teams.** Whether you run a single Shopify store or manage thousands of SKUs across multiple marketplaces, HaltSKU gives you the confidence that no recalled product slips through. Our API accepts product names, descriptions, model numbers, or manufacturer info and returns matched recalls with severity ratings, affected regions, and recommended actions. Integration takes minutes, not days.

**Never sell a recalled product again.** Real-time alerts notify you the moment a new recall matches your inventory. Semantic matching means we find recalls even when your product title doesn't exactly match the government database entry — partial model numbers, brand name variations, and category-level matches are all handled. One-click webhook integration pushes alerts directly to your store, inventory system, or Slack channel.

---

## 3. Categories

- **E-Commerce**
- **Data Analytics**
- **Safety & Compliance**

---

## 4. Pricing Tiers

| Plan | Price | Quota | Rate Limit |
|------|-------|-------|------------|
| Free | $0/mo | 100 API calls/mo | 10/min |
| Starter | $29/mo | 10,000 API calls/mo | 60/min |
| Growth | $99/mo | 100,000 API calls/mo | 300/min |
| Enterprise | Custom | Unlimited | Custom |

### Free Plan — $0/month

Perfect for evaluating HaltSKU and checking a small product catalog. Includes 100 API calls per month with access to all 7 government databases and full semantic matching. No credit card required.

- 100 API calls/month
- 10 requests/minute rate limit
- All 7 government databases
- AI-powered semantic matching
- JSON response format
- Community support

### Starter Plan — $29/month

Ideal for small Shopify merchants and individual store owners. With 10,000 API calls per month, you can check your entire catalog weekly and still have calls remaining for ad-hoc lookups.

- 10,000 API calls/month
- 60 requests/minute rate limit
- All 7 government databases
- AI-powered semantic matching
- Webhook support for real-time alerts
- Email support

### Growth Plan — $99/month

Built for growing e-commerce brands and small platforms managing large SKU counts. 100,000 calls per month supports daily automated scans of thousands of products plus real-time checkouts.

- 100,000 API calls/month
- 300 requests/minute rate limit
- All 7 government databases
- AI-powered semantic matching
- Webhook support with retry logic
- Priority support with 24-hour SLA
- Dashboard with recall match analytics

### Enterprise Plan — Custom Pricing

For large e-commerce platforms, marketplaces, and compliance teams requiring unlimited volume, dedicated infrastructure, and custom SLAs.

- Unlimited API calls
- Custom rate limits
- Dedicated API keys
- SLA-backed uptime guarantees
- SSO and team management
- Custom webhook integrations
- Dedicated account manager
- Onboarding and integration support

---

## 5. Key Endpoints

### POST /auth/register

Create a new API account.

**Request Body:**

```json
{
  "email": "you@example.com",
  "password": "your_secure_password",
  "name": "Your Name"
}
```

**Response:**

```json
{
  "status": "success",
  "data": {
    "id": "usr_abc123",
    "email": "you@example.com",
    "api_key": "hk_live_xxxxxxxxxxxxxxxx",
    "created_at": "2026-01-15T10:30:00Z"
  }
}
```

**curl Example:**

```bash
curl -X POST https://haltsku.p.rapidapi.com/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"your_secure_password","name":"Your Name"}'
```

---

### POST /auth/login

Authenticate and receive a session token.

**Request Body:**

```json
{
  "email": "you@example.com",
  "password": "your_secure_password"
}
```

**Response:**

```json
{
  "status": "success",
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_at": "2026-01-15T11:30:00Z",
    "api_key": "hk_live_xxxxxxxxxxxxxxxx"
  }
}
```

**curl Example:**

```bash
curl -X POST https://haltsku.p.rapidapi.com/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"your_secure_password"}'
```

---

### POST /matches/check

**The core endpoint.** Check a product against all 7 government recall databases. Returns matches with confidence scores, severity ratings, and affected regions.

**Request Body:**

```json
{
  "query": "ikea malm 6 drawer dresser",
  "product_name": "IKEA MALM 6-Drawer Dresser",
  "manufacturer": "IKEA",
  "model_number": "402.123.45",
  "category": "furniture",
  "country": "US"
}
```

**Response:**

```json
{
  "status": "success",
  "data": {
    "query_id": "qry_xyz789",
    "matches_found": 2,
    "matches": [
      {
        "id": "recall_12345",
        "source": "CPSC",
        "title": "IKEA Recalls MALM Chests and Dressers Due to Tip-Over Hazard",
        "severity": "high",
        "confidence_score": 0.96,
        "recall_date": "2016-11-21",
        "affected_regions": ["US"],
        "affected_products": ["MALM 3-drawer", "MALM 6-drawer", "MALM 8-drawer", "HEMNES 8-drawer"],
        "hazard": "Tip-over and entrapment hazard",
        "description": "The chests and dressers are unstable if not anchored to the wall, posing tip-over and entrapment hazards.",
        "remedy": "Consumers should immediately stop using any recalled chest or dresser that is not properly anchored to the wall.",
        "recall_url": "https://www.cpsc.gov/Recalls/2016/ikea-recalls-malm-chests-and-dressers",
        "matched_fields": ["manufacturer", "product_name", "model_number"],
        "source_database_url": "https://www.cpsc.gov/cgi-bin/CPSCUpcWS/CPSCUpcSvc.asmx/getRecallByWord"
      },
      {
        "id": "recall_12399",
        "source": "CPSC",
        "title": "IKEA Expands Recall of Dressers Due to Tip-Over Hazard",
        "severity": "high",
        "confidence_score": 0.82,
        "recall_date": "2017-05-03",
        "affected_regions": ["US"],
        "affected_products": ["MALM 6-drawer", "MALM 8-drawer"],
        "hazard": "Tip-over and entrapment hazard",
        "description": "IKEA has expanded its recall to include additional MALM chests and dressers.",
        "remedy": "Consumers should immediately stop using any recalled chest or dresser that is not properly anchored to the wall.",
        "recall_url": "https://www.cpsc.gov/Recalls/2017/ikea-expands-recall-of-dressers",
        "matched_fields": ["manufacturer", "product_name"],
        "source_database_url": "https://www.cpsc.gov/cgi-bin/CPSCUpcWS/CPSCUpcSvc.asmx/getRecallByWord"
      }
    ],
    "checked_databases": ["CPSC", "FDA", "NHTSA", "EU_Safety_Gate", "Health_Canada", "ACCC", "UK_OPSS"],
    "checked_at": "2026-01-15T10:30:00Z",
    "response_time_ms": 342
  }
}
```

**curl Example:**

```bash
curl -X POST https://haltsku.p.rapidapi.com/matches/check \
  -H "Content-Type: application/json" \
  -H "X-API-Key: hk_live_xxxxxxxxxxxxxxxx" \
  -d '{
    "query": "ikea malm 6 drawer dresser",
    "product_name": "IKEA MALM 6-Drawer Dresser",
    "manufacturer": "IKEA",
    "model_number": "402.123.45",
    "category": "furniture",
    "country": "US"
  }'
```

**Batch Check (multiple products):**

```bash
curl -X POST https://haltsku.p.rapidapi.com/matches/check \
  -H "Content-Type: application/json" \
  -H "X-API-Key: hk_live_xxxxxxxxxxxxxxxx" \
  -d '{
    "products": [
      {"product_name": "Fisher-Price Rock 'n Play", "manufacturer": "Fisher-Price", "category": "baby"},
      {"product_name": "Samsung Galaxy Note 7", "manufacturer": "Samsung", "category": "electronics"},
      {"product_name": "Graco car seat", "manufacturer": "Graco", "category": "automotive"}
    ]
  }'
```

---

### GET /recalls

Browse and search the full recall database. Filter by source, severity, date range, or keyword.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `source` | string | No | Filter by database: CPSC, FDA, NHTSA, EU_Safety_Gate, Health_Canada, ACCC, UK_OPSS |
| `severity` | string | No | Filter by severity: low, medium, high, critical |
| `keyword` | string | No | Search recalls by keyword |
| `date_from` | string | No | Recall date start (ISO 8601) |
| `date_to` | string | No | Recall date end (ISO 8601) |
| `page` | integer | No | Page number (default: 1) |
| `limit` | integer | No | Results per page (default: 25, max: 100) |

**curl Example:**

```bash
curl -X GET "https://haltsku.p.rapidapi.com/recalls?source=CPSC&severity=high&keyword=tipping&date_from=2024-01-01&limit=10" \
  -H "X-API-Key: hk_live_xxxxxxxxxxxxxxxx"
```

**Response:**

```json
{
  "status": "success",
  "data": {
    "total_results": 847,
    "page": 1,
    "limit": 10,
    "recalls": [
      {
        "id": "recall_12345",
        "source": "CPSC",
        "title": "IKEA Recalls MALM Chests and Dressers Due to Tip-Over Hazard",
        "severity": "high",
        "recall_date": "2016-11-21",
        "affected_regions": ["US"],
        "hazard": "Tip-over and entrapment hazard"
      }
    ]
  }
}
```

---

### GET /dashboard

Retrieve usage statistics and recall match analytics for your account.

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `period` | string | No | Time period: day, week, month (default: month) |

**curl Example:**

```bash
curl -X GET "https://haltsku.p.rapidapi.com/dashboard?period=month" \
  -H "X-API-Key: hk_live_xxxxxxxxxxxxxxxx"
```

**Response:**

```json
{
  "status": "success",
  "data": {
    "usage": {
      "total_calls": 2847,
      "calls_remaining": 7153,
      "plan": "starter",
      "rate_limit": 60,
      "current_rate": 0,
      "reset_at": "2026-02-01T00:00:00Z"
    },
    "matches": {
      "total_checks": 2847,
      "matches_found": 34,
      "high_severity": 8,
      "medium_severity": 15,
      "low_severity": 11,
      "by_database": {
        "CPSC": 22,
        "FDA": 7,
        "NHTSA": 3,
        "EU_Safety_Gate": 1,
        "Health_Canada": 1,
        "ACCC": 0,
        "UK_OPSS": 0
      }
    },
    "recent_alerts": [
      {
        "query": "ikea malm dresser",
        "recall_id": "recall_12345",
        "severity": "high",
        "checked_at": "2026-01-15T10:30:00Z"
      }
    ]
  }
}
```

---

## 6. FAQ

### Q: How does the AI matching work? Does it just do exact string matching?

No. HaltSKU uses semantic similarity matching powered by NLP models. This means we match your product against recall database entries even when the names don't exactly match. For example, if you search "ikea malm dresser" and the recall database lists "IKEA MALM Chests and Dressers Due to Tip-Over Hazard," we'll return it as a high-confidence match. We also match on partial model numbers, brand variations, product categories, and manufacturer names.

### Q: Which government databases do you cover?

We currently scan 7 databases: CPSC (US Consumer Product Safety Commission), FDA (US Food & Drug Administration), NHTSA (US National Highway Traffic Safety Administration), EU Safety Gate (RAPEX), Health Canada, ACCC (Australian Competition & Consumer Commission), and UK OPSS (Office for Product Safety & Standards). We add new sources regularly based on customer requests.

### Q: What's the difference between confidence score and severity?

**Confidence score** (0.0–1.0) tells you how certain we are that the recalled product matches your query. A score of 0.95+ means it's almost certainly the same product. A score of 0.70–0.89 means it's a strong match but you should verify. Below 0.70, we're suggesting a related recall but aren't confident it's the exact product.

**Severity** (low, medium, high, critical) is the government agency's classification of the recall's danger level. Critical means stop using immediately. High means significant safety risk. Medium means moderate risk. Low means minor issue.

### Q: What happens when I hit my rate limit?

You'll receive a 429 Too Many Requests response with a `Retry-After` header telling you how many seconds to wait. Your plan's rate limit resets every 60 seconds. If you're on the Free plan (10/min), upgrade to Starter (60/min) or Growth (300/min) for higher throughput.

### Q: Do you store my product data?

We store minimal data to provide the service. Your API requests are logged with timestamps for usage tracking. Product queries are retained for 30 days to improve matching accuracy and then anonymized. We never sell your data. See our privacy policy for full details.

### Q: Can I set up automatic alerts when new recalls match my products?

Yes. Growth and Enterprise plans include webhook support. Configure a webhook URL in your dashboard and we'll POST a JSON payload to your endpoint the moment a new recall matches a previously checked product. Webhooks include retry logic with exponential backoff. You can also receive email alerts.

### Q: Is there a sandbox/test mode?

Yes. All API calls to `sandbox.haltsku.p.rapidapi.com` return mock data without consuming your quota. Use the sandbox key provided at registration to test integration before going live.

---

## 7. Error Codes

| Code | Status | Description |
|------|--------|-------------|
| 200 | OK | Request succeeded. Response body contains data. |
| 201 | Created | Resource created successfully (e.g., registration). |
| 400 | Bad Request | Missing required field or invalid JSON. Check your request body. |
| 401 | Unauthorized | Invalid or missing API key. Verify your `X-API-Key` header. |
| 403 | Forbidden | Your plan does not include access to this endpoint. Upgrade your plan. |
| 404 | Not Found | The requested resource does not exist. |
| 422 | Unprocessable Entity | Valid JSON but invalid data (e.g., invalid date format). Check field types. |
| 429 | Too Many Requests | Rate limit exceeded. Check `Retry-After` header for wait time. |
| 500 | Internal Server Error | Something went wrong on our side. Retry with exponential backoff. |
| 503 | Service Unavailable | Temporary maintenance or overload. Retry after a few minutes. |

**Error Response Format:**

```json
{
  "status": "error",
  "error": {
    "code": 429,
    "type": "RATE_LIMIT_EXCEEDED",
    "message": "You have exceeded your rate limit of 60 requests per minute.",
    "retry_after": 12
  }
}
```

---

## 8. Rate Limiting

### How It Works

HaltSKU enforces rate limits per API key to ensure fair usage and platform stability. Your limit is measured in **requests per minute** (RPM) and varies by plan:

| Plan | Rate Limit |
|------|------------|
| Free | 10 RPM |
| Starter | 60 RPM |
| Growth | 300 RPM |
| Enterprise | Custom |

### What Counts Toward Your Limit

- `POST /matches/check` — counts as **1 request**
- `GET /recalls` — counts as **1 request**
- `GET /dashboard` — counts as **1 request**
- `POST /auth/register` — does **not** count
- `POST /auth/login` — does **not** count

### How to Avoid Rate Limit Errors

1. **Batch your checks.** Use the batch endpoint to check multiple products in a single request instead of calling `/matches/check` individually.
2. **Cache results.** Recalls don't change frequently. Cache API responses for 24 hours on your side.
3. **Use webhooks.** Instead of polling for new recalls, let us push alerts to you via webhooks (Growth/Enterprise).
4. **Implement exponential backoff.** When you receive a 429, wait the number of seconds indicated in the `Retry-After` header before retrying.

### Rate Limit Headers

Every API response includes these headers so you can monitor your usage:

```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 42
X-RateLimit-Reset: 1705315860
```

| Header | Description |
|--------|-------------|
| `X-RateLimit-Limit` | Your plan's maximum requests per minute |
| `X-RateLimit-Remaining` | Requests remaining in the current window |
| `X-RateLimit-Reset` | Unix timestamp when the rate limit window resets |

### Exceeding Monthly Quota

If you exhaust your monthly call quota, you'll receive a 403 response with `quota_exceeded` error type. You can upgrade your plan at any time — quota is prorated for partial months.

---

## Quick Start Checklist

1. Sign up for a free RapidAPI account at rapidapi.com
2. Subscribe to HaltSKU on RapidAPI
3. Copy your API key from the "Header Parameters" tab
4. Register an account: `POST /auth/register`
5. Run your first check: `POST /matches/check`
6. Set up webhooks (Growth+) to get real-time alerts
7. Upgrade your plan as your catalog grows

---

*Generated for RapidAPI listing submission. Last updated: 2026-01-15*
