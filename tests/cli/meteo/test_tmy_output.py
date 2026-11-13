from io import StringIO
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
from rich.console import Console
from xarray import DataArray

from pvgis.algorithms.tmy.weighting_scheme_model import (
    MeteorologicalVariable,
    tmy_hourly_series_key,
)
from pvgis.cli.meteo.tmy.helpers.output import (
    _monthly_summary_series,
    _resolve_tmy_frequency_display,
    _tmy_hourly_series_display_name,
    _tmy_variable_display_name,
    _tmy_variable_plot_label,
    _tmy_variable_plot_path,
    build_tmy_time_panel,
    format_tmy_series_csv,
    include_calculation_variables,
    print_tmy_summary,
    solar_altitude_column_label,
    tmy_hourly_series_for_verbosity,
    tmy_series_for_verbosity,
    tmy_source_year_timestamps,
)
from pvgis.constants import DEGREES, RADIANS, SOURCE_YEARS_COLUMN_NAME, TMY_COLUMN_NAME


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
    direct_normal = MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE
    assert direct_normal.value == "mean_direct_normal_irradiance"
    assert _tmy_variable_plot_label(direct_normal) == (
        "Mean Direct Normal Irradiance (W/m²)"
    )
    assert _tmy_variable_display_name(direct_normal) == (
        "Mean Direct Normal Irradiance"
    )
    wind_direction = MeteorologicalVariable.WIND_DIRECTION
    assert wind_direction.value == "mean_wind_direction"
    assert tmy_hourly_series_key(ghi) == "global_horizontal_irradiance"
    assert tmy_hourly_series_key(
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE
    ) == "maximum_dry_bulb_temperature"
    assert _tmy_variable_plot_label(wind_direction) == "Mean Wind Direction (degrees)"
    assert _tmy_hourly_series_display_name(ghi) == "Global Horizontal Irradiance"
    assert _tmy_hourly_series_display_name(direct_normal) == (
        "Direct Normal Irradiance"
    )
    assert _tmy_hourly_series_display_name(wind_direction) == "Wind Direction"
    plot_path = _tmy_variable_plot_path(
        Path("docs/images"),
        "typical_meteorological_year.png",
        ghi.value,
    )
    assert plot_path.name == (
        "typical_meteorological_year_mean_global_horizontal_irradiance.png"
    )


def test_second_verbose_level_adds_scored_variables():
    timestamps = pd.date_range("2014-01-01", periods=2, freq="h")

    def series(values: list[float]) -> dict:
        return {
            TMY_COLUMN_NAME: DataArray(
                values, coords={"time": timestamps}, dims="time"
            )
        }

    published = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: series([1.0, 2.0]),
    }
    selection = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: series([1.0, 2.0]),
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: series([5.0, 6.0]),
    }
    summary_one = tmy_series_for_verbosity(1, published, selection)
    summary_two = tmy_series_for_verbosity(2, published, selection)
    hourly_one = tmy_hourly_series_for_verbosity(1, published, selection)
    hourly_two = tmy_hourly_series_for_verbosity(2, published, selection)
    assert list(summary_one) == [MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE]
    assert list(hourly_one) == [MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE]
    assert list(summary_two) == [
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
    ]
    assert list(hourly_two) == [
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
    ]


def test_verbose_output_appends_scored_variables_absent_from_the_fixed_set():
    timestamps = pd.date_range("2014-01-01", periods=2, freq="h")

    def series(values: list[float]) -> dict:
        return {
            TMY_COLUMN_NAME: DataArray(
                values, coords={"time": timestamps}, dims="time"
            )
        }

    published = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: series([1.0, 2.0]),
        MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE: series([2.0, 2.5]),
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: series([0.0, 0.0]),
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: series([3.0, 4.0]),
    }
    selection = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: series([1.0, 2.0]),
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: series([3.0, 4.0]),
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: series([40.0, 50.0]),
    }
    summary = include_calculation_variables(published, selection)
    hourly = tmy_hourly_series_for_verbosity(2, published, selection)
    assert list(summary) == [
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY,
    ]
    assert list(hourly) == list(summary)
    header = format_tmy_series_csv(hourly, rounding_places=None).splitlines()[0]
    assert header == (
        "Datetime,Time Offset,Global Horizontal Irradiance,"
        "Direct Horizontal Irradiance,Diffuse Horizontal Irradiance,"
        "Direct Normal Irradiance,Relative Humidity"
    )


def test_series_csv_appends_solar_altitude_with_angle_output_units():
    timestamps = pd.date_range("2014-01-01", periods=2, freq="h")
    statistics = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: {
            TMY_COLUMN_NAME: DataArray(
                [1.0, 2.0], coords={"time": timestamps}, dims="time"
            ),
        },
    }
    altitude = DataArray(
        [np.pi / 6, np.pi / 4],
        coords={"time": timestamps},
        dims="time",
    )
    radians_header = format_tmy_series_csv(
        statistics,
        rounding_places=None,
        solar_altitude_radians=altitude,
        angle_output_units=RADIANS,
    ).splitlines()[0]
    degrees_row = format_tmy_series_csv(
        statistics,
        rounding_places=1,
        solar_altitude_radians=altitude,
        angle_output_units=DEGREES,
    ).splitlines()[1]
    assert radians_header.endswith(f",{solar_altitude_column_label()}")
    assert degrees_row.endswith(",30.0")


def test_series_csv_keeps_fractional_seconds_from_the_time_offset():
    timestamps = pd.DatetimeIndex(
        [pd.Timestamp("2014-01-01 00:10:37.563600")]
    )
    statistics = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: {
            TMY_COLUMN_NAME: DataArray([1.0], coords={"time": timestamps}, dims="time"),
        },
    }
    row = format_tmy_series_csv(
        statistics,
        rounding_places=None,
        time_offset_hours=0.177101,
    ).splitlines()[1]
    assert row.startswith("2014-01-01 00:00:00,10:37.6,")
    negative = format_tmy_series_csv(
        statistics,
        rounding_places=None,
        time_offset_hours=-0.5,
    ).splitlines()[1]
    assert ",-30:00.0," in negative


def test_series_csv_headers_name_hourly_values():
    timestamps = pd.date_range("2014-01-01", periods=2, freq="h")
    statistics = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: {
            TMY_COLUMN_NAME: DataArray(
                [1.0, 2.0], coords={"time": timestamps}, dims="time"
            ),
        },
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: {
            TMY_COLUMN_NAME: DataArray(
                [3.0, 4.0], coords={"time": timestamps}, dims="time"
            ),
        },
        MeteorologicalVariable.WIND_DIRECTION: {
            TMY_COLUMN_NAME: DataArray(
                [10.0, 20.0], coords={"time": timestamps}, dims="time"
            ),
        },
    }
    header = format_tmy_series_csv(statistics, rounding_places=None).splitlines()[0]
    assert header == (
        "Datetime,Time Offset,Global Horizontal Irradiance,Direct Normal Irradiance,Wind Direction"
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


def test_monthly_summary_includes_verbosity_series():
    timestamps = pd.date_range("2014-01-01", periods=24, freq="h")
    source_years = DataArray([2014], coords={"month": [1]}, dims=["month"])

    def statistics(values: list[float]) -> dict:
        return {
            TMY_COLUMN_NAME: DataArray(
                values, coords={"time": timestamps}, dims="time"
            ),
            SOURCE_YEARS_COLUMN_NAME: source_years,
        }

    published = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: statistics([1.0] * 24),
    }
    selection = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: statistics([1.0] * 24),
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: statistics([5.0] * 24),
    }
    at_one = tmy_series_for_verbosity(1, published, selection)
    at_two = tmy_series_for_verbosity(2, published, selection)

    def render(statistics_by_variable) -> str:
        buffer = StringIO()
        console = Console(file=buffer, width=240, color_system=None)
        with patch(
            "pvgis.cli.meteo.tmy.helpers.output.Console",
            return_value=console,
        ):
            print_tmy_summary(statistics_by_variable, rounding_places=1)
        return buffer.getvalue()

    at_one_text = render(at_one)
    assert "Global Horizontal Irradiance" in at_one_text
    assert "Direct Normal Irradiance" not in at_one_text

    at_two_text = render(at_two)
    assert "Global Horizontal Irradiance" in at_two_text
    assert "Direct Normal Irradiance" in at_two_text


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
