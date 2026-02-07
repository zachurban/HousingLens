"""Temporal trend detection for regulatory topics.

Identifies statistically significant increases in query frequency
and cross-references with meeting transcripts and Federal Register
activity to generate actionable alerts.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4

import numpy as np
from sqlalchemy import func as sqlfunc
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from src.ingestion.policy_monitor_sync import (
    count_topic_mentions_in_meetings,
    search_federal_register_for_topic,
)
from src.models.query_metadata import QueryMetadataRecord
from src.models.trend_alert import (
    AlertSeverity,
    AlertType,
    TrendAlertOut,
    TrendAlertRecord,
)

logger = logging.getLogger(__name__)


async def detect_emerging_trends(
    session: AsyncSession,
    topic: str,
    jurisdiction: str | None = None,
) -> TrendAlertOut | None:
    """Detect if a topic is experiencing a statistically significant spike.

    Algorithm:
        1. Group queries by ISO week.
        2. Compare the recent N-week average to the historical baseline.
        3. If recent > baseline + K × std_dev → flag as emerging trend.
        4. Cross-reference with meeting mentions and Federal Register hits.

    Returns a TrendAlertOut if an alert is generated, else None.
    """
    settings = get_settings()
    lookback_weeks = settings.trend_lookback_weeks
    threshold_std = settings.trend_std_deviation_threshold

    # Gather weekly query counts
    weekly_counts = await _weekly_query_counts(session, topic, jurisdiction)

    if len(weekly_counts) < lookback_weeks + 4:
        logger.debug("Not enough data for trend detection on topic=%s", topic)
        return None

    recent = weekly_counts[-lookback_weeks:]
    baseline = weekly_counts[:-lookback_weeks]

    baseline_arr = np.array(baseline, dtype=float)
    recent_arr = np.array(recent, dtype=float)

    baseline_mean = float(np.mean(baseline_arr))
    baseline_std = float(np.std(baseline_arr, ddof=1)) if len(baseline) > 1 else 0.0

    if baseline_std == 0:
        # No variance — can't detect a meaningful trend
        return None

    recent_mean = float(np.mean(recent_arr))
    std_above = (recent_mean - baseline_mean) / baseline_std

    if std_above < threshold_std:
        return None  # Not significant

    pct_increase = ((recent_mean - baseline_mean) / baseline_mean * 100) if baseline_mean > 0 else 0.0

    # Cross-reference with external signals
    ninety_days_ago = datetime.now(timezone.utc) - timedelta(days=90)
    try:
        meeting_mentions = await count_topic_mentions_in_meetings(topic, since=ninety_days_ago)
    except Exception:
        logger.warning("Could not fetch meeting mentions for topic=%s", topic)
        meeting_mentions = 0

    try:
        federal_docs = await search_federal_register_for_topic(topic)
    except Exception:
        logger.warning("Could not search Federal Register for topic=%s", topic)
        federal_docs = []

    federal_hits = len(federal_docs)

    # Determine severity
    severity = _determine_severity(std_above, meeting_mentions, federal_hits, settings)

    # Determine alert type
    alert_type = AlertType.EMERGING_TREND
    if meeting_mentions >= settings.trend_meeting_mention_threshold and federal_hits > 0:
        alert_type = AlertType.FEDERAL_ACTIVITY

    # Predicted cost impact
    predicted_cost = _predict_cost_impact(pct_increase, topic)

    title = (
        f"Emerging trend: {topic}"
        + (f" in {jurisdiction}" if jurisdiction else "")
        + f" — {pct_increase:.0f}% increase"
    )
    description = (
        f"Query volume for '{topic}' has increased {pct_increase:.1f}% over the last "
        f"{lookback_weeks} weeks compared to the historical baseline. "
        f"This is {std_above:.1f} standard deviations above normal. "
        f"Meeting mentions: {meeting_mentions}. Federal Register documents: {federal_hits}."
    )

    record = TrendAlertRecord(
        alert_type=alert_type.value,
        severity=severity.value,
        topic=topic,
        jurisdiction=jurisdiction,
        query_increase_pct=round(pct_increase, 1),
        baseline_mean=round(baseline_mean, 2),
        recent_mean=round(recent_mean, 2),
        std_deviations_above=round(std_above, 2),
        meeting_mentions_count=meeting_mentions,
        federal_register_hits=federal_hits,
        predicted_cost_impact=predicted_cost,
        title=title,
        description=description,
    )
    session.add(record)
    await session.flush()

    logger.info("Trend alert created: %s (severity=%s)", title, severity.value)
    return TrendAlertOut.model_validate(record)


async def get_active_alerts(
    session: AsyncSession,
    jurisdiction: str | None = None,
    severity: str | None = None,
    limit: int = 50,
) -> list[TrendAlertRecord]:
    """Return active trend alerts."""
    stmt = (
        select(TrendAlertRecord)
        .where(TrendAlertRecord.status == "active")
        .order_by(TrendAlertRecord.created_at.desc())
        .limit(limit)
    )
    if jurisdiction:
        stmt = stmt.where(TrendAlertRecord.jurisdiction == jurisdiction)
    if severity:
        stmt = stmt.where(TrendAlertRecord.severity == severity)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def scan_all_topics(
    session: AsyncSession,
) -> list[TrendAlertOut]:
    """Scan all topics that have enough data and generate alerts as needed."""
    stmt = (
        select(QueryMetadataRecord.query_category)
        .distinct()
    )
    result = await session.execute(stmt)
    topics = [row[0] for row in result]

    alerts: list[TrendAlertOut] = []
    for topic in topics:
        alert = await detect_emerging_trends(session, topic)
        if alert:
            alerts.append(alert)

    logger.info("Trend scan complete: %d alerts from %d topics", len(alerts), len(topics))
    return alerts


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


async def _weekly_query_counts(
    session: AsyncSession,
    topic: str,
    jurisdiction: str | None = None,
) -> list[int]:
    """Return a list of weekly query counts for a topic, oldest first."""
    stmt = (
        select(
            sqlfunc.date_trunc("week", QueryMetadataRecord.timestamp).label("week"),
            sqlfunc.count(QueryMetadataRecord.id).label("cnt"),
        )
        .where(QueryMetadataRecord.query_category == topic)
        .group_by("week")
        .order_by("week")
    )
    if jurisdiction:
        stmt = stmt.where(QueryMetadataRecord.jurisdiction == jurisdiction)

    result = await session.execute(stmt)
    return [row.cnt for row in result]


def _determine_severity(
    std_above: float,
    meeting_mentions: int,
    federal_hits: int,
    settings: Any,
) -> AlertSeverity:
    """Map statistical significance + evidence to alert severity."""
    if std_above >= 4 and federal_hits > 0:
        return AlertSeverity.CRITICAL
    if std_above >= 3 or (std_above >= 2 and meeting_mentions >= settings.trend_meeting_mention_threshold):
        return AlertSeverity.HIGH
    if std_above >= 2.5 or meeting_mentions >= 5:
        return AlertSeverity.MEDIUM
    return AlertSeverity.LOW


def _predict_cost_impact(pct_increase: float, topic: str) -> float | None:
    """Rough cost-impact prediction based on query-volume increase.

    This is a placeholder heuristic; in production it would use
    historical cost data and topic-specific multipliers.
    """
    base_cost_per_pct = 50_000  # $/% increase in query volume
    if pct_increase > 0:
        return round(pct_increase * base_cost_per_pct, 2)
    return None
