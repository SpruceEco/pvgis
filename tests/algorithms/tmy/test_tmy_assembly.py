"""Tests for TMY month selection, assembly, and boundary smoothing."""

import numpy as np
import pandas as pd
import pytest
from xarray import DataArray

from pvgis.algorithms.tmy.assemble import (
    applies_month_boundary_smoothing,
    assemble_typical_meteorological_year,
    name_tmy_series,
    smooth_month_boundaries,
    smooth_tmy_statistics_by_variable,
)
from pvgis.constants import TMY_COLUMN_NAME
from pvgis.algorithms.tmy.month_selection import (
    combine_ranked_finkelstein_schafer_statistics,
    reject_incompletely_covered_months,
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


def test_reject_incompletely_covered_months_excludes_truncated_month():
    # December 2011 stops a day early, so it must not be selectable even
    # though an absent or short month otherwise scores best.
    timestamps = pd.date_range("2010-01-01", "2011-12-30 23:00", freq="h")
    combined = DataArray(
        [[5.0, 5.0], [5.0, 0.0]],
        coords={"year": [2010, 2011], "month": [1, 12]},
        dims=["year", "month"],
    )

    usable = reject_incompletely_covered_months(combined, timestamps)

    assert usable.sel(year=2011, month=12).values == np.inf
    assert usable.sel(year=2010, month=12).values == 5.0
    assert int(usable.argmin(dim="year").sel(month=12).values) == 0


def test_reject_incompletely_covered_months_raises_when_month_never_complete():
    timestamps = pd.date_range("2010-01-01", "2010-11-30 23:00", freq="h")
    combined = DataArray(
        [[5.0, 0.0]],
        coords={"year": [2010], "month": [1, 12]},
        dims=["year", "month"],
    )

    with pytest.raises(ValueError, match="complete calendar month"):
        reject_incompletely_covered_months(combined, timestamps)


def test_reject_incompletely_covered_months_keeps_leap_february_without_leap_day():
    # 2012 is a leap year; many climate products omit 29 February. That must
    # not make February 2012 unselectable, even when it scores best.
    timestamps = pd.date_range("2011-01-01", "2012-12-31 23:00", freq="h")
    timestamps = timestamps[~((timestamps.month == 2) & (timestamps.day == 29))]
    combined = DataArray(
        [[5.0, 5.0], [5.0, 0.0]],
        coords={"year": [2011, 2012], "month": [1, 2]},
        dims=["year", "month"],
    )

    usable = reject_incompletely_covered_months(combined, timestamps)

    assert usable.sel(year=2012, month=2).values == 0.0
    assert usable.sel(year=2011, month=2).values == 5.0
    assert int(usable.argmin(dim="year").sel(month=2).values) == 1


def test_reject_incompletely_covered_months_keeps_full_leap_february():
    timestamps = pd.date_range("2012-01-01", "2012-12-31 23:00", freq="h")
    combined = DataArray(
        [[5.0, 1.0]],
        coords={"year": [2012], "month": [1, 2]},
        dims=["year", "month"],
    )

    usable = reject_incompletely_covered_months(combined, timestamps)

    assert usable.sel(year=2012, month=2).values == 1.0


def test_reject_incompletely_covered_months_excludes_truncated_leap_february():
    # 27 days is incomplete even though the leap day itself is optional.
    timestamps = pd.date_range("2011-01-01", "2012-02-27 23:00", freq="h")
    combined = DataArray(
        [[5.0, 5.0], [5.0, 0.0]],
        coords={"year": [2011, 2012], "month": [1, 2]},
        dims=["year", "month"],
    )

    usable = reject_incompletely_covered_months(combined, timestamps)

    assert usable.sel(year=2012, month=2).values == np.inf
    assert usable.sel(year=2011, month=2).values == 5.0
    assert int(usable.argmin(dim="year").sel(month=2).values) == 0


def test_reject_incompletely_covered_months_intersects_series_coverage():
    # Irradiance is complete through 2011; temperature stops a day early in
    # December 2011. The shared source year cannot be 2011.
    temperature = pd.date_range("2010-01-01", "2011-12-30 23:00", freq="h")
    irradiance = pd.date_range("2010-01-01", "2011-12-31 23:00", freq="h")
    combined = DataArray(
        [[5.0, 5.0], [5.0, 0.0]],
        coords={"year": [2010, 2011], "month": [1, 12]},
        dims=["year", "month"],
    )

    usable = reject_incompletely_covered_months(
        combined, [temperature, irradiance]
    )

    assert usable.sel(year=2011, month=12).values == np.inf
    assert usable.sel(year=2010, month=12).values == 5.0
    assert int(usable.argmin(dim="year").sel(month=12).values) == 0


def test_reject_incompletely_covered_months_requires_a_shared_complete_year():
    # Temperature has a complete December only in 2010; irradiance only in 2011.
    temperature = pd.date_range("2010-01-01", "2011-12-30 23:00", freq="h")
    irradiance = pd.DatetimeIndex(
        np.concatenate(
            [
                pd.date_range("2010-01-01", "2010-12-30 23:00", freq="h"),
                pd.date_range("2011-01-01", "2011-12-31 23:00", freq="h"),
            ]
        )
    )
    combined = DataArray(
        [[5.0, 5.0], [5.0, 0.0]],
        coords={"year": [2010, 2011], "month": [1, 12]},
        dims=["year", "month"],
    )

    with pytest.raises(ValueError, match="complete calendar month"):
        reject_incompletely_covered_months(combined, [temperature, irradiance])


def test_assemble_typical_meteorological_year_drops_leap_day():
    years = [2011, 2012]
    series = _hourly_temperature_series(years)
    ranked = _ranked_statistics_for_temperature(years)
    typical_month_indices = DataArray(
        [1, 1],
        coords={"month": [1, 2]},
        dims=["month"],
    )

    tmy = assemble_typical_meteorological_year(
        series,
        typical_month_indices,
        ranked,
    )
    times = pd.DatetimeIndex(tmy.get_index("time"))

    assert tmy.sizes["time"] == (31 + 28) * 24
    assert not ((times.month == 2) & (times.day == 29)).any()
    assert times[-1] == pd.Timestamp("2012-02-28 23:00")


def test_assemble_typical_meteorological_year_skips_leap_day_when_remapping():
    # 29 February from 2012 must not spill into March when laid onto a
    # non-leap reference year.
    years = [2011, 2012]
    series = _hourly_temperature_series(years)
    ranked = _ranked_statistics_for_temperature(years)
    typical_month_indices = DataArray(
        [1, 1],
        coords={"month": [1, 2]},
        dims=["month"],
    )

    tmy = assemble_typical_meteorological_year(
        series,
        typical_month_indices,
        ranked,
        reference_year=2011,
        use_source_year_calendar=False,
    )
    times = pd.DatetimeIndex(tmy.get_index("time"))

    assert tmy.sizes["time"] == (31 + 28) * 24
    assert not ((times.month == 2) & (times.day == 29)).any()
    assert not (times.month == 3).any()
    assert times[0] == pd.Timestamp("2011-01-01")
    assert times[-1] == pd.Timestamp("2011-02-28 23:00")
    assert int(tmy.source_year.values[-1]) == 2012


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
        name=MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE.value,
    )

    smoothed = smooth_month_boundaries(tmy, boundary_hours=4)
    raw_jump = abs(values[15] - values[16])
    smoothed_jump = abs(
        float(smoothed.isel(time=15).values) - float(smoothed.isel(time=16).values)
    )
    assert smoothed_jump <= raw_jump


def test_smooth_month_boundaries_skips_solar_irradiance():
    values = np.concatenate([np.full(16, 0.0), np.full(16, 500.0)])
    tmy = DataArray(
        values,
        coords={
            "time": pd.date_range("2000-01-01", periods=len(values), freq="h"),
            "tmy_month": ("time", [1] * 16 + [2] * 16),
            "source_year": ("time", [2010] * len(values)),
        },
        dims=["time"],
        name=MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE.value,
    )

    assert not applies_month_boundary_smoothing(
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
    )
    assert applies_month_boundary_smoothing(
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE
    )
    smoothed = smooth_month_boundaries(tmy, boundary_hours=4)
    np.testing.assert_array_equal(smoothed.values, values)


def test_smooth_tmy_statistics_by_variable_skips_only_solar():
    time = pd.date_range("2000-01-01", periods=32, freq="h")
    coords = {
        "time": time,
        "tmy_month": ("time", [1] * 16 + [2] * 16),
        "source_year": ("time", [2010] * 32),
    }
    temperature_values = np.concatenate([np.full(16, 0.0), np.full(16, 10.0)])
    ghi_values = np.concatenate([np.full(16, 0.0), np.full(16, 500.0)])
    statistics = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: DataArray(
                temperature_values,
                coords=coords,
                dims=["time"],
                name=MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE.value,
            )
        },
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: {
            TMY_COLUMN_NAME: DataArray(
                ghi_values,
                coords=coords,
                dims=["time"],
                name=MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE.value,
            )
        },
    }

    smoothed = smooth_tmy_statistics_by_variable(statistics, boundary_hours=4)
    temperature = smoothed[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE][
        TMY_COLUMN_NAME
    ]
    ghi = smoothed[MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE][TMY_COLUMN_NAME]
    assert abs(float(temperature.values[15]) - float(temperature.values[16])) < 10.0
    np.testing.assert_array_equal(ghi.values, ghi_values)


def test_smooth_month_boundaries_clips_relative_humidity_overshoot():
    values = np.concatenate([np.full(16, 100.0), np.full(16, 90.0)])
    tmy = DataArray(
        values,
        coords={
            "time": pd.date_range("2000-01-01", periods=len(values), freq="h"),
            "tmy_month": ("time", [1] * 16 + [2] * 16),
            "source_year": ("time", [2010] * len(values)),
        },
        dims=["time"],
        name=MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY.value,
    )

    smoothed = smooth_month_boundaries(tmy, boundary_hours=8)
    assert float(np.nanmax(smoothed.values)) <= 100.0
    assert float(np.nanmin(smoothed.values)) >= 0.0


def test_smooth_month_boundaries_clips_non_negative_wind_speed():
    values = np.concatenate([np.full(16, 0.0), np.full(16, 10.0)])
    tmy = DataArray(
        values,
        coords={
            "time": pd.date_range("2000-01-01", periods=len(values), freq="h"),
            "tmy_month": ("time", [1] * 16 + [2] * 16),
            "source_year": ("time", [2010] * len(values)),
        },
        dims=["time"],
        name=MeteorologicalVariable.MEAN_WIND_SPEED.value,
    )

    smoothed = smooth_month_boundaries(tmy, boundary_hours=8)
    assert float(np.nanmin(smoothed.values)) >= 0.0


def test_smooth_month_boundaries_wraps_wind_direction():
    # Upward join fit would otherwise exceed 360 without wrapping.
    values = np.concatenate([np.full(16, 350.0), np.full(16, 355.0)])
    tmy = DataArray(
        values,
        coords={
            "time": pd.date_range("2000-01-01", periods=len(values), freq="h"),
            "tmy_month": ("time", [1] * 16 + [2] * 16),
            "source_year": ("time", [2010] * len(values)),
        },
        dims=["time"],
        name=MeteorologicalVariable.WIND_DIRECTION.value,
    )

    smoothed = smooth_month_boundaries(tmy, boundary_hours=8)
    assert float(np.nanmin(smoothed.values)) >= 0.0
    assert float(np.nanmax(smoothed.values)) < 360.0


def test_smooth_tmy_statistics_caps_dew_point_to_dry_bulb():
    time = pd.date_range("2000-01-01", periods=32, freq="h")
    coords = {
        "time": time,
        "tmy_month": ("time", [1] * 16 + [2] * 16),
        "source_year": ("time", [2010] * 32),
    }
    dry_bulb_values = np.concatenate([np.full(16, 0.0), np.full(16, 10.0)])
    # Larger step than dry-bulb so the independent fit can overshoot above it.
    dew_point_values = np.concatenate([np.full(16, -1.0), np.full(16, 12.0)])
    statistics = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: DataArray(
                dry_bulb_values,
                coords=coords,
                dims=["time"],
                name=MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE.value,
            )
        },
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: {
            TMY_COLUMN_NAME: DataArray(
                dew_point_values,
                coords=coords,
                dims=["time"],
                name=MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE.value,
            )
        },
    }

    smoothed = smooth_tmy_statistics_by_variable(statistics, boundary_hours=8)
    dry_bulb = smoothed[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE][
        TMY_COLUMN_NAME
    ].values
    dew_point = smoothed[MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE][
        TMY_COLUMN_NAME
    ].values
    assert np.all(dew_point <= dry_bulb + 1e-9)


def test_typical_month_source_years_maps_indices():
    ranked = DataArray(
        [[1, 2]],
        coords={"year": [2015], "month": [1, 2]},
        dims=["year", "month"],
    )
    typical_month_indices = DataArray([0], coords={"month": [1]}, dims=["month"])
    source_years = typical_month_source_years(typical_month_indices, ranked)
    assert source_years.values[0] == 2015
