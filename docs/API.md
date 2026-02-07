# HousingLens API Documentation

Base URL: `http://localhost:8000`

## Authentication

All `/api/v1/*` endpoints require an API key in the `X-API-Key` header:

```
X-API-Key: your-api-key-here
```

Webhook endpoints (`/webhooks/*`) optionally accept an `X-Webhook-Signature` header for HMAC-SHA256 verification.

---

## Endpoints

### Health Check

```
GET /health
```

**Response** `200 OK`

```json
{
  "status": "ok",
  "version": "0.1.0"
}
```

---

### Friction Scores

#### Calculate Friction Score

```
POST /api/v1/friction-scores
```

**Request Body**

```json
{
  "regulatory_topic": "Parking Requirements",
  "jurisdiction": "Denver, CO",
  "timeframe_months": 6
}
```

**Response** `200 OK`

```json
{
  "id": "a1b2c3d4-...",
  "regulatory_topic": "Parking Requirements",
  "jurisdiction": "Denver, CO",
  "state_code": "CO",
  "friction_score": 847.23,
  "query_frequency": 234,
  "mean_follow_ups": 2.8,
  "mean_satisfaction": 0.35,
  "jurisdiction_rank": 1,
  "national_rank": null,
  "estimated_time_hours": 18.4,
  "estimated_cost_per_project": 4600.0,
  "estimated_annual_industry_cost": 400200.0,
  "affected_projects_count": 87,
  "timeframe_start": "2025-08-07T00:00:00Z",
  "timeframe_end": "2026-02-07T00:00:00Z",
  "calculated_at": "2026-02-07T14:30:00Z"
}
```

#### Get Top Friction Scores

```
GET /api/v1/friction-scores/top?jurisdiction=Denver,%20CO&limit=10
```

**Query Parameters**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `jurisdiction` | string | null | Filter by jurisdiction |
| `limit` | int | 20 | Max results (1–100) |

**Response** `200 OK`

```json
[
  {
    "regulatory_topic": "Parking Requirements",
    "jurisdiction": "Denver, CO",
    "friction_score": 847.23,
    "jurisdiction_rank": 1,
    "estimated_annual_industry_cost": 2400000.0,
    "query_frequency": 234
  }
]
```

#### Get Specific Friction Score

```
GET /api/v1/friction-scores/{topic}/{jurisdiction}
```

Returns the most recently calculated friction score for the given topic and jurisdiction. Returns `404` if no score exists.

---

### Cost Estimation

```
GET /api/v1/cost-estimate/{topic}/{jurisdiction}?affected_projects=87&hourly_rate=250
```

**Query Parameters**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `affected_projects` | int | 1 | Number of projects |
| `hourly_rate` | float | 250.0 | Consultant hourly rate |

**Response** `200 OK`

```json
{
  "estimate": {
    "regulatory_topic": "Parking Requirements",
    "jurisdiction": "Denver, CO",
    "hours_per_project": 18.4,
    "cost_per_project": 4600.0,
    "affected_projects": 87,
    "annual_industry_cost": 400200.0,
    "hourly_rate": 250.0,
    "methodology_notes": "Base hours: 12h ..."
  },
  "summary": "Parking Requirements in Denver, CO: Estimated 18.4h per project at $250/hr ($4,600/project). Estimated industry time cost: $400.2K annually across 87 projects."
}
```

---

### Trend Alerts

#### List Active Alerts

```
GET /api/v1/trends/alerts?jurisdiction=Denver,%20CO&severity=high&limit=20
```

**Query Parameters**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `jurisdiction` | string | null | Filter by jurisdiction |
| `severity` | string | null | Filter by severity (low/medium/high/critical) |
| `limit` | int | 50 | Max results (1–200) |

**Response** `200 OK`

```json
[
  {
    "id": "e5f6g7h8-...",
    "alert_type": "EMERGING_TREND",
    "severity": "high",
    "topic": "Inclusionary Zoning",
    "jurisdiction": "Denver, CO",
    "query_increase_pct": 180.5,
    "title": "Emerging trend: Inclusionary Zoning in Denver, CO — 181% increase",
    "created_at": "2026-02-06T10:00:00Z"
  }
]
```

#### Trigger Trend Scan

```
POST /api/v1/trends/scan
```

Scans all topics and generates alerts for any that meet the threshold. Returns the list of newly created alerts.

---

### Query Analytics

#### Categories

```
GET /api/v1/queries/categories?jurisdiction=Denver,%20CO
```

**Response** `200 OK`

```json
{
  "Parking Requirements": 234,
  "Height Restrictions": 156,
  "Density Limits": 98
}
```

---

### Benchmarking

```
GET /api/v1/benchmark/{topic}
```

**Response** `200 OK`

```json
{
  "topic": "Parking Requirements",
  "jurisdiction_count": 48,
  "mean_score": 423.5,
  "median_score": 380.2,
  "std_score": 210.8,
  "percentile_ranks": {
    "Denver, CO": 92.3,
    "Austin, TX": 78.1,
    "Portland, OR": 95.0
  }
}
```

---

### Webhooks

#### Ingest Single Query

```
POST /webhooks/housingmind/query
```

**Headers** (optional)

```
X-Webhook-Signature: <HMAC-SHA256 hex digest>
```

**Request Body**

```json
{
  "query_text": "What are the parking requirements for a 60-unit building?",
  "query_category": "Parking Requirements",
  "jurisdiction": "Denver, CO",
  "state_code": "CO",
  "user_type": "Affordable Housing Developer",
  "project_stage": "Pre-Entitlement",
  "unit_count": 60,
  "timestamp": "2026-02-15T14:23:11Z",
  "result_confidence": 0.987,
  "user_satisfaction": "thumbs_up",
  "follow_up_queries": 2
}
```

Note: `query_text` is automatically redacted and hashed. Only the hash is stored.

**Response** `200 OK` — Returns the stored metadata (without query text).

#### Ingest Batch

```
POST /webhooks/housingmind/batch
```

**Request Body**

```json
{
  "queries": [
    { "query_category": "...", "jurisdiction": "...", ... },
    { "query_category": "...", "jurisdiction": "...", ... }
  ]
}
```

**Response** `200 OK` — Returns array of stored metadata records.
