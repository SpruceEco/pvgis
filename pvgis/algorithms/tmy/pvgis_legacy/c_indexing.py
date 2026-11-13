"""C-exact daily layout and month indexing for legacy ``tmy_hourly``."""

from __future__ import annotations

import numpy as np

from pvgis.algorithms.tmy.pvgis_legacy.models import (
    PVGIS_LEGACY_MONTH_LENGTHS,
    PVGIS_LEGACY_MONTH_START,
)
from pvgis.log import log_function_call

MONTHS_PER_YEAR = 12


def legacy_is_leap_year(calendar_year: int) -> bool:
    """Leap-year test matching PVGIS ``tmy_hourly`` (``year % 4 == 0``)."""
    return calendar_year % 4 == 0


def legacy_num_years_for_daily_count(start_year: int, num_days: int) -> int:
    """Number of full calendar years covered by a sequential daily array."""
    year_count = 0
    remaining = num_days
    calendar_year = start_year
    while remaining > 0:
        year_days = 366 if legacy_is_leap_year(calendar_year) else 365
        remaining -= year_days
        year_count += 1
        calendar_year += 1
    return year_count


def legacy_calendar_years(start_year: int, num_years: int) -> list[int]:
    return list(range(start_year, start_year + num_years))


def _legacy_year_day_offsets(start_year: int, num_years: int) -> np.ndarray:
    offsets = np.zeros(num_years, dtype=int)
    offset = 0
    for year_index in range(1, num_years):
        calendar_year = start_year + year_index - 1
        offset += 366 if legacy_is_leap_year(calendar_year) else 365
        offsets[year_index] = offset
    return offsets


def _legacy_month_day_offset(month: int, calendar_year: int) -> int:
    """Month offset used by ``sortOneMonth`` and ``averageWindSpeedMonths``."""
    offset = PVGIS_LEGACY_MONTH_START[month]
    if month > 1 and legacy_is_leap_year(calendar_year):
        offset += 1
    return offset


def legacy_sort_all_days_month_offset(month: int, calendar_year: int) -> int:
    """Month offset inside one year for ``sortAllDays``.

    February stays 28 days. The extra day is inserted after February when
    ``calendar_year`` is divisible by 4, the same rule ``sortOneMonth`` uses.
    """
    offset = 0
    for month_index in range(month):
        offset += PVGIS_LEGACY_MONTH_LENGTHS[month_index]
        if month_index == 1 and legacy_is_leap_year(calendar_year):
            offset += 1
    return offset


def _legacy_month_daily_indices(
    month: int,
    *,
    start_year: int,
    num_years: int,
    year_day_offsets: np.ndarray,
    use_sort_all_days_offset: bool,
) -> np.ndarray:
    """Daily indices for one calendar month across all candidate years."""
    month_length = PVGIS_LEGACY_MONTH_LENGTHS[month]
    indices = np.empty(num_years * month_length, dtype=int)
    position = 0
    for year_index in range(num_years):
        calendar_year = start_year + year_index
        month_offset = (
            legacy_sort_all_days_month_offset(month, calendar_year)
            if use_sort_all_days_offset
            else _legacy_month_day_offset(month, calendar_year)
        )
        day_indices = year_day_offsets[year_index] + month_offset + np.arange(month_length)
        indices[position : position + month_length] = day_indices
        position += month_length
    return indices


def _legacy_sort_all_days_pooled(
    month: int,
    daily_values: np.ndarray,
    *,
    start_year: int,
    num_years: int,
    year_day_offsets: np.ndarray,
) -> np.ndarray:
    """Build the pooled, sorted daily array used by ``FinkelsteinSchafer``."""
    indices = _legacy_month_daily_indices(
        month,
        start_year=start_year,
        num_years=num_years,
        year_day_offsets=year_day_offsets,
        use_sort_all_days_offset=True,
    )
    pooled = daily_values[indices]
    pooled.sort()
    return pooled


def _legacy_sort_one_month(
    month: int,
    calendar_year: int,
    daily_values: np.ndarray,
    *,
    start_year: int,
    year_day_offsets: np.ndarray,
) -> np.ndarray:
    """Build the sorted single-year daily array used by ``FinkelsteinSchafer``."""
    month_length = PVGIS_LEGACY_MONTH_LENGTHS[month]
    year_index = calendar_year - start_year
    month_offset = _legacy_month_day_offset(month, calendar_year)
    indices = year_day_offsets[year_index] + month_offset + np.arange(month_length)
    values = np.sort(daily_values[indices])
    return values


def _legacy_finkelstein_schafer_statistic(
    month: int,
    pooled_sorted: np.ndarray,
    year_sorted: np.ndarray,
    *,
    num_years: int,
) -> float:
    month_length = PVGIS_LEGACY_MONTH_LENGTHS[month]
    reference = pooled_sorted[num_years * np.arange(month_length, dtype=int)]
    return float(np.abs(reference - year_sorted).sum())


@log_function_call
def legacy_average_wind_speed_months(
    daily_wind: np.ndarray,
    *,
    start_year: int,
    num_years: int,
) -> np.ndarray:
    """Replicate ``averageWindSpeedMonths`` flat ``avgWindSpeedMonth`` layout."""
    year_day_offsets = _legacy_year_day_offsets(start_year, num_years)
    slot_values = np.zeros(MONTHS_PER_YEAR * num_years, dtype=float)
    for month in range(MONTHS_PER_YEAR):
        indices = _legacy_month_daily_indices(
            month,
            start_year=start_year,
            num_years=num_years,
            year_day_offsets=year_day_offsets,
            use_sort_all_days_offset=False,
        ).reshape(num_years, PVGIS_LEGACY_MONTH_LENGTHS[month])
        slot_values[month::MONTHS_PER_YEAR] = daily_wind[indices].mean(axis=1)
    return slot_values


def legacy_long_term_monthly_wind(
    flat_monthly_wind: np.ndarray,
    *,
    num_years: int,
) -> np.ndarray:
    """Mean wind speed per calendar month across all candidate years."""
    return flat_monthly_wind.reshape(num_years, MONTHS_PER_YEAR).mean(axis=0)


@log_function_call
def calculate_legacy_finkelstein_schafer_statistics(
    daily_values: np.ndarray,
    *,
    start_year: int,
    num_years: int | None = None,
) -> tuple[np.ndarray, list[int]]:
    """Return FS statistics with shape ``(num_years, 12)`` and calendar years."""
    if num_years is None:
        num_years = legacy_num_years_for_daily_count(start_year, len(daily_values))
    years = legacy_calendar_years(start_year, num_years)
    year_day_offsets = _legacy_year_day_offsets(start_year, num_years)
    statistic = np.full((num_years, MONTHS_PER_YEAR), np.nan, dtype=float)

    for month in range(MONTHS_PER_YEAR):
        pooled = _legacy_sort_all_days_pooled(
            month,
            daily_values,
            start_year=start_year,
            num_years=num_years,
            year_day_offsets=year_day_offsets,
        )
        for year_index, calendar_year in enumerate(years):
            one_month = _legacy_sort_one_month(
                month,
                calendar_year,
                daily_values,
                start_year=start_year,
                year_day_offsets=year_day_offsets,
            )
            statistic[year_index, month] = _legacy_finkelstein_schafer_statistic(
                month,
                pooled,
                one_month,
                num_years=num_years,
            )

    return statistic, years
