"""Tests for TMY plotting."""

from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import numpy as np
import pandas as pd
import xarray as xr

from pvgis.algorithms.tmy.models import (
    FinkelsteinSchaferStatisticModel,
)
from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.api.tmy.plot import (
    _format_fs_month_labels,
    _format_fs_year_labels,
    _tmy_month_annotation_text,
    _source_year_for_month,
    _typical_month_at_source_time,
    plot_daily_statistics,
    plot_finkelstein_schafer_statistic,
    plot_tmy,
    resolve_tmy_plot_function,
)
from pvgis.api.tmy.tmy import calculate_tmy
from pvgis.constants import TMY_COLUMN_NAME, TYPICAL_MONTHS_COLUMN_NAME


def test_plot_tmy_uses_selected_source_years_not_calendar_reference_year(tmp_path):
    results = calculate_tmy(
        time_series=Path("data/sample_era5landplus_t2m_over_esti.nc"),
        meteorological_variables=[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE],
        longitude=8.6,
        latitude=45.8,
        start_time=datetime(2014, 1, 1),
        end_time=datetime(2016, 12, 31),
    )
    variable = MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE
    variable_statistics = results[variable]
    tmy = variable_statistics[TMY_COLUMN_NAME]
    typical_months = variable_statistics[TYPICAL_MONTHS_COLUMN_NAME]
    fs = variable_statistics[FinkelsteinSchaferStatisticModel.finkelsteinschafer]
    input_series = variable_statistics[variable]

    assert len(set(int(year) for year in tmy.source_year.values)) > 1

    january = _typical_month_at_source_time(
        month=1,
        source_year=_source_year_for_month(1, typical_months, fs),
        tmy_data=tmy,
        input_series=input_series,
        uses_reference_year=True,
    )
    assert pd.Timestamp(january.time.values[0]).year != 2014 or len(
        { _source_year_for_month(month, typical_months, fs) for month in range(1, 13) }
    ) > 1

    plot_path = tmp_path / "tmy.png"
    plot_tmy(
        tmy_series=tmy,
        variable="t2m",
        finkelstein_schafer_statistic=fs,
        typical_months=typical_months,
        input_series=input_series,
        plot_path=str(plot_path),
        to_file=True,
    )

    assert plot_path.exists()
    assert plot_path.stat().st_size > 0


def test_plot_tmy_without_input_series(tmp_path):
    times = pd.date_range("2014-01-01", periods=48, freq="h")
    tmy = xr.DataArray(
        np.arange(48, dtype=float),
        coords={
            "time": times,
            "source_year": ("time", [2014] * 48),
            "tmy_month": ("time", [1] * 48),
        },
        dims="time",
        name="mean_direct_horizontal_irradiance",
    )
    typical_months = xr.DataArray([0], coords={"month": [1]}, dims="month")
    finkelstein_schafer = xr.DataArray(
        [[0.0]],
        coords={"year": [2014], "month": [1]},
        dims=("year", "month"),
    )
    plot_path = tmp_path / "tmy.png"
    plot_tmy(
        tmy_series=tmy,
        variable=tmy.name,
        finkelstein_schafer_statistic=finkelstein_schafer,
        typical_months=typical_months,
        input_series=None,
        plot_path=str(plot_path),
        to_file=True,
    )
    assert plot_path.exists()
    assert plot_path.stat().st_size > 0


def test_plot_daily_statistics_with_time_and_min_max(tmp_path):
    daily_times = pd.date_range("2014-01-01", periods=2, freq="D")
    dataset = xr.Dataset(
        {
            "mean": (["time"], np.array([1.0, 2.0])),
            "min": (["time"], np.array([0.5, 1.5])),
            "max": (["time"], np.array([1.5, 2.5])),
        },
        coords={"time": daily_times},
    )
    plot_path = tmp_path / "daily_statistics.png"
    plot_daily_statistics(
        dataset,
        plot_path=str(plot_path),
        title="Daily statistics — Temperature (°C)",
        y_label="Temperature (°C)",
        x_label="Date",
    )
    assert plot_path.exists()
    assert plot_path.stat().st_size > 0


def test_plot_daily_statistics_with_day_index(tmp_path):
    dataset = xr.Dataset(
        {"mean": (["day"], np.array([1.0, 2.0, 3.0]))},
        coords={"day": np.arange(3)},
    )
    plot_path = tmp_path / "daily_statistics_legacy.png"
    plot_daily_statistics(
        dataset,
        plot_path=str(plot_path),
        title="Daily statistics — Direct normal irradiance (W/m²)",
        y_label="Direct normal irradiance (W/m²)",
        x_label="Day",
    )
    assert plot_path.exists()
    assert plot_path.stat().st_size > 0


def test_resolve_tmy_plot_function_daily_statistics():
    plot_function = resolve_tmy_plot_function(
        FinkelsteinSchaferStatisticModel.daily_statistics
    )
    assert plot_function is plot_daily_statistics


def test_format_fs_year_labels_as_integers():
    assert _format_fs_year_labels([2005.0, 2006.0, 2010.0]) == ["2005", "2006", "2010"]


def test_format_fs_month_labels_as_abbreviations():
    assert _format_fs_month_labels([1, 2, 12]) == ["Jan", "Feb", "Dec"]


def test_tmy_month_annotation_text_uses_full_month_name():
    assert _tmy_month_annotation_text(1, 2015) == "January\n2015"
    assert _tmy_month_annotation_text(12, 2014) == "December\n2014"


def test_plot_finkelstein_schafer_statistic_uses_plain_colorbar_label(tmp_path):
    statistic = xr.DataArray(
        np.arange(24, dtype=float).reshape(2, 12),
        coords={"year": [2010.0, 2011.0], "month": np.arange(1, 13)},
        dims=["year", "month"],
        name="finkelstein_schafer_statistic",
    )
    plot_path = tmp_path / "fs.png"
    plot_finkelstein_schafer_statistic(
        statistic,
        plot_path=str(plot_path),
        title="Finkelstein-Schafer statistic — Temperature (°C)",
        colorbar_label="Finkelstein-Schafer statistic",
    )
    assert plot_path.exists()
    assert plot_path.stat().st_size > 0
