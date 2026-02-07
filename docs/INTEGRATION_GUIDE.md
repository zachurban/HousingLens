# Integration Guide

This guide describes how to connect HousingMind and Housing Policy Monitor to HousingLens.

## 1. HousingMind → HousingLens

HousingMind sends query metadata to HousingLens via webhooks after each user interaction.

### Setup

1. Configure the webhook URL in HousingMind:
   ```
   HOUSINGLENS_WEBHOOK_URL=https://your-housinglens-instance.com/webhooks/housingmind/query
   ```

2. Set the shared webhook secret in both systems:
   ```
   # In HousingMind
   HOUSINGLENS_WEBHOOK_SECRET=your-shared-secret

   # In HousingLens (.env)
   HOUSINGMIND_WEBHOOK_SECRET=your-shared-secret
   ```

### Webhook Payload

After each HousingMind interaction, POST the following JSON:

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

**Required fields**: `query_category`, `jurisdiction`

**Optional fields**: All others. `query_text` is redacted on receipt — only a SHA-256 hash is stored.

### Signature Verification

If the `X-Webhook-Signature` header is present, HousingLens verifies it:

```python
import hashlib, hmac

signature = hmac.new(
    secret.encode(),
    request_body_bytes,
    hashlib.sha256
).hexdigest()

# Send as header:
# X-Webhook-Signature: <signature>
```

### Batch Ingestion

For bulk historical imports:

```
POST /webhooks/housingmind/batch
Content-Type: application/json

{
  "queries": [
    { "query_category": "...", "jurisdiction": "...", ... },
    { "query_category": "...", "jurisdiction": "...", ... }
  ]
}
```

## 2. Housing Policy Monitor → HousingLens

HousingLens polls the Housing Policy Monitor API for three data types:

### Meeting Transcripts

```
GET {HOUSING_POLICY_MONITOR_API_URL}/api/v1/transcripts?since=2026-01-01T00:00:00Z&jurisdiction=Denver,%20CO
```

Expected response:

```json
{
  "transcripts": [
    {
      "meeting_id": "mtg-001",
      "jurisdiction": "Denver, CO",
      "date": "2026-01-15",
      "topics": ["Parking Requirements", "Affordable Housing"],
      "summary_text": "The planning commission discussed..."
    }
  ]
}
```

### Federal Register Updates

```
GET {HOUSING_POLICY_MONITOR_API_URL}/api/v1/federal-register?topic=parking&since=2026-01-01T00:00:00Z
```

Expected response:

```json
{
  "documents": [
    {
      "document_id": "FR-2026-001",
      "title": "Proposed Rule on Parking Standards",
      "agency": "HUD",
      "publication_date": "2026-01-20",
      "document_type": "proposed_rule",
      "topics": ["parking", "zoning"],
      "url": "https://www.federalregister.gov/..."
    }
  ]
}
```

### Policy Changes

```
GET {HOUSING_POLICY_MONITOR_API_URL}/api/v1/policy-changes?jurisdiction=Denver,%20CO&since=2026-01-01T00:00:00Z
```

Expected response:

```json
{
  "changes": [
    {
      "change_id": "pc-001",
      "jurisdiction": "Denver, CO",
      "policy_area": "Parking Requirements",
      "change_type": "amendment",
      "effective_date": "2026-03-01",
      "summary": "Reduced parking minimums for TOD areas",
      "impact_assessment": "Moderate positive impact on housing production"
    }
  ]
}
```

## 3. Consuming HousingLens Data

### API Authentication

Include your API key in all requests:

```
X-API-Key: your-api-key
```

### Common Workflows

**Get the biggest friction point in a jurisdiction:**

```bash
curl -H "X-API-Key: $KEY" \
  "https://housinglens.example.com/api/v1/friction-scores/top?jurisdiction=Denver,%20CO&limit=1"
```

**Calculate a new friction score:**

```bash
curl -X POST -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
  -d '{"regulatory_topic":"Parking Requirements","jurisdiction":"Denver, CO"}' \
  "https://housinglens.example.com/api/v1/friction-scores"
```

**Check for emerging trends:**

```bash
curl -H "X-API-Key: $KEY" \
  "https://housinglens.example.com/api/v1/trends/alerts?severity=high"
```

**Estimate regulatory cost:**

```bash
curl -H "X-API-Key: $KEY" \
  "https://housinglens.example.com/api/v1/cost-estimate/Parking%20Requirements/Denver,%20CO?affected_projects=87"
```

## 4. Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | — | PostgreSQL async connection string |
| `DATABASE_URL_SYNC` | Yes | — | PostgreSQL sync connection string (for migrations) |
| `REDIS_URL` | Yes | — | Redis connection string |
| `HOUSINGLENS_API_KEY` | Yes | — | API key for authenticated endpoints |
| `HOUSINGMIND_WEBHOOK_SECRET` | Yes | — | Shared secret for webhook verification |
| `HOUSINGMIND_API_URL` | No | — | HousingMind API base URL |
| `HOUSING_POLICY_MONITOR_API_URL` | No | — | Housing Policy Monitor API base URL |
| `FEDERAL_REGISTER_API_URL` | No | federalregister.gov | Federal Register API |
| `PII_REDACTION_ENABLED` | No | true | Enable/disable PII redaction |
| `DATA_RETENTION_DAYS` | No | 730 | Data retention period |
| `LOG_LEVEL` | No | INFO | Logging level |
