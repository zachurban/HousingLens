"""Tests for statistical analysis utilities."""

from __future__ import annotations

from src.analytics.statistical_analysis import (
    benchmark_jurisdictions,
    check_trend_significance,
    compute_moving_average,
    decompose_time_series,
    detect_anomalies,
)


class TestTrendSignificance:
    def test_detects_significant_spike(self, weekly_counts_with_spike):
        result = check_trend_significance(weekly_counts_with_spike, recent_weeks=8)
        assert result.is_significant
        assert result.p_value < 0.05
        assert result.effect_size is not None
        assert result.effect_size > 0

    def test_no_significance_flat(self, weekly_counts_flat):
        result = check_trend_significance(weekly_counts_flat, recent_weeks=8)
        assert not result.is_significant

    def test_insufficient_data(self):
        result = check_trend_significance([1, 2, 3], recent_weeks=8)
        assert not result.is_significant
        assert result.p_value == 1.0

    def test_custom_alpha(self, weekly_counts_with_spike):
        # Very strict alpha — should still detect the large spike
        result = check_trend_significance(weekly_counts_with_spike, recent_weeks=8, alpha=0.001)
        assert result.is_significant


class TestMovingAverage:
    def test_basic(self):
        result = compute_moving_average([1, 2, 3, 4, 5], window=3)
        assert len(result) == 3
        assert result[0] == 2.0

    def test_short_input(self):
        result = compute_moving_average([1, 2], window=4)
        assert result == [1, 2]


class TestDecomposeTimeSeries:
    def test_returns_components(self):
        values = [10, 12, 8, 11, 14, 16, 10, 13, 18, 20, 12, 15]
        result = decompose_time_series(values, period=4)
        assert len(result.trend) == len(values)
        assert len(result.seasonal) == len(values)
        assert len(result.residual) == len(values)
        assert result.period == 4


class TestBenchmarkJurisdictions:
    def test_basic_benchmark(self):
        scores = {
            "Denver, CO": 847.0,
            "Austin, TX": 620.0,
            "Portland, OR": 950.0,
            "Nashville, TN": 400.0,
        }
        result = benchmark_jurisdictions("Parking Requirements", scores)
        assert result.topic == "Parking Requirements"
        assert len(result.jurisdictions) == 4
        assert result.mean_score > 0
        assert result.median_score > 0
        # Portland has the highest score, so should be at ~100th percentile
        assert result.percentile_ranks["Portland, OR"] > result.percentile_ranks["Nashville, TN"]


class TestDetectAnomalies:
    def test_detects_outlier(self):
        values = [5, 5, 5, 5, 5, 5, 5, 5, 5, 100]
        anomalies = detect_anomalies(values, z_threshold=2.0)
        assert len(anomalies) >= 1
        assert anomalies[0][0] == 9  # index of 100

    def test_no_anomalies(self):
        values = [5, 5, 5, 5, 5]
        anomalies = detect_anomalies(values)
        assert len(anomalies) == 0

    def test_short_input(self):
        assert detect_anomalies([1]) == []
