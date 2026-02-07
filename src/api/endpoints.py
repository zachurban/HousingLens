"""REST API endpoints for HousingLens.

All endpoints require an API key passed via X-API-Key header.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.auth import require_api_key
from src.analytics.cost_estimation import CostEstimate, estimate_cost, format_cost_summary
from src.analytics.friction_scoring import (
    calculate_friction_score,
    get_friction_score_for_topic,
    get_top_friction_scores,
)
from src.analytics.statistical_analysis import (
    BenchmarkResult,
    benchmark_jurisdictions,
)
from src.analytics.trend_detection import get_active_alerts, scan_all_topics
from src.ingestion.query_collector import count_queries_by_category
from src.models.database import get_db
from src.models.friction_score import (
    FrictionScoreOut,
    FrictionScoreRequest,
    FrictionScoreSummary,
)
from src.models.query_metadata import QueryMetadataOut
from src.models.trend_alert import TrendAlertOut, TrendAlertSummary

router = APIRouter(dependencies=[Depends(require_api_key)])


# ---------------------------------------------------------------------------
# Friction scores
# ---------------------------------------------------------------------------


@router.post("/friction-scores", response_model=FrictionScoreOut)
async def create_friction_score(
    request: FrictionScoreRequest,
    session: AsyncSession = Depends(get_db),
) -> FrictionScoreOut:
    """Calculate a new friction score for a topic × jurisdiction pair."""
    return await calculate_friction_score(
        session,
        regulatory_topic=request.regulatory_topic,
        jurisdiction=request.jurisdiction,
        timeframe_months=request.timeframe_months,
    )


@router.get("/friction-scores/top", response_model=list[FrictionScoreSummary])
async def list_top_friction_scores(
    jurisdiction: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
) -> list[FrictionScoreSummary]:
    """Return the highest-friction topics, optionally filtered by jurisdiction."""
    records = await get_top_friction_scores(session, jurisdiction=jurisdiction, limit=limit)
    return [FrictionScoreSummary.model_validate(r) for r in records]


@router.get("/friction-scores/{topic}/{jurisdiction}", response_model=FrictionScoreOut)
async def get_friction_score(
    topic: str,
    jurisdiction: str,
    session: AsyncSession = Depends(get_db),
) -> FrictionScoreOut:
    """Get the most recent friction score for a specific topic and jurisdiction."""
    record = await get_friction_score_for_topic(session, topic, jurisdiction)
    if record is None:
        raise HTTPException(status_code=404, detail="No friction score found for this combination")
    return FrictionScoreOut.model_validate(record)


# ---------------------------------------------------------------------------
# Cost estimation
# ---------------------------------------------------------------------------


@router.get("/cost-estimate/{topic}/{jurisdiction}")
async def get_cost_estimate(
    topic: str,
    jurisdiction: str,
    affected_projects: int = Query(1, ge=1),
    hourly_rate: Optional[float] = Query(None),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """Estimate the dollar cost of regulatory burden for a topic."""
    # Try to use existing friction score data for follow-up/satisfaction stats
    record = await get_friction_score_for_topic(session, topic, jurisdiction)
    mean_follow_ups = record.mean_follow_ups if record else 1.0
    mean_satisfaction = record.mean_satisfaction if record else 0.5

    est = estimate_cost(
        regulatory_topic=topic,
        jurisdiction=jurisdiction,
        mean_follow_ups=mean_follow_ups,
        mean_satisfaction=mean_satisfaction,
        affected_projects=affected_projects,
        hourly_rate=hourly_rate,
    )
    return {
        "estimate": {
            "regulatory_topic": est.regulatory_topic,
            "jurisdiction": est.jurisdiction,
            "hours_per_project": est.hours_per_project,
            "cost_per_project": est.cost_per_project,
            "affected_projects": est.affected_projects,
            "annual_industry_cost": est.annual_industry_cost,
            "hourly_rate": est.hourly_rate,
            "methodology_notes": est.methodology_notes,
        },
        "summary": format_cost_summary(est),
    }


# ---------------------------------------------------------------------------
# Trend alerts
# ---------------------------------------------------------------------------


@router.get("/trends/alerts", response_model=list[TrendAlertSummary])
async def list_alerts(
    jurisdiction: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_db),
) -> list[TrendAlertSummary]:
    """List active trend alerts."""
    records = await get_active_alerts(session, jurisdiction=jurisdiction, severity=severity, limit=limit)
    return [TrendAlertSummary.model_validate(r) for r in records]


@router.post("/trends/scan", response_model=list[TrendAlertOut])
async def trigger_trend_scan(
    session: AsyncSession = Depends(get_db),
) -> list[TrendAlertOut]:
    """Manually trigger a full trend scan across all topics."""
    return await scan_all_topics(session)


# ---------------------------------------------------------------------------
# Query analytics
# ---------------------------------------------------------------------------


@router.get("/queries/categories")
async def list_query_categories(
    jurisdiction: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
) -> dict[str, int]:
    """Return query counts grouped by category."""
    return await count_queries_by_category(session, jurisdiction=jurisdiction)


# ---------------------------------------------------------------------------
# Benchmarking
# ---------------------------------------------------------------------------


@router.get("/benchmark/{topic}")
async def get_benchmark(
    topic: str,
    session: AsyncSession = Depends(get_db),
) -> dict:
    """Cross-jurisdiction benchmark for a regulatory topic."""
    records = await get_top_friction_scores(session, limit=500)
    topic_records = [r for r in records if r.regulatory_topic == topic]

    if not topic_records:
        raise HTTPException(status_code=404, detail="No scores found for this topic")

    jurisdiction_scores = {r.jurisdiction: r.friction_score for r in topic_records}
    result = benchmark_jurisdictions(topic, jurisdiction_scores)

    return {
        "topic": result.topic,
        "jurisdiction_count": len(result.jurisdictions),
        "mean_score": result.mean_score,
        "median_score": result.median_score,
        "std_score": result.std_score,
        "percentile_ranks": result.percentile_ranks,
    }
