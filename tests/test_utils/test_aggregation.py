"""Tests for aggregation utilities."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.utils.aggregation import (
    date_range_filter,
    group_by_field,
    group_by_week,
    safe_mean,
    satisfaction_to_numeric,
)


class TestGroupByWeek:
    def test_basic_grouping(self):
        now = datetime.now(timezone.utc)
        records = [
            {"timestamp": now, "value": 1},
            {"timestamp": now - timedelta(days=1), "value": 2},
            {"timestamp": now - timedelta(days=8), "value": 3},
        ]
        result = group_by_week(records)
        assert isinstance(result, list)
        assert len(result) >= 1

    def test_empty_records(self):
        assert group_by_week([]) == []

    def test_value_key_sum(self):
        now = datetime.now(timezone.utc)
        records = [
            {"timestamp": now, "amount": 10},
            {"timestamp": now, "amount": 20},
        ]
        result = group_by_week(records, value_key="amount")
        assert sum(result) == 30

    def test_string_timestamps(self):
        records = [
            {"timestamp": "2026-01-15T10:00:00+00:00"},
            {"timestamp": "2026-01-16T10:00:00+00:00"},
        ]
        result = group_by_week(records)
        assert len(result) >= 1


class TestGroupByField:
    def test_basic_grouping(self):
        records = [
            {"category": "Parking", "value": 1},
            {"category": "Parking", "value": 2},
            {"category": "Height", "value": 3},
        ]
        result = group_by_field(records, "category")
        assert len(result["Parking"]) == 2
        assert len(result["Height"]) == 1

    def test_missing_field(self):
        records = [{"other": "x"}]
        result = group_by_field(records, "category")
        assert "unknown" in result


class TestSatisfactionToNumeric:
    def test_thumbs_up(self):
        assert satisfaction_to_numeric("thumbs_up") == 1.0

    def test_thumbs_down(self):
        assert satisfaction_to_numeric("thumbs_down") == 0.0

    def test_neutral(self):
        assert satisfaction_to_numeric("neutral") == 0.5

    def test_none(self):
        assert satisfaction_to_numeric(None) == 0.5

    def test_unknown(self):
        assert satisfaction_to_numeric("unknown_value") == 0.5


class TestSafeMean:
    def test_normal(self):
        assert safe_mean([1, 2, 3]) == 2.0

    def test_empty(self):
        assert safe_mean([]) == 0.0

    def test_single(self):
        assert safe_mean([5]) == 5.0


class TestDateRangeFilter:
    def test_filters_old_records(self):
        now = datetime.now(timezone.utc)
        records = [
            {"timestamp": now, "v": 1},
            {"timestamp": now - timedelta(days=400), "v": 2},
        ]
        result = date_range_filter(records, months=6)
        assert len(result) == 1
        assert result[0]["v"] == 1

    def test_keeps_recent(self):
        now = datetime.now(timezone.utc)
        records = [{"timestamp": now, "v": i} for i in range(5)]
        result = date_range_filter(records, months=1)
        assert len(result) == 5
