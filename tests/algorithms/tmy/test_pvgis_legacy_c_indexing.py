"""Tests for C-exact legacy ``tmy_hourly`` indexing."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from pvgis.algorithms.tmy.pvgis_legacy.c_indexing import (
    calculate_legacy_finkelstein_schafer_statistics,
    legacy_average_wind_speed_months,
    legacy_num_years_for_daily_count,
    legacy_sort_all_days_month_offset,
)
from pvgis.algorithms.tmy.pvgis_legacy.daily_statistics import (
    calculate_pvgis_legacy_daily_beam_coefficient,
    calculate_pvgis_legacy_sequential_daily_values,
)
from pvgis.algorithms.tmy.pvgis_legacy.finkelstein_schafer import (
    calculate_pvgis_finkelstein_schafer_statistics,
)
from pvgis.algorithms.tmy.pvgis_legacy.month_selection import (
    combine_pvgis_legacy_finkelstein_schafer_statistics,
    select_typical_months_pvgis_legacy,
)
from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
)


def test_sort_all_days_uses_year_index_for_february_leap_skip():
    # ``month`` is 0-based in C (2 = March); leap skip uses year index ``y % 4``.
    assert legacy_sort_all_days_month_offset(month=2, year_index=0) == 60
    assert legacy_sort_all_days_month_offset(month=2, year_index=1) == 59
    assert legacy_sort_all_days_month_offset(month=2, year_index=4) == 60


def test_legacy_num_years_for_2005_2023_dump():
    start_year = 2005
    num_days = 166536 // 24
    assert legacy_num_years_for_daily_count(start_year, num_days) == 19


@pytest.mark.parametrize(
    "all_values_path",
    [Path("/mnt/c/Users/alekf/Downloads/all_values (1).txt")],
)
def test_legacy_month_selection_matches_c_reference(all_values_path: Path):
    if not all_values_path.exists():
        pytest.skip(f"Reference dump not available: {all_values_path}")

    reference_csv = Path(
        "/mnt/c/Users/alekf/Downloads/tmy_45.815_8.610_2005_2023 (3).csv"
    )
    if not reference_csv.exists():
        pytest.skip(f"Reference CSV not available: {reference_csv}")

    frame = pd.read_csv(all_values_path, sep=r"\s+")
    times = pd.date_range("2005-01-01", "2023-12-31 23:00", freq="h")
    frame = frame.iloc[: len(times)].copy()
    frame["time"] = times
    frame["sis"] = frame["beamCoefficient"] + frame["diffCoefficient"]

    start_year = 2005
    times_index = pd.DatetimeIndex(frame["time"])
    t2m = xr.DataArray(
        frame["temperature"].astype(float).values,
        coords={"time": times_index},
        dims=["time"],
    )
    rh = xr.DataArray(
        frame["relHumidity"].astype(float).values,
        coords={"time": times_index},
        dims=["time"],
    )
    ghi = xr.DataArray(
        frame["sis"].astype(float).values,
        coords={"time": times_index},
        dims=["time"],
    )
    dhi = xr.DataArray(
        frame["diffCoefficient"].astype(float).values,
        coords={"time": times_index},
        dims=["time"],
    )
    wind = xr.DataArray(
        frame["windSpeed"].astype(float).values,
        coords={"time": times_index},
        dims=["time"],
    )

    beam_daily = calculate_pvgis_legacy_daily_beam_coefficient(ghi, dhi)
    fs_statistics = {
        PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: (
            calculate_pvgis_finkelstein_schafer_statistics(
                None, daily_mean_series=beam_daily
            )[0]
        ),
        PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: (
            calculate_pvgis_finkelstein_schafer_statistics(t2m)[0]
        ),
        PvgisLegacyMeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: (
            calculate_pvgis_finkelstein_schafer_statistics(rh)[0]
        ),
    }
    combined = combine_pvgis_legacy_finkelstein_schafer_statistics(
        fs_statistics,
        PvgisLegacyWeightingScheme.ISO,
    )
    daily_wind = calculate_pvgis_legacy_sequential_daily_values(wind)
    num_years = legacy_num_years_for_daily_count(start_year, len(daily_wind))
    flat_wind = legacy_average_wind_speed_months(
        daily_wind,
        start_year=start_year,
        num_years=num_years,
    )
    selected = select_typical_months_pvgis_legacy(
        combined,
        weighting_scheme=PvgisLegacyWeightingScheme.ISO,
        flat_monthly_wind=flat_wind,
        num_years=num_years,
    )
    years = combined.year.values
    selected_years = {
        int(month): int(years[int(selected.sel(month=month).values)])
        for month in range(1, 13)
    }

    reference = pd.read_csv(reference_csv, skiprows=5, nrows=12, names=["month", "year"])
    reference_years = {
        int(row.month): int(row.year) for row in reference.itertuples(index=False)
    }

    assert selected_years == reference_years
