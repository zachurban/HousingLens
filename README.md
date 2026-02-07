# HousingLens

Query intelligence layer for the [HousingMind](https://github.com/zachurban/HousingMind) ecosystem. HousingLens aggregates anonymized query metadata from HousingMind interactions and policy data from [Housing Policy Monitor](https://github.com/zachurban/housing-policy-monitor) to identify systematic regulatory friction points and emerging trends.

## What It Does

HousingLens turns individual regulatory questions into systematic intelligence:

- **Friction Scoring** — Ranks regulatory barriers by jurisdiction and topic using query frequency, follow-up patterns, and user satisfaction
- **Trend Detection** — Identifies statistically significant spikes in topic queries, cross-referenced with municipal meeting transcripts and Federal Register activity
- **Cost Estimation** — Translates friction scores into dollar-denominated estimates of regulatory burden
- **Benchmarking** — Compares friction across jurisdictions to highlight where regulations create the most burden

Example output:
> Parking Requirements in Denver, CO: friction score 847 (rank #1 out of 142 topics). Estimated industry time cost: $2.4M annually across 87 projects.

## Architecture

```
HousingLens/
├── src/
│   ├── ingestion/        # Data collection pipeline
│   │   ├── query_collector.py        # HousingMind webhook ingestion
│   │   ├── policy_monitor_sync.py    # Housing Policy Monitor polling
│   │   └── transcript_parser.py      # Meeting transcript NLP
│   ├── analytics/        # Core analysis engine
│   │   ├── friction_scoring.py       # Regulatory friction calculation
│   │   ├── trend_detection.py        # Temporal trend detection
│   │   ├── cost_estimation.py        # Dollar cost modeling
│   │   └── statistical_analysis.py   # Significance testing, benchmarking
│   ├── models/           # SQLAlchemy ORM + Pydantic schemas
│   │   ├── database.py               # DB connection management
│   │   ├── query_metadata.py         # Query metadata model
│   │   ├── friction_score.py         # Friction score model
│   │   └── trend_alert.py            # Trend alert model
│   ├── api/              # FastAPI REST layer
│   │   ├── app.py                    # Application factory
│   │   ├── endpoints.py              # API endpoints
│   │   ├── webhooks.py               # Webhook receivers
│   │   └── auth.py                   # API key authentication
│   └── utils/
│       ├── privacy.py                # PII redaction
│       └── aggregation.py            # Data aggregation helpers
├── tests/                # Comprehensive test suite
├── migrations/           # Alembic database migrations
├── config/               # Application settings
├── docs/                 # Documentation
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 16+
- Redis 7+

### Using Docker Compose (recommended)

```bash
# Clone and configure
git clone https://github.com/zachurban/HousingLens.git
cd HousingLens
cp .env.example .env
# Edit .env with your credentials

# Start all services
docker compose up -d

# Run database migrations
docker compose run --rm migrate

# Verify
curl http://localhost:8000/health
```

### Local Development

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env — point DATABASE_URL and REDIS_URL to your local services

# Run migrations
alembic upgrade head

# Start the API server
uvicorn src.api.app:app --reload --port 8000
```

### Running Tests

```bash
pytest tests/ -v --cov=src
```

## API Overview

All endpoints (except `/health` and webhooks) require an `X-API-Key` header.

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/api/v1/friction-scores` | Calculate a friction score |
| `GET` | `/api/v1/friction-scores/top` | Top friction scores |
| `GET` | `/api/v1/friction-scores/{topic}/{jurisdiction}` | Get specific friction score |
| `GET` | `/api/v1/cost-estimate/{topic}/{jurisdiction}` | Cost estimation |
| `GET` | `/api/v1/trends/alerts` | Active trend alerts |
| `POST` | `/api/v1/trends/scan` | Trigger full trend scan |
| `GET` | `/api/v1/queries/categories` | Query counts by category |
| `GET` | `/api/v1/benchmark/{topic}` | Cross-jurisdiction benchmark |
| `POST` | `/webhooks/housingmind/query` | Ingest single query |
| `POST` | `/webhooks/housingmind/batch` | Ingest query batch |

See [docs/API.md](docs/API.md) for full request/response examples.

## Integration

HousingLens integrates with two upstream systems:

- **HousingMind** pushes query metadata via webhooks to `/webhooks/housingmind/query`
- **Housing Policy Monitor** is polled for meeting transcripts, Federal Register updates, and policy changes

See [docs/INTEGRATION_GUIDE.md](docs/INTEGRATION_GUIDE.md) for setup details.

## Analytics Methodology

The friction scoring formula and trend detection algorithm are documented in [docs/ANALYTICS_METHODOLOGY.md](docs/ANALYTICS_METHODOLOGY.md).

## Privacy

- All query text is redacted and hashed before storage — only metadata is retained
- PII patterns (emails, phones, SSNs, addresses, names) are automatically stripped
- Individual user patterns are never exposed; all analytics are aggregated
- Data retention defaults to 2 years (configurable via `DATA_RETENTION_DAYS`)

## License

Copyright (c) 2026 Zachary Urban

All rights reserved.

No part of this software or any of its associated documentation may be reproduced, distributed, or transmitted in any form or by any means, including photocopying, recording, or other electronic or mechanical methods, without the prior written permission of the copyright holder, except in the case of brief quotations embodied in critical reviews and certain other noncommercial uses permitted by copyright law.
