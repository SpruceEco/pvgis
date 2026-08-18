"""Tests for TMY month selection, assembly, and boundary smoothing."""

import numpy as np
import pandas as pd
from xarray import DataArray

from pvgis.algorithms.tmy.assemble import (
    assemble_typical_meteorological_year,
    name_tmy_series,
    smooth_month_boundaries,
)
from pvgis.algorithms.tmy.month_selection import (
    combine_ranked_finkelstein_schafer_statistics,
    select_typical_months,
    typical_month_source_years,
)
from pvgis.algorithms.tmy.weighting_scheme_model import (
    MeteorologicalVariable,
    TypicalMeteorologicalMonthWeightingScheme,
)


def _hourly_temperature_series(years: list[int]) -> DataArray:
    timestamps = pd.date_range(
        f"{years[0]}-01-01",
        f"{years[-1]}-12-31 23:00",
        freq="h",
    )
    values = []
    for timestamp in timestamps:
        year_offset = 0.0 if timestamp.year == years[0] else 5.0
        month_offset = 0.1 * timestamp.month
        values.append(10.0 + year_offset + month_offset + timestamp.hour * 0.01)
    return DataArray(
        values,
        coords={"time": timestamps},
        dims=["time"],
        name="temperature",
    )


def _ranked_statistics_for_temperature(
    years: list[int],
) -> DataArray:
    months = np.arange(1, 13)
    ranks = []
    for _year in years:
        year_ranks = []
        for month in months:
            year_ranks.append(1 if _year == years[0] else 2)
        ranks.append(year_ranks)
    return DataArray(
        ranks,
        coords={"year": years, "month": months},
        dims=["year", "month"],
    )


def test_combine_ranked_statistics_iso_sums_ranks():
    ranked = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: DataArray(
            [[1, 2], [2, 1]],
            coords={"year": [2010, 2011], "month": [1, 2]},
            dims=["year", "month"],
        ),
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: DataArray(
            [[2, 1], [1, 2]],
            coords={"year": [2010, 2011], "month": [1, 2]},
            dims=["year", "month"],
        ),
    }

    combined = combine_ranked_finkelstein_schafer_statistics(
        ranked,
        TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4,
    )

    assert combined.sel(year=2010, month=1).values == 3
    assert combined.sel(year=2011, month=2).values == 3


def test_select_typical_months_uses_wind_tiebreak():
    combined = DataArray(
        [[3, 3], [3, 3], [3, 3]],
        coords={"year": [2010, 2011, 2012], "month": [1, 2]},
        dims=["year", "month"],
    )
    yearly_monthly_wind = DataArray(
        [[5.0, 6.0], [4.5, 6.0], [7.0, 6.0]],
        coords={"year": [2010, 2011, 2012], "month": [1, 2]},
        dims=["year", "month"],
    )
    long_term_monthly_wind = DataArray(
        [4.5, 6.0],
        coords={"month": [1, 2]},
        dims=["month"],
    )

    selected = select_typical_months(
        combined,
        weighting_scheme=TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4,
        yearly_monthly_wind=yearly_monthly_wind,
        long_term_monthly_wind=long_term_monthly_wind,
    )

    assert int(selected.sel(month=1).values) == 1


def test_assemble_typical_meteorological_year_concatenates_months():
    years = [2010, 2011]
    series = _hourly_temperature_series(years)
    ranked = _ranked_statistics_for_temperature(years)
    typical_month_indices = DataArray(
        [0, 1],
        coords={"month": [1, 2]},
        dims=["month"],
    )

    tmy = assemble_typical_meteorological_year(
        series,
        typical_month_indices,
        ranked,
    )

    assert tmy.sizes["time"] == 31 * 24 + 28 * 24
    assert int(tmy.tmy_month.values[0]) == 1
    assert int(tmy.tmy_month.values[-1]) == 2
    assert tmy.time.values[0] == np.datetime64("2010-01-01T00:00:00")
    assert tmy.time.values[-1] == np.datetime64("2011-02-28T23:00:00")
    assert int(tmy.source_year.values[0]) == 2010
    assert int(tmy.source_year.values[-1]) == 2011


def test_name_tmy_series_uses_snake_case_variable_key():
    series = DataArray([1.0, 2.0], dims=["time"], name="sis")
    named = name_tmy_series(
        series,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE.value,
    )
    assert named.name == "mean_global_horizontal_irradiance"


def test_assemble_typical_meteorological_year_preserves_half_hourly_frequency():
    years = [2010, 2011]
    timestamps = pd.date_range(
        f"{years[0]}-01-01",
        f"{years[-1]}-12-31 23:30",
        freq="30min",
    )
    series = DataArray(
        np.arange(len(timestamps), dtype=float),
        coords={"time": timestamps},
        dims=["time"],
        name="temperature",
    )
    ranked = _ranked_statistics_for_temperature(years)
    typical_month_indices = DataArray(
        [0, 1],
        coords={"month": [1, 2]},
        dims=["month"],
    )

    tmy = assemble_typical_meteorological_year(
        series,
        typical_month_indices,
        ranked,
    )

    assert tmy.sizes["time"] == (31 + 28) * 48
    assert tmy.time.values[0] == np.datetime64("2010-01-01T00:00:00")
    assert tmy.time.values[1] == np.datetime64("2010-01-01T00:30:00")
    assert tmy.time.values[-1] == np.datetime64("2011-02-28T23:30:00")


def test_assemble_typical_meteorological_year_can_remap_to_reference_year():
    years = [2010, 2011]
    series = _hourly_temperature_series(years)
    ranked = _ranked_statistics_for_temperature(years)
    typical_month_indices = DataArray(
        [0, 1],
        coords={"month": [1, 2]},
        dims=["month"],
    )

    tmy = assemble_typical_meteorological_year(
        series,
        typical_month_indices,
        ranked,
        reference_year=2000,
        use_source_year_calendar=False,
    )

    assert tmy.time.values[0] == np.datetime64("2000-01-01T00:00:00")
    assert int(tmy.source_year.values[0]) == 2010
    assert int(tmy.source_year.values[-1]) == 2011


def test_smooth_month_boundaries_reduces_discontinuity():
    values = np.concatenate(
        [
            np.full(8, 0.0),
            np.full(8, 10.0),
            np.zeros(8),
            np.full(8, 10.0),
        ]
    )
    tmy = DataArray(
        values,
        coords={
            "time": pd.date_range("2000-01-01", periods=len(values), freq="h"),
            "tmy_month": ("time", [1] * 16 + [2] * 16),
            "source_year": ("time", [2010] * len(values)),
        },
        dims=["time"],
    )

    smoothed = smooth_month_boundaries(tmy, boundary_hours=4)
    raw_jump = abs(values[15] - values[16])
    smoothed_jump = abs(
        float(smoothed.isel(time=15).values) - float(smoothed.isel(time=16).values)
    )
    assert smoothed_jump <= raw_jump


def test_typical_month_source_years_maps_indices():
    ranked = DataArray(
        [[1, 2]],
        coords={"year": [2015], "month": [1, 2]},
        dims=["year", "month"],
    )
    typical_month_indices = DataArray([0], coords={"month": [1]}, dims=["month"])
    source_years = typical_month_source_years(typical_month_indices, ranked)
    assert source_years.values[0] == 2015
