"""Shared test fixtures and configuration."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

# Ensure test settings don't hit real databases
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://test:test@localhost:5432/test")
os.environ.setdefault("DATABASE_URL_SYNC", "postgresql://test:test@localhost:5432/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/1")
os.environ.setdefault("HOUSINGLENS_API_KEY", "test-api-key")
os.environ.setdefault("HOUSINGMIND_WEBHOOK_SECRET", "test-webhook-secret")
os.environ.setdefault("PII_REDACTION_ENABLED", "true")


@pytest.fixture
def sample_query_payload() -> dict:
    """A representative query metadata payload."""
    return {
        "query_text": "What are the parking requirements for a 60-unit building in Denver?",
        "query_category": "Parking Requirements",
        "jurisdiction": "Denver, CO",
        "state_code": "CO",
        "user_type": "Affordable Housing Developer",
        "project_stage": "Pre-Entitlement",
        "unit_count": 60,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "result_confidence": 0.987,
        "user_satisfaction": "thumbs_up",
        "follow_up_queries": 2,
    }


@pytest.fixture
def sample_query_batch() -> list[dict]:
    """A batch of query payloads spanning multiple topics."""
    now = datetime.now(timezone.utc)
    return [
        {
            "query_category": "Parking Requirements",
            "jurisdiction": "Denver, CO",
            "user_type": "Affordable Housing Developer",
            "follow_up_queries": 3,
            "user_satisfaction": "thumbs_down",
            "timestamp": (now - timedelta(days=i)).isoformat(),
        }
        for i in range(20)
    ] + [
        {
            "query_category": "Height Restrictions",
            "jurisdiction": "Denver, CO",
            "user_type": "Market Rate Developer",
            "follow_up_queries": 1,
            "user_satisfaction": "thumbs_up",
            "timestamp": (now - timedelta(days=i)).isoformat(),
        }
        for i in range(10)
    ]


@pytest.fixture
def sample_transcript() -> dict:
    """A sample meeting transcript."""
    return {
        "meeting_id": "mtg-001",
        "jurisdiction": "Denver, CO",
        "date": "2026-01-15",
        "topics": ["Parking Requirements", "Affordable Housing"],
        "summary_text": (
            "The planning commission discussed amendments to parking requirements "
            "for multifamily developments. Members debated whether to require 1.5 "
            "spaces per unit or adopt a reduced standard of 1.0 spaces per unit for "
            "affordable housing projects. The commission voted to mandate a parking "
            "study for all projects over 50 units. Height restrictions for the RH-5 "
            "zone were also reviewed."
        ),
    }


@pytest.fixture
def weekly_counts_with_spike() -> list[float]:
    """Weekly query counts with a clear spike in the last 8 weeks."""
    baseline = [5.0, 6.0, 4.0, 5.0, 7.0, 5.0, 6.0, 4.0, 5.0, 6.0,
                5.0, 4.0, 6.0, 5.0, 5.0, 7.0, 4.0, 5.0, 6.0, 5.0]
    spike = [15.0, 18.0, 20.0, 17.0, 22.0, 19.0, 21.0, 25.0]
    return baseline + spike


@pytest.fixture
def weekly_counts_flat() -> list[float]:
    """Weekly query counts with no significant trend."""
    return [5.0, 6.0, 4.0, 5.0, 7.0, 5.0, 6.0, 4.0,
            5.0, 6.0, 5.0, 4.0, 6.0, 5.0, 5.0, 7.0,
            4.0, 5.0, 6.0, 5.0, 5.0, 6.0, 4.0, 5.0]
