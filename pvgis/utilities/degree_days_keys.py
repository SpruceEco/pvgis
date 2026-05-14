"""Helpers for degree-days period keys: tuple → string, sorted dicts."""

from __future__ import annotations

from pvgis.algorithms.degree_days.models import PeriodForDegreeDays


def period_key_to_str(key: tuple, period: PeriodForDegreeDays) -> str:
    """Convert period tuple to a JSON-friendly sortable string key."""
    if period == PeriodForDegreeDays.DAILY and len(key) == 3:
        return f"{key[0]:04d}-{key[1]:02d}-{key[2]:02d}"
    if period == PeriodForDegreeDays.MONTHLY and len(key) == 2:
        return f"{key[0]:04d}-{key[1]:02d}"
    if period == PeriodForDegreeDays.WEEKLY and len(key) == 2:
        return f"{key[0]:04d}-W{key[1]:02d}"
    if period == PeriodForDegreeDays.YEARLY and len(key) == 1:
        return f"{key[0]:04d}"
    return "/".join(str(k) for k in key)


def build_sorted_keyed_dict(
    keys: list, values: list, period: PeriodForDegreeDays
) -> dict:
    """Build dict with string keys (sortable), sorted by key."""
    items = [(period_key_to_str(k, period), v) for k, v in zip(keys, values)]
    items.sort(key=lambda x: x[0])
    return dict(items)
