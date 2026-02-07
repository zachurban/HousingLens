"""Statistical analysis utilities for HousingLens.

Provides functions for significance testing, time-series decomposition,
and cross-jurisdiction benchmarking.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Sequence

import numpy as np
from scipy import stats as sp_stats

logger = logging.getLogger(__name__)


@dataclass
class SignificanceResult:
    """Result of a statistical significance test."""

    is_significant: bool
    test_name: str
    statistic: float
    p_value: float
    effect_size: float | None = None
    description: str = ""


@dataclass
class TimeSeriesDecomposition:
    """Decomposed time-series components."""

    trend: list[float]
    seasonal: list[float]
    residual: list[float]
    period: int


@dataclass
class BenchmarkResult:
    """Cross-jurisdiction benchmark for a regulatory topic."""

    topic: str
    jurisdictions: list[str]
    scores: list[float]
    mean_score: float
    median_score: float
    std_score: float
    percentile_ranks: dict[str, float] = field(default_factory=dict)


def check_trend_significance(
    weekly_counts: Sequence[float],
    recent_weeks: int = 8,
    alpha: float = 0.05,
) -> SignificanceResult:
    """Test whether the recent period shows a significant increase.

    Uses a Welch's t-test comparing the recent window against the baseline.
    """
    if len(weekly_counts) < recent_weeks + 4:
        return SignificanceResult(
            is_significant=False,
            test_name="welch_t_test",
            statistic=0.0,
            p_value=1.0,
            description="Insufficient data for significance testing.",
        )

    baseline = np.array(weekly_counts[:-recent_weeks], dtype=float)
    recent = np.array(weekly_counts[-recent_weeks:], dtype=float)

    t_stat, p_value = sp_stats.ttest_ind(recent, baseline, equal_var=False, alternative="greater")

    # Cohen's d effect size
    pooled_std = np.sqrt((np.var(baseline, ddof=1) + np.var(recent, ddof=1)) / 2)
    cohens_d = float((np.mean(recent) - np.mean(baseline)) / pooled_std) if pooled_std > 0 else 0.0

    return SignificanceResult(
        is_significant=bool(p_value < alpha),
        test_name="welch_t_test",
        statistic=float(t_stat),
        p_value=float(p_value),
        effect_size=round(cohens_d, 3),
        description=(
            f"Recent {recent_weeks}-week mean ({np.mean(recent):.1f}) vs. "
            f"baseline mean ({np.mean(baseline):.1f}). "
            f"p={p_value:.4f}, Cohen's d={cohens_d:.2f}."
        ),
    )


def compute_moving_average(
    values: Sequence[float],
    window: int = 4,
) -> list[float]:
    """Simple moving average with the given window size."""
    if len(values) < window:
        return list(values)
    arr = np.array(values, dtype=float)
    kernel = np.ones(window) / window
    smoothed = np.convolve(arr, kernel, mode="valid")
    return [round(float(v), 2) for v in smoothed]


def decompose_time_series(
    values: Sequence[float],
    period: int = 4,
) -> TimeSeriesDecomposition:
    """Simple additive time-series decomposition.

    Extracts trend (moving average), seasonal (period-averaged residual),
    and residual components.
    """
    n = len(values)
    arr = np.array(values, dtype=float)

    # Trend via centered moving average
    if n >= period:
        trend = np.convolve(arr, np.ones(period) / period, mode="same")
    else:
        trend = arr.copy()

    # Detrended
    detrended = arr - trend

    # Seasonal: average detrended value for each position in the period
    seasonal = np.zeros(n)
    for i in range(period):
        indices = list(range(i, n, period))
        seasonal_val = np.mean(detrended[indices])
        for idx in indices:
            seasonal[idx] = seasonal_val

    residual = arr - trend - seasonal

    return TimeSeriesDecomposition(
        trend=[round(float(v), 2) for v in trend],
        seasonal=[round(float(v), 2) for v in seasonal],
        residual=[round(float(v), 2) for v in residual],
        period=period,
    )


def benchmark_jurisdictions(
    topic: str,
    jurisdiction_scores: dict[str, float],
) -> BenchmarkResult:
    """Compare friction scores across jurisdictions.

    Returns percentile ranks so users can see how their jurisdiction
    compares nationally.
    """
    jurisdictions = list(jurisdiction_scores.keys())
    scores = list(jurisdiction_scores.values())
    arr = np.array(scores, dtype=float)

    percentile_ranks = {}
    for j, s in zip(jurisdictions, scores):
        rank = float(sp_stats.percentileofscore(arr, s, kind="rank"))
        percentile_ranks[j] = round(rank, 1)

    return BenchmarkResult(
        topic=topic,
        jurisdictions=jurisdictions,
        scores=[round(float(s), 2) for s in scores],
        mean_score=round(float(np.mean(arr)), 2),
        median_score=round(float(np.median(arr)), 2),
        std_score=round(float(np.std(arr, ddof=1)), 2) if len(arr) > 1 else 0.0,
        percentile_ranks=percentile_ranks,
    )


def detect_anomalies(
    values: Sequence[float],
    z_threshold: float = 3.0,
) -> list[tuple[int, float, float]]:
    """Detect anomalous values using Z-score method.

    Returns list of (index, value, z_score) tuples for anomalies.
    """
    arr = np.array(values, dtype=float)
    if len(arr) < 3:
        return []

    mean = float(np.mean(arr))
    std = float(np.std(arr, ddof=1))
    if std == 0:
        return []

    anomalies = []
    for i, v in enumerate(arr):
        z = (v - mean) / std
        if abs(z) >= z_threshold:
            anomalies.append((i, float(v), round(z, 2)))

    return anomalies
