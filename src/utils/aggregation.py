"""Aggregation helpers for query analytics.

All functions operate on plain Python data structures (lists / dicts)
so they can be used both in async API handlers and in Celery tasks.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Sequence


def group_by_week(
    records: Sequence[dict[str, Any]],
    timestamp_key: str = "timestamp",
    value_key: str | None = None,
) -> list[int | float]:
    """Group records into ISO-week buckets and return counts or sums.

    Args:
        records: Sequence of dicts, each with a timestamp field.
        timestamp_key: Key used to extract the datetime.
        value_key: If provided, sum this field per week instead of counting.

    Returns:
        Ordered list of weekly counts/sums (oldest first).
    """
    if not records:
        return []

    buckets: dict[tuple[int, int], float] = defaultdict(float)

    for rec in records:
        ts = rec[timestamp_key]
        if isinstance(ts, str):
            ts = datetime.fromisoformat(ts)
        iso_year, iso_week, _ = ts.isocalendar()
        key = (iso_year, iso_week)
        if value_key is not None:
            buckets[key] += float(rec.get(value_key, 0))
        else:
            buckets[key] += 1

    # Return in chronological order
    return [buckets[k] for k in sorted(buckets)]


def group_by_field(
    records: Sequence[dict[str, Any]],
    field: str,
) -> dict[str, list[dict[str, Any]]]:
    """Partition records by the value of *field*."""
    result: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in records:
        result[str(rec.get(field, "unknown"))].append(rec)
    return dict(result)


def satisfaction_to_numeric(rating: str | None) -> float:
    """Convert satisfaction enum to numeric [0, 1] scale."""
    mapping = {
        "thumbs_up": 1.0,
        "thumbs_down": 0.0,
        "neutral": 0.5,
    }
    return mapping.get(rating or "neutral", 0.5)


def safe_mean(values: Sequence[float | int]) -> float:
    """Compute arithmetic mean, returning 0.0 for empty sequences."""
    if not values:
        return 0.0
    return sum(values) / len(values)


def date_range_filter(
    records: Sequence[dict[str, Any]],
    months: int,
    timestamp_key: str = "timestamp",
) -> list[dict[str, Any]]:
    """Return records from the last *months* months."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=months * 30)
    result: list[dict[str, Any]] = []
    for rec in records:
        ts = rec[timestamp_key]
        if isinstance(ts, str):
            ts = datetime.fromisoformat(ts)
        if ts >= cutoff:
            result.append(rec)
    return result
