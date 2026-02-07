"""Regulatory friction scoring engine.

Score = QueryFrequency × MeanFollowUps × (1 - MeanSatisfaction)

Higher scores indicate greater regulatory friction / burden.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func as sqlfunc
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.settings import get_settings
from src.models.friction_score import FrictionScoreOut, FrictionScoreRecord
from src.models.query_metadata import QueryMetadataRecord
from src.utils.aggregation import safe_mean, satisfaction_to_numeric

logger = logging.getLogger(__name__)


async def calculate_friction_score(
    session: AsyncSession,
    regulatory_topic: str,
    jurisdiction: str,
    timeframe_months: int | None = None,
) -> FrictionScoreOut:
    """Calculate and persist a friction score for a topic × jurisdiction pair.

    Formula:
        friction_score = query_frequency × mean_follow_ups × (1 - mean_satisfaction)

    The result is persisted to the friction_scores table and returned.
    """
    settings = get_settings()
    months = timeframe_months or settings.friction_timeframe_months
    cutoff = datetime.now(timezone.utc) - timedelta(days=months * 30)

    # Fetch matching queries
    stmt = (
        select(QueryMetadataRecord)
        .where(QueryMetadataRecord.query_category == regulatory_topic)
        .where(QueryMetadataRecord.jurisdiction == jurisdiction)
        .where(QueryMetadataRecord.timestamp >= cutoff)
    )
    result = await session.execute(stmt)
    queries = list(result.scalars().all())

    query_frequency = len(queries)
    follow_ups = [q.follow_up_queries for q in queries]
    satisfactions = [
        satisfaction_to_numeric(q.user_satisfaction) for q in queries
    ]

    mean_follow = safe_mean(follow_ups)
    mean_sat = safe_mean(satisfactions)

    friction = query_frequency * mean_follow * (1.0 - mean_sat)

    # Cost estimation
    estimated_time = _estimate_time_hours(mean_follow, mean_sat)
    cost_per_project = estimated_time * settings.consultant_hourly_rate
    affected = await _count_affected_projects(session, jurisdiction, cutoff)
    annual_cost = cost_per_project * affected if affected else None

    # Jurisdiction ranking
    rank = await _compute_jurisdiction_rank(
        session, jurisdiction, regulatory_topic, friction, cutoff
    )

    now = datetime.now(timezone.utc)
    record = FrictionScoreRecord(
        regulatory_topic=regulatory_topic,
        jurisdiction=jurisdiction,
        state_code=_extract_state_code(jurisdiction),
        friction_score=round(friction, 2),
        query_frequency=query_frequency,
        mean_follow_ups=round(mean_follow, 3),
        mean_satisfaction=round(mean_sat, 3),
        jurisdiction_rank=rank,
        estimated_time_hours=round(estimated_time, 1) if estimated_time else None,
        estimated_cost_per_project=round(cost_per_project, 2) if cost_per_project else None,
        estimated_annual_industry_cost=round(annual_cost, 2) if annual_cost else None,
        affected_projects_count=affected,
        timeframe_start=cutoff,
        timeframe_end=now,
        calculated_at=now,
    )
    session.add(record)
    await session.flush()

    logger.info(
        "Friction score for [%s / %s]: %.2f (rank #%s, %d queries)",
        regulatory_topic,
        jurisdiction,
        friction,
        rank,
        query_frequency,
    )

    return FrictionScoreOut.model_validate(record)


async def get_top_friction_scores(
    session: AsyncSession,
    jurisdiction: str | None = None,
    limit: int = 20,
) -> list[FrictionScoreRecord]:
    """Return the highest friction scores, optionally filtered by jurisdiction."""
    stmt = (
        select(FrictionScoreRecord)
        .order_by(FrictionScoreRecord.friction_score.desc())
        .limit(limit)
    )
    if jurisdiction:
        stmt = stmt.where(FrictionScoreRecord.jurisdiction == jurisdiction)

    result = await session.execute(stmt)
    return list(result.scalars().all())


async def get_friction_score_for_topic(
    session: AsyncSession,
    regulatory_topic: str,
    jurisdiction: str,
) -> FrictionScoreRecord | None:
    """Return the most recent friction score for a topic × jurisdiction pair."""
    stmt = (
        select(FrictionScoreRecord)
        .where(FrictionScoreRecord.regulatory_topic == regulatory_topic)
        .where(FrictionScoreRecord.jurisdiction == jurisdiction)
        .order_by(FrictionScoreRecord.calculated_at.desc())
        .limit(1)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _estimate_time_hours(mean_follow_ups: float, mean_satisfaction: float) -> float:
    """Heuristic: more follow-ups and lower satisfaction → more consultant time.

    Base = 2 hours per topic interaction,
    scaled by follow-up intensity and dissatisfaction.
    """
    base_hours = 2.0
    follow_up_factor = 1.0 + (mean_follow_ups * 0.5)
    dissatisfaction_factor = 1.0 + (1.0 - mean_satisfaction)
    return base_hours * follow_up_factor * dissatisfaction_factor


async def _count_affected_projects(
    session: AsyncSession,
    jurisdiction: str,
    since: datetime,
) -> int:
    """Count distinct projects (approximated by distinct unit_count values)."""
    stmt = (
        select(sqlfunc.count(sqlfunc.distinct(QueryMetadataRecord.unit_count)))
        .where(QueryMetadataRecord.jurisdiction == jurisdiction)
        .where(QueryMetadataRecord.timestamp >= since)
        .where(QueryMetadataRecord.unit_count.isnot(None))
    )
    result = await session.execute(stmt)
    return result.scalar_one() or 0


async def _compute_jurisdiction_rank(
    session: AsyncSession,
    jurisdiction: str,
    topic: str,
    score: float,
    since: datetime,
) -> int:
    """Rank this score among all topics in the same jurisdiction."""
    # Count existing scores in this jurisdiction that are higher
    stmt = (
        select(sqlfunc.count(FrictionScoreRecord.id))
        .where(FrictionScoreRecord.jurisdiction == jurisdiction)
        .where(FrictionScoreRecord.friction_score > score)
        .where(FrictionScoreRecord.timeframe_start >= since)
    )
    result = await session.execute(stmt)
    higher_count = result.scalar_one() or 0
    return higher_count + 1


def _extract_state_code(jurisdiction: str) -> str | None:
    """Extract two-letter state code from jurisdiction string like 'Denver, CO'."""
    parts = jurisdiction.split(",")
    if len(parts) >= 2:
        code = parts[-1].strip().upper()
        if len(code) == 2 and code.isalpha():
            return code
    return None
