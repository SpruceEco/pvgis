"""Tests for the legacy PVGIS Finkelstein-Schafer implementation."""

import numpy as np
import pandas as pd
from xarray import DataArray

from pvgis.algorithms.tmy.finkelstein_schafer import calculate_finkelstein_schafer_statistics
from pvgis.algorithms.tmy.pvgis_legacy.finkelstein_schafer import (
    calculate_pvgis_finkelstein_schafer_statistics,
    calculate_weighted_pvgis_legacy_finkelstein_schafer_statistics,
)
from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
)
from pvgis.constants import (
    DAILY_STATISTICS_COLUMN_NAME,
    FINKELSTEIN_SCHAEFER_METHOD_COLUMN_NAME,
    RANKED_COLUMN_NAME,
    YEARLY_MONTHLY_ECDFS_COLUMN_NAME,
)


def _daily_hourly_series(years: list[int], january_values: dict[int, list[float]]) -> DataArray:
    """Build an hourly series whose calendar-day means match ``january_values``.

    Legacy FS uses sequential 24-hour blocks, so each calendar day is 24 identical
    hourly samples. Remaining January days are filled with a large sentinel so the
    C 31-day month layout stays valid without NaNs.
    """
    january_fill = 100.0
    timestamps: list[pd.Timestamp] = []
    values: list[float] = []
    for year in years:
        for day in range(1, 32):
            day_value = (
                january_values[year][day - 1]
                if day <= len(january_values[year])
                else january_fill
            )
            for hour in range(24):
                timestamps.append(pd.Timestamp(year=year, month=1, day=day, hour=hour))
                values.append(day_value)
        for month in range(2, 13):
            days_in_month = 30 if month in {4, 6, 9, 11} else 31
            if month == 2:
                days_in_month = (
                    29 if pd.Timestamp(year=year, month=2, day=1).is_leap_year else 28
                )
            for day in range(1, days_in_month + 1):
                for hour in range(24):
                    timestamps.append(
                        pd.Timestamp(year=year, month=month, day=day, hour=hour)
                    )
                    values.append(float(month))

    return DataArray(
        values,
        coords={"time": pd.DatetimeIndex(timestamps)},
        dims=["time"],
        name="temperature",
    )


def test_calculate_pvgis_finkelstein_schafer_statistics_matches_legacy_formula():
    years = [2010, 2011]
    january_values = {
        2010: [1.0, 2.0, 3.0],
        2011: [4.0, 5.0, 6.0],
    }
    series = _daily_hourly_series(years, january_values)

    fs, _ = calculate_pvgis_finkelstein_schafer_statistics(series)

    january_fill = 100.0
    january_2010 = np.array(january_values[2010] + [january_fill] * 28)
    january_2011 = np.array(january_values[2011] + [january_fill] * 28)
    pooled_sorted = np.sort(np.concatenate([january_2010, january_2011]))
    year_2010_sorted = np.sort(january_2010)
    year_2011_sorted = np.sort(january_2011)
    reference = pooled_sorted[2 * np.arange(31)]
    expected_2010 = float(np.abs(reference - year_2010_sorted).sum())
    expected_2011 = float(np.abs(reference - year_2011_sorted).sum())

    assert fs.sel(year=2010, month=1).values == expected_2010
    assert fs.sel(year=2011, month=1).values == expected_2011


def test_pvgis_and_iso_methods_can_differ():
    times = pd.date_range("2018-01-01", "2020-12-31 23:00", freq="h")
    values = 10 + 5 * np.sin(np.arange(len(times)) / 100)
    series = DataArray(values, coords={"time": times}, dims=["time"])

    iso_fs, *_ = calculate_finkelstein_schafer_statistics(series)
    pvgis_fs, _ = calculate_pvgis_finkelstein_schafer_statistics(series)

    assert iso_fs.shape == pvgis_fs.shape
    assert not np.allclose(iso_fs.values, pvgis_fs.values)


def test_calculate_weighted_pvgis_legacy_finkelstein_schafer_statistics():
    times = pd.date_range("2018-01-01", "2019-12-31 23:00", freq="h")
    values = 10 + np.sin(np.arange(len(times)) / 50)
    series = DataArray(values, coords={"time": times}, dims=["time"])

    results = calculate_weighted_pvgis_legacy_finkelstein_schafer_statistics(
        series,
        meteorological_variable=PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
        weighting_scheme=PvgisLegacyWeightingScheme.ISO,
    )

    assert results[FINKELSTEIN_SCHAEFER_METHOD_COLUMN_NAME] == "PVGIS-legacy-sorted"
    assert RANKED_COLUMN_NAME in results
    assert DAILY_STATISTICS_COLUMN_NAME in results
    assert YEARLY_MONTHLY_ECDFS_COLUMN_NAME not in results


def test_legacy_daily_statistics_use_calendar_dates():
    times = pd.date_range("2005-01-01", "2006-12-31 23:00", freq="h")
    values = 10 + np.sin(np.arange(len(times)) / 50)
    series = DataArray(values, coords={"time": times}, dims=["time"])

    _, daily_statistics = calculate_pvgis_finkelstein_schafer_statistics(series)

    assert "time" in daily_statistics.coords
    assert pd.Timestamp(daily_statistics.time.values[0]) == pd.Timestamp("2005-01-01")
    assert len(daily_statistics.time) == len(daily_statistics["mean"])
