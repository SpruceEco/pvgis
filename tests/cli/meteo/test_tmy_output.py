import pandas as pd
from io import StringIO
from pathlib import Path
from rich.console import Console
from xarray import DataArray

from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.cli.meteo.tmy.helpers.output import (
    _monthly_summary_series,
    _resolve_tmy_frequency_display,
    _tmy_variable_plot_label,
    _tmy_variable_plot_path,
    build_tmy_time_panel,
    tmy_source_year_timestamps,
)
from pvgis.constants import TMY_COLUMN_NAME


def test_resolve_tmy_frequency_display_from_assembled_tmy():
    timestamps = pd.date_range("2000-01-01", periods=48, freq="30min")
    tmy = DataArray(
        range(len(timestamps)),
        coords={"time": timestamps},
        dims="time",
    )
    statistics = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: tmy,
        }
    }
    assert _resolve_tmy_frequency_display(
        timestamps=None,
        statistics_by_variable=statistics,
    ) == "30min"


def test_build_tmy_time_panel_includes_frequency():
    timestamps = pd.date_range("2014-01-01", periods=8760, freq="h")
    tmy = DataArray(
        range(len(timestamps)),
        coords={"time": timestamps},
        dims="time",
    )
    statistics = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: tmy,
        }
    }
    panel = build_tmy_time_panel(
        start_time=None,
        end_time=None,
        timestamps=timestamps,
        irradiance_time_offset=0.0,
        rounding_places=2,
        statistics_by_variable=statistics,
    )
    console = Console(file=StringIO(), width=200)
    console.print(panel)
    rendered = console.file.getvalue()
    assert "Hourly" in rendered


def test_tmy_plot_labels_and_filenames_use_snake_case_keys():
    ghi = MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
    assert ghi.value == "mean_global_horizontal_irradiance"
    assert _tmy_variable_plot_label(ghi) == (
        "Mean Global Horizontal Irradiance (W/m²)"
    )
    plot_path = _tmy_variable_plot_path(
        Path("docs/images"),
        "typical_meteorological_year.png",
        ghi.value,
    )
    assert plot_path.name == (
        "typical_meteorological_year_mean_global_horizontal_irradiance.png"
    )


def test_resolve_tmy_frequency_display_with_mixed_source_years():
    january = pd.date_range("2015-01-01", periods=48, freq="h")
    february = pd.date_range("2014-02-01", periods=48, freq="h")
    timestamps = january.append(february)
    tmy = DataArray(
        range(len(timestamps)),
        coords={
            "time": timestamps,
            "tmy_month": ("time", [1] * 48 + [2] * 48),
        },
        dims="time",
    )
    statistics = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: tmy,
        }
    }
    assert _resolve_tmy_frequency_display(
        timestamps=None,
        statistics_by_variable=statistics,
    ) == _resolve_tmy_frequency_display(
        timestamps=None,
        statistics_by_variable={
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
                TMY_COLUMN_NAME: DataArray(
                    range(len(january)),
                    coords={"time": january},
                    dims="time",
                ),
            }
        },
    )


def test_monthly_summary_with_mixed_source_years():
    january = pd.date_range("2015-01-01", periods=48, freq="h")
    february = pd.date_range("2014-02-01", periods=48, freq="h")
    timestamps = january.append(february)
    tmy = DataArray(
        [10.0] * 48 + [20.0] * 48,
        coords={"time": timestamps},
        dims="time",
    )
    monthly = _monthly_summary_series(
        tmy,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
    )
    assert float(monthly.sel(month=1).values) == 10.0
    assert float(monthly.sel(month=2).values) == 20.0


def test_tmy_source_year_timestamps_keeps_source_calendar():
    january = pd.date_range("2015-01-01", periods=24, freq="h")
    february = pd.date_range("2014-02-01", periods=24, freq="h")
    timestamps = january.append(february)
    tmy = DataArray(
        range(len(timestamps)),
        coords={
            "time": timestamps,
            "source_year": ("time", [2015] * 24 + [2014] * 24),
        },
        dims="time",
    )
    source_timestamps = tmy_source_year_timestamps(tmy)
    assert source_timestamps[0] == timestamps[0]
    assert source_timestamps[-1] == timestamps[-1]
