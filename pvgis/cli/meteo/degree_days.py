"""CLI command for heating/cooling degree days."""

from __future__ import annotations

import calendar
from pathlib import Path

import numpy as np
import typer
from pandas import DatetimeIndex
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from typing_extensions import Annotated

from pvgis import TemperatureSeries
from pvgis.api.meteorological.degree_days import (
    calculate_degree_days,
)
from pvgis.api.utilities.conversions import (
    celsius_to_fahrenheit,
    celsius_to_kelvin,
)
from pvgis.api.series.select import select_time_series
from pvgis.cli.typer.location import (
    typer_argument_latitude,
    typer_argument_longitude,
)
from pvgis.cli.typer.output import (
    typer_option_angle_output_units,
    typer_option_command_metadata,
    typer_option_csv,
    typer_option_output_filename,
    typer_option_rounding_places,
)
from pvgis.cli.typer.data_processing import (
    typer_option_array_backend,
    typer_option_dtype,
)
from pvgis.cli.typer.temperature import (
    typer_argument_temperature_series,
    typer_option_temperature_output_unit,
)
from pvgis.cli.typer.time_series import (
    typer_option_data_variable,
    typer_option_in_memory,
    typer_option_mask_and_scale,
    typer_option_nearest_neighbor_lookup,
    typer_option_tolerance,
)
from pvgis.cli.typer.timestamps import (
    timestamps_typer_help,
    typer_argument_timestamps,
    typer_option_end_time,
    typer_option_time_offset_data,
    typer_option_frequency,
    typer_option_periods,
    typer_option_start_time,
)
from pvgis.cli.typer.verbosity import typer_option_quiet, typer_option_verbose
from pvgis.cli.typer.helpers import typer_option_convert_longitude_360
from pvgis.cli.typer.log import typer_option_log
from pvgis.algorithms.degree_days.models import (
    DegreeDaysMode,
    PeriodForDegreeDays,
    TemperatureUnit,
)
from pvgis.cli.typer.output import (
    typer_option_fingerprint,
)
from pvgis.api.datetime.now import now_datetime
from pvgis.api.utilities.conversions import (
    convert_float_to_degrees_if_requested,
)
from pvgis.constants import (
    COOLING_CUTOFF_DEFAULT,
    COOLING_THRESHOLD_DEFAULT,
    DEGREES,
    HEATING_CUTOFF_DEFAULT,
    HEATING_THRESHOLD_DEFAULT,
    LOG_LEVEL_DEFAULT,
    MASK_AND_SCALE_FLAG_DEFAULT,
    NEIGHBOR_LOOKUP_DEFAULT,
    RADIANS,
    ROUNDING_PLACES_DEFAULT,
    SYMBOL_MEAN,
    TEMPERATURE_DEFAULT,
    TOLERANCE_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
    DATA_TYPE_DEFAULT,
    ARRAY_BACKEND_DEFAULT,
    FINGERPRINT_FLAG_DEFAULT,
)
from pvgis.api.series.models import MethodForInexactMatches


def degree_days(
    ctx: typer.Context,
    temperature_series: Annotated[
        TemperatureSeries, typer_argument_temperature_series
    ] = TEMPERATURE_DEFAULT,
    longitude: Annotated[float, typer_argument_longitude] = float(),
    latitude: Annotated[float, typer_argument_latitude] = float(),
    timestamps: Annotated[DatetimeIndex, typer_argument_timestamps] = str(
        now_datetime()
    ),
    start_time: Annotated[object, typer_option_start_time] = None,
    periods: Annotated[int | None, typer_option_periods] = None,
    frequency: Annotated[str | None, typer_option_frequency] = None,
    end_time: Annotated[object, typer_option_end_time] = None,
    time_offset_data: Annotated[object, typer_option_time_offset_data] = None,  # Used by a callback function
    variable: Annotated[str | None, typer_option_data_variable] = None,
    neighbor_lookup: Annotated[
        MethodForInexactMatches, typer_option_nearest_neighbor_lookup
    ] = NEIGHBOR_LOOKUP_DEFAULT,
    tolerance: Annotated[float | None, typer_option_tolerance] = TOLERANCE_DEFAULT,
    mask_and_scale: Annotated[
        bool, typer_option_mask_and_scale
    ] = MASK_AND_SCALE_FLAG_DEFAULT,
    in_memory: Annotated[bool, typer_option_in_memory] = False,
    mode: Annotated[
        DegreeDaysMode,
        typer.Option(help="Heating, cooling, or both"),
    ] = DegreeDaysMode.ALL,
    period: Annotated[
        PeriodForDegreeDays,
        typer.Option(help="Aggregation period"),
    ] = PeriodForDegreeDays.MONTHLY,
    temperature_output_unit: Annotated[
        TemperatureUnit,
        typer_option_temperature_output_unit,
    ] = TemperatureUnit.CELSIUS,
    heating_threshold: Annotated[
        float,
        typer.Option(
            help="Heating threshold (temperature at or below triggers heating degree days) in degrees Celsius"
        ),
    ] = HEATING_THRESHOLD_DEFAULT,
    cooling_threshold: Annotated[
        float,
        typer.Option(
            help="Cooling threshold (temperature at or above triggers cooling degree days) in degrees Celsius"
        ),
    ] = COOLING_THRESHOLD_DEFAULT,
    heating_cutoff: Annotated[
        float,
        typer.Option(
            help="Heating cutoff (base temperature for heating degree day sum) in degrees Celsius"
        ),
    ] = HEATING_CUTOFF_DEFAULT,
    cooling_cutoff: Annotated[
        float,
        typer.Option(
            help="Cooling cutoff (base temperature for cooling degree day sum) in degrees Celsius"
        ),
    ] = COOLING_CUTOFF_DEFAULT,
    csv: Annotated[Path, typer_option_csv] = None,
    rounding_places: Annotated[
        int | None, typer_option_rounding_places
    ] = ROUNDING_PLACES_DEFAULT,
    metadata: Annotated[bool, typer_option_command_metadata] = False,
    angle_output_units: Annotated[str, typer_option_angle_output_units] = RADIANS,
    verbose: Annotated[int, typer_option_verbose] = VERBOSE_LEVEL_DEFAULT,
    quiet: Annotated[bool, typer_option_quiet] = False,
    log: Annotated[int, typer_option_log] = LOG_LEVEL_DEFAULT,
    dtype: Annotated[str, typer_option_dtype] = DATA_TYPE_DEFAULT,
    array_backend: Annotated[str, typer_option_array_backend] = ARRAY_BACKEND_DEFAULT,
    fingerprint: Annotated[bool, typer_option_fingerprint] = FINGERPRINT_FLAG_DEFAULT,
):
    """Compute heating and/or cooling degree days for a location and period.

    Takes a temperature time series and aggregates heating and/or cooling degree
    days over a chosen period. Input temperatures are in Celsius; results can
    be reported in Celsius, Fahrenheit, or Kelvin.

    Parameters
    ----------
    temperature_series : path-like, str, or number
        Temperature input: path to a dataset, comma-separated values (e.g.
        ``"18.5,21.0,19.2"``), or a constant (expanded to match timestamps).
    longitude, latitude : float
        Location in degrees; required when ``temperature_series`` is a dataset path.
    timestamps : str or DatetimeIndex
        Time range; use ``--start-time`` / ``--end-time`` or ``--periods`` /
        ``--frequency`` to define it when using a dataset path.
    mode : DegreeDaysMode, optional
        Which degree days to compute: heating, cooling, or both.
    period : PeriodForDegreeDays, optional
        Aggregation period: daily, weekly, monthly, or yearly.
    temperature_output_unit : TemperatureUnit, optional
        Output unit for all reported values (C, F, or K).
    heating_threshold, cooling_threshold : float, optional
        Temperatures in °C at or below/above which heating/cooling degree days
        accumulate (Eurostat: 15 °C / 24 °C).
    heating_cutoff, cooling_cutoff : float, optional
        Reference temperatures in °C used in the degree-day difference when a
        day is active (Eurostat: 18 °C / 21 °C).
    csv, output_filename : path-like, optional
        Write the result table to a CSV file.
    rounding_places : int or None, optional
        Number of decimal places for displayed and CSV values.
    fingerprint : bool, optional
        Print a hash fingerprint of the result.
    metadata : bool, optional
        Print command metadata.
    quiet : bool, optional
        Suppress console output; only compute and optionally write CSV.
    """

    # Normalize timestamps to timezone-naive so selection works when data has naive time axis
    if hasattr(timestamps, "tz") and timestamps.tz is not None:
        timestamps = timestamps.tz_convert("UTC").tz_localize(None)

    # Callback may return Path when user passes a file path
    if isinstance(temperature_series, Path):
        temperature_series = (
            select_time_series(
                time_series=temperature_series,
                longitude=convert_float_to_degrees_if_requested(longitude, DEGREES),
                latitude=convert_float_to_degrees_if_requested(latitude, DEGREES),
                timestamps=timestamps,
                variable=variable,
                neighbor_lookup=neighbor_lookup,
                tolerance=tolerance,
                mask_and_scale=mask_and_scale,
                in_memory=in_memory,
                verbose=verbose,
                log=log,
            )
            .to_numpy()
            .astype(dtype=dtype)
        )
    else:
        # TemperatureSeries from callback (array or constant expanded to array)
        temperature_series = np.asarray(temperature_series.value, dtype=np.float64)

    results = calculate_degree_days(
        temperature_series=temperature_series,
        timestamps=timestamps,
        mode=mode,
        period=period,
        temperature_output_unit=temperature_output_unit,
        heating_threshold=heating_threshold,
        cooling_threshold=cooling_threshold,
        heating_cutoff=heating_cutoff,
        cooling_cutoff=cooling_cutoff,
        log=log,
        verbose=verbose,
        fingerprint=fingerprint,
    )
    heating_days = results["heating_days"]
    cooling_days = results["cooling_days"]
    average_temperature = results["average_temperature"]

    longitude = convert_float_to_degrees_if_requested(longitude, angle_output_units)
    latitude = convert_float_to_degrees_if_requested(latitude, angle_output_units)

    def _round_val(v):
        if rounding_places is not None and v is not None:
            return round(v, rounding_places)
        return v

    if quiet:
        return

    console = Console()
    # CLI-only: show degree symbol + C/F/K (e.g. °C) instead of plain C/F/K
    _unit_display = {
        TemperatureUnit.CELSIUS: "°C",
        TemperatureUnit.FAHRENHEIT: "°F",
        TemperatureUnit.KELVIN: "K",
    }
    unit_label = _unit_display.get(
        temperature_output_unit,
        getattr(temperature_output_unit, "value", str(temperature_output_unit)),
    )
    unit_suffix = f" [{unit_label}]" if temperature_output_unit else ""
    unit_in_header = (
        f" [[magenta]{unit_label}[/magenta]]" if temperature_output_unit else ""
    )

    if period == PeriodForDegreeDays.DAILY:
        key_header = "Year / Month / Day"
    elif period == PeriodForDegreeDays.WEEKLY:
        key_header = "ISO Year / Week"
    elif period == PeriodForDegreeDays.MONTHLY:
        key_header = "Year / Month"
    else:
        key_header = "Year"

    def _format_row_key(key: str):
        """Format API string key for display; use full month names for MONTHLY/DAILY."""
        if period == PeriodForDegreeDays.MONTHLY and len(key) == 7 and key[4] == "-":
            year, month = int(key[:4]), int(key[5:7])
            return f"{year} / {calendar.month_name[month]}"
        if (
            period == PeriodForDegreeDays.DAILY
            and len(key) == 10
            and key[4] == "-"
            and key[7] == "-"
        ):
            year, month, day = int(key[:4]), int(key[5:7]), int(key[8:10])
            return f"{year} / {calendar.month_name[month]} / {day}"
        if period == PeriodForDegreeDays.WEEKLY and "-W" in key:
            parts = key.split("-W")
            if len(parts) == 2:
                return f"{parts[0]} / {int(parts[1])}"
        return key

    # Colorbar: cold (blue) -> hot (red) for average temperature
    _temp_colors = ("blue", "cyan", "green", "yellow", "orange1", "red")

    def _temp_color(val: float, vmin: float, vmax: float) -> str:
        if vmax <= vmin or val is None:
            return _temp_colors[len(_temp_colors) // 2]
        t = (float(val) - vmin) / (vmax - vmin)
        t = max(0.0, min(1.0, t))
        idx = int(t * (len(_temp_colors) - 1) + 0.5)
        idx = min(idx, len(_temp_colors) - 1)
        return _temp_colors[idx]

    # API returns string keys, already sorted
    keys = list(average_temperature.keys())
    avg_vals = [
        average_temperature[k] for k in keys if average_temperature.get(k) is not None
    ]
    avg_min = min(avg_vals) if avg_vals else 0.0
    avg_max = max(avg_vals) if avg_vals else 0.0

    # Results table (printed first)
    from rich.box import SIMPLE_HEAD

    table = Table(
        title="Degree Days",
        show_header=True,
        header_style="bold cyan",
        box=SIMPLE_HEAD,
        row_styles=["none", "dim"],
        highlight=True,
    )
    table.add_column(key_header, style="bold")
    if heating_days is not None:
        table.add_column(
            f"Heating degree days{unit_in_header}",
            justify="right",
            style="orange1",
        )
    if cooling_days is not None:
        table.add_column(
            f"Cooling degree days{unit_in_header}",
            justify="right",
            style="bright_blue",
        )
    table.add_column(
        f"Average temperature{unit_in_header}",
        justify="right",
        style="green1",
    )

    for key in keys:
        row_key = _format_row_key(key)
        row = [row_key]
        if heating_days is not None:
            row.append(f"[orange1]{_round_val(heating_days.get(key))}[/orange1]")
        if cooling_days is not None:
            row.append(
                f"[bright_blue]{_round_val(cooling_days.get(key))}[/bright_blue]"
            )
        avg_val = average_temperature.get(key)
        color = _temp_color(avg_val, avg_min, avg_max)
        row.append(f"[{color}]{_round_val(avg_val)}[/{color}]")
        table.add_row(*row)

    # Last row: averages from API (label μ), same style as μ (bold italic, no colour)
    avg_heating = results.get("average_heating_days")
    avg_cooling = results.get("average_cooling_days")
    mean_temp = results.get("mean_temperature")
    avg_row = [f"[bold italic]{SYMBOL_MEAN}[/bold italic]"]
    if heating_days is not None:
        avg_row.append(f"[bold italic]{_round_val(avg_heating)}[/bold italic]")
    if cooling_days is not None:
        avg_row.append(f"[bold italic]{_round_val(avg_cooling)}[/bold italic]")
    avg_row.append(f"[bold italic]{_round_val(mean_temp)}[/bold italic]")
    table.add_row(*avg_row)

    console.print(table)

    # Metadata section (after results)
    # Thresholds/cutoffs are in Celsius; convert for display when output unit is F or K
    if temperature_output_unit == TemperatureUnit.FAHRENHEIT:
        disp_heating_threshold = celsius_to_fahrenheit(heating_threshold)
        disp_heating_cutoff = celsius_to_fahrenheit(heating_cutoff)
        disp_cooling_threshold = celsius_to_fahrenheit(cooling_threshold)
        disp_cooling_cutoff = celsius_to_fahrenheit(cooling_cutoff)
    elif temperature_output_unit == TemperatureUnit.KELVIN:
        disp_heating_threshold = celsius_to_kelvin(heating_threshold)
        disp_heating_cutoff = celsius_to_kelvin(heating_cutoff)
        disp_cooling_threshold = celsius_to_kelvin(cooling_threshold)
        disp_cooling_cutoff = celsius_to_kelvin(cooling_cutoff)
    else:
        disp_heating_threshold = heating_threshold
        disp_heating_cutoff = heating_cutoff
        disp_cooling_threshold = cooling_threshold
        disp_cooling_cutoff = cooling_cutoff
    if angle_output_units == DEGREES:
        location_str = f"{longitude:.4f}°E, {latitude:.4f}°N"
    else:
        # Display in radians: convert from degrees (CLI args are in degrees)
        location_str = f"{longitude:.4f} rad, {latitude:.4f} rad"
    meta_lines = [
        f"[bold cyan]Mode[/bold cyan]        [white]{mode.value}[/white]",
        f"[bold cyan]Period[/bold cyan]      [white]{period.value}[/white]",
        f"[bold cyan]Unit[/bold cyan]        [magenta]{unit_label}[/magenta]",
        f"[bold green]Location[/bold green]    [white]{location_str}[/white]",
    ]
    # Thresholds/cutoffs as a small table
    thresholds_table = Table(
        show_header=True,
        header_style="bold",
        box=None,
        padding=(0, 1),
        expand=False,
    )
    thresholds_table.add_column("", style="bold")
    thresholds_table.add_column("Threshold", justify="right")
    thresholds_table.add_column("Cutoff", justify="right")
    thresholds_table.add_row(
        "[orange1]Heating[/orange1]",
        f"[white]{_round_val(disp_heating_threshold)}{unit_label}[/white]",
        f"[white]{_round_val(disp_heating_cutoff)}{unit_label}[/white]",
    )
    thresholds_table.add_row(
        "[bright_blue]Cooling[/bright_blue]",
        f"[white]{_round_val(disp_cooling_threshold)}{unit_label}[/white]",
        f"[white]{_round_val(disp_cooling_cutoff)}{unit_label}[/white]",
    )
    if len(timestamps) > 0:
        meta_lines.append(
            f"[bold yellow]Time range[/bold yellow] [white]{timestamps.min()}[/white] | [white]{timestamps.max()}[/white]"
        )
    metadata_content = Group(
        "\n".join(meta_lines),
        "",
        thresholds_table,
    )
    metadata_panel = Panel(
        metadata_content,
        subtitle="[reverse]Metadata[/reverse]",
        subtitle_align="right",
        border_style="blue",
        style="dim",
    )
    console.print(metadata_panel)

    if fingerprint:
        from pvgis.cli.print.fingerprint import print_finger_hash

        print_finger_hash(dictionary=results)

    if metadata:

        from pvgis.cli.print.metadata import print_command_metadata

        print_command_metadata(context=ctx)

    if csv:
        import csv as csv_module

        with open(csv, "w", newline="") as f:
            writer = csv_module.writer(f)
            writer.writerow(
                [key_header]
                + (["Heating degree days"] if heating_days else [])
                + (["Cooling degree days"] if cooling_days else [])
                + ["Average temperature"]
            )
            for key in keys:
                row_key = _format_row_key(key)
                row = [row_key]
                if heating_days is not None:
                    row.append(_round_val(heating_days.get(key)))
                if cooling_days is not None:
                    row.append(_round_val(cooling_days.get(key)))
                row.append(_round_val(average_temperature.get(key)))
                writer.writerow(row)
            # Averages row (from API: average_heating_days, average_cooling_days, mean_temperature)
            avg_row = ["Average"]
            if heating_days is not None:
                avg_row.append(_round_val(avg_heating))
            if cooling_days is not None:
                avg_row.append(_round_val(avg_cooling))
            avg_row.append(_round_val(mean_temp))
            writer.writerow(avg_row)
