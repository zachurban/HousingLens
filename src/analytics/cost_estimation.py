"""Cost estimation models for regulatory burden.

Translates friction scores and query patterns into dollar-denominated
estimates of time and money spent navigating regulatory requirements.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Optional

from config.settings import get_settings

logger = logging.getLogger(__name__)


@dataclass
class CostEstimate:
    """Estimated cost of regulatory burden for a topic × jurisdiction."""

    regulatory_topic: str
    jurisdiction: str
    hours_per_project: float
    cost_per_project: float
    affected_projects: int
    annual_industry_cost: float
    hourly_rate: float
    methodology_notes: str


# Hours-per-topic lookup based on industry surveys.
# Keys are normalized topic names; values are (min_hours, typical_hours, max_hours).
TOPIC_HOUR_ESTIMATES: dict[str, tuple[float, float, float]] = {
    "parking requirements": (4, 12, 40),
    "setback requirements": (2, 8, 20),
    "height restrictions": (4, 16, 60),
    "density limits": (6, 20, 80),
    "affordable housing mandates": (8, 24, 100),
    "inclusionary zoning": (8, 20, 60),
    "environmental review": (20, 80, 300),
    "historic preservation": (10, 40, 150),
    "impact fees": (4, 12, 30),
    "design review": (8, 24, 80),
    "ada compliance": (4, 16, 60),
    "fair housing": (6, 20, 60),
    "lihtc": (20, 60, 200),
    "building code": (4, 12, 40),
}


def estimate_cost(
    regulatory_topic: str,
    jurisdiction: str,
    mean_follow_ups: float,
    mean_satisfaction: float,
    affected_projects: int,
    hourly_rate: float | None = None,
) -> CostEstimate:
    """Estimate the dollar cost of regulatory burden.

    Uses topic-specific hour baselines adjusted by query-derived signals:
    - More follow-ups → higher complexity → more hours
    - Lower satisfaction → more rework → more hours
    """
    settings = get_settings()
    rate = hourly_rate or settings.consultant_hourly_rate

    topic_key = regulatory_topic.lower()
    if topic_key in TOPIC_HOUR_ESTIMATES:
        _min, typical, _max = TOPIC_HOUR_ESTIMATES[topic_key]
    else:
        typical = 16.0  # default for unknown topics

    # Adjust typical hours by follow-up intensity and dissatisfaction
    follow_up_multiplier = 1.0 + (mean_follow_ups * 0.3)
    dissatisfaction_multiplier = 1.0 + ((1.0 - mean_satisfaction) * 0.5)
    adjusted_hours = typical * follow_up_multiplier * dissatisfaction_multiplier

    cost_per_project = adjusted_hours * rate
    annual_cost = cost_per_project * affected_projects

    return CostEstimate(
        regulatory_topic=regulatory_topic,
        jurisdiction=jurisdiction,
        hours_per_project=round(adjusted_hours, 1),
        cost_per_project=round(cost_per_project, 2),
        affected_projects=affected_projects,
        annual_industry_cost=round(annual_cost, 2),
        hourly_rate=rate,
        methodology_notes=(
            f"Base hours: {typical}h (topic: {regulatory_topic}). "
            f"Follow-up multiplier: {follow_up_multiplier:.2f}. "
            f"Dissatisfaction multiplier: {dissatisfaction_multiplier:.2f}. "
            f"Rate: ${rate}/hr."
        ),
    )


def format_cost_summary(estimate: CostEstimate) -> str:
    """Generate a human-readable cost summary.

    Example output:
        "Parking requirements in Denver, CO: friction score 847
         (rank #1 out of 142 topics). Estimated industry time cost:
         $2.4M annually across 87 projects."
    """
    annual = estimate.annual_industry_cost
    if annual >= 1_000_000:
        cost_str = f"${annual / 1_000_000:.1f}M"
    elif annual >= 1_000:
        cost_str = f"${annual / 1_000:.0f}K"
    else:
        cost_str = f"${annual:,.0f}"

    return (
        f"{estimate.regulatory_topic} in {estimate.jurisdiction}: "
        f"Estimated {estimate.hours_per_project}h per project at ${estimate.hourly_rate:.0f}/hr "
        f"(${estimate.cost_per_project:,.0f}/project). "
        f"Estimated industry time cost: {cost_str} annually across "
        f"{estimate.affected_projects} projects."
    )
