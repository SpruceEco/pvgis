"""Per-variable meteorological time series inputs for TMY.

Each option accepts a NetCDF file path or a constant numeric value (°C for
temperatures). Files are assumed to hold a single data variable, selected
automatically. Constant values are expanded to a uniform hourly series over the
requested period when the matching meteorological variable is used.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import typer
from numpy import ndarray
from typer import Context

from pvgis.cli.rich_help_panel_names import (
    rich_help_panel_meteorological_series,
)
from pvgis.cli.typer.path import validate_path
from pvgis.cli.typer.temperature import parse_temperature_series
from pvgis.constants import (
    DEW_POINT_TEMPERATURE_DEFAULT,
    RELATIVE_HUMIDITY_DEFAULT,
    TEMPERATURE_DEFAULT,
    WIND_SPEED_DEFAULT,
)
from pvgis.log import logger


MeteorologicalSeriesInput = Path | int | float | ndarray


def parse_meteorological_series_file_or_constant(
    value: int | float | str | Path,
) -> MeteorologicalSeriesInput | None:
    """Parse a file path or a single constant meteorological series value.

    ``parse_temperature_series`` turns a numeric string into a NumPy array; a
    single value is collapsed back to a plain float so it flows through the
    scalar-expansion path (a uniform series over the reference period). A
    comma-separated list (e.g. ``"2,3,2,1"``) stays an array.
    """
    if value is None:
        return None
    parsed = parse_temperature_series(value)
    if isinstance(parsed, ndarray) and parsed.size == 1:
        return float(parsed.reshape(-1)[0])
    return parsed


def make_meteorological_series_callback(
    default: float,
    *,
    label: str,
    unit: str = "",
) -> Callable[[Context, MeteorologicalSeriesInput | None], MeteorologicalSeriesInput]:
    """Build a callback that falls back to ``default`` when nothing is provided.

    When the option is omitted (no file path and no array-like/constant value),
    the bound ``default`` constant is used and a warning is logged. Provided
    file paths are validated; provided constants/arrays pass through unchanged.
    """

    def callback(
        ctx: Context,
        series: MeteorologicalSeriesInput | None,
    ) -> MeteorologicalSeriesInput:
        if series is None:
            logger.warning(
                f"No {label} series provided; using the default constant "
                f"value of {default}{unit}."
            )
            return default
        if isinstance(series, Path):
            return validate_path(series)
        return series

    return callback


typer_option_temperature_series = typer.Option(
    help=(
        "Temperature time series file, array-like values, or constant in °C "
        f"(default: {TEMPERATURE_DEFAULT})"
    ),
    rich_help_panel=rich_help_panel_meteorological_series,
    parser=parse_meteorological_series_file_or_constant,
    callback=make_meteorological_series_callback(
        TEMPERATURE_DEFAULT, label="temperature", unit=" °C"
    ),
    show_default=False,
)
typer_option_dew_point_temperature_series = typer.Option(
    help=(
        "Dew point temperature time series file, array-like values, or "
        f"constant in °C (default: {DEW_POINT_TEMPERATURE_DEFAULT})"
    ),
    rich_help_panel=rich_help_panel_meteorological_series,
    parser=parse_meteorological_series_file_or_constant,
    callback=make_meteorological_series_callback(
        DEW_POINT_TEMPERATURE_DEFAULT, label="dew point temperature", unit=" °C"
    ),
    show_default=False,
)
typer_option_relative_humidity_series = typer.Option(
    help=(
        "Relative humidity time series file, array-like values, or constant "
        f"in % (default: {RELATIVE_HUMIDITY_DEFAULT})"
    ),
    rich_help_panel=rich_help_panel_meteorological_series,
    parser=parse_meteorological_series_file_or_constant,
    callback=make_meteorological_series_callback(
        RELATIVE_HUMIDITY_DEFAULT, label="relative humidity", unit=" %"
    ),
    show_default=False,
)
typer_option_global_horizontal_irradiance_series = typer.Option(
    help=(
        "Global horizontal irradiance time series file "
        "(clear-sky model when omitted)"
    ),
    rich_help_panel=rich_help_panel_meteorological_series,
    show_default=False,
)
typer_option_direct_horizontal_irradiance_series = typer.Option(
    "--direct-horizontal-irradiance-series",
    help=(
        "Direct horizontal irradiance time series file "
        "(converted to direct normal when required; clear-sky model when omitted)"
    ),
    rich_help_panel=rich_help_panel_meteorological_series,
    show_default=False,
)
typer_option_wind_direction_series = typer.Option(
    "--wind-direction-series",
    help=(
        "Wind direction time series file in degrees (0–360) from north (0°). "
        "The EPW file uses 999 when omitted."
    ),
    rich_help_panel=rich_help_panel_meteorological_series,
    show_default=False,
)
typer_option_wind_speed_series = typer.Option(
    help=(
        "Wind speed time series file, array-like values, or constant in m/s "
        f"(default: {WIND_SPEED_DEFAULT}; also used for ISO wind tie-break)"
    ),
    rich_help_panel=rich_help_panel_meteorological_series,
    parser=parse_meteorological_series_file_or_constant,
    callback=make_meteorological_series_callback(
        WIND_SPEED_DEFAULT, label="wind speed", unit=" m/s"
    ),
    show_default=False,
)
typer_option_surface_thermal_radiation_series = typer.Option(
    "--surface-thermal-radiation-series",
    help=(
        "Surface thermal radiation downwards (STRD / IR(h)) time series file "
        "for EPW export; simulated from temperature and dew point when omitted"
    ),
    rich_help_panel=rich_help_panel_meteorological_series,
    show_default=False,
)
typer_option_surface_pressure_series = typer.Option(
    "--surface-pressure-series",
    help=(
        "Surface pressure time series file for EPW export; simulated from "
        "elevation when omitted"
    ),
    rich_help_panel=rich_help_panel_meteorological_series,
    show_default=False,
)
