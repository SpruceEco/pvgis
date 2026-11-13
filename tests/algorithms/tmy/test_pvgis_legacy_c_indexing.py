"""Tests for C-exact legacy ``tmy_hourly`` indexing."""

import numpy as np

from pvgis.algorithms.tmy.pvgis_legacy.c_indexing import (
    calculate_legacy_finkelstein_schafer_statistics,
    legacy_num_years_for_daily_count,
    legacy_sort_all_days_month_offset,
)


def test_sort_all_days_uses_calendar_year_for_february_leap_skip():
    # ``month`` is 0-based (2 = March). 2004 and 2008 are leap years; 2005 is not.
    assert legacy_sort_all_days_month_offset(month=2, calendar_year=2004) == 60
    assert legacy_sort_all_days_month_offset(month=2, calendar_year=2005) == 59
    assert legacy_sort_all_days_month_offset(month=2, calendar_year=2008) == 60


def test_single_non_leap_start_year_has_zero_finkelstein_schafer():
    # One year has nothing to disagree with. A start year that is not divisible
    # by 4 used to shift March–December in the pooled sample only.
    daily_values = np.arange(365, dtype=float)
    statistic, years = calculate_legacy_finkelstein_schafer_statistics(
        daily_values,
        start_year=2005,
        num_years=1,
    )
    assert years == [2005]
    assert np.all(statistic == 0.0)


def test_legacy_num_years_for_2005_2023_dump():
    start_year = 2005
    num_days = 166536 // 24
    assert legacy_num_years_for_daily_count(start_year, num_days) == 19


