"""Tests for cost estimation models."""

from __future__ import annotations

from src.analytics.cost_estimation import estimate_cost, format_cost_summary


class TestEstimateCost:
    def test_known_topic(self):
        est = estimate_cost(
            regulatory_topic="Parking Requirements",
            jurisdiction="Denver, CO",
            mean_follow_ups=3.0,
            mean_satisfaction=0.3,
            affected_projects=87,
            hourly_rate=250.0,
        )
        assert est.hours_per_project > 0
        assert est.cost_per_project > 0
        assert est.annual_industry_cost > 0
        assert est.affected_projects == 87

    def test_unknown_topic_uses_default(self):
        est = estimate_cost(
            regulatory_topic="Novel Regulation",
            jurisdiction="Test City, TX",
            mean_follow_ups=1.0,
            mean_satisfaction=0.5,
            affected_projects=10,
        )
        # Default base is 16 hours
        assert est.hours_per_project >= 16.0

    def test_high_follow_ups_increase_cost(self):
        low = estimate_cost("Parking Requirements", "Denver, CO", 1.0, 0.5, 10)
        high = estimate_cost("Parking Requirements", "Denver, CO", 5.0, 0.5, 10)
        assert high.hours_per_project > low.hours_per_project

    def test_low_satisfaction_increases_cost(self):
        happy = estimate_cost("Parking Requirements", "Denver, CO", 2.0, 0.9, 10)
        unhappy = estimate_cost("Parking Requirements", "Denver, CO", 2.0, 0.1, 10)
        assert unhappy.hours_per_project > happy.hours_per_project

    def test_custom_hourly_rate(self):
        est = estimate_cost("Parking Requirements", "Denver, CO", 2.0, 0.5, 10, hourly_rate=500.0)
        assert est.hourly_rate == 500.0


class TestFormatCostSummary:
    def test_millions_format(self):
        est = estimate_cost("Parking Requirements", "Denver, CO", 3.0, 0.3, 87, 250.0)
        summary = format_cost_summary(est)
        assert "Denver, CO" in summary
        assert "Parking Requirements" in summary
        assert "$" in summary

    def test_thousands_format(self):
        est = estimate_cost("Parking Requirements", "Test, TX", 1.0, 0.8, 2, 100.0)
        summary = format_cost_summary(est)
        assert "$" in summary
