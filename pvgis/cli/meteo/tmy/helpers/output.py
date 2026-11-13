"""CLI helpers for Typical Meteorological Year output."""

from __future__ import annotations

import calendar
import shutil
from pathlib import Path
from typing import Sequence
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from rich.box import SIMPLE_HEAD
from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from uniplot import plot as uniplot_plot
from xarray import DataArray, Dataset

from pvgis.algorithms.tmy.models import (
    FinkelsteinSchaferStatisticModel,
    TMYStatisticModel,
    tmy_statistic_result_key,
)
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PVGIS_LEGACY_WEIGHTING_SCHEME_REFERENCES,
    PvgisLegacyMeteorologicalVariable,
    coerce_pvgis_legacy_weighting_scheme,
    get_pvgis_legacy_weight,
)
from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.algorithms.tmy.weighting_scheme_model import (
    WEIGHTING_SCHEME_REFERENCE_ALIAS_LABELS,
    WEIGHTING_SCHEME_REFERENCES,
    coerce_typical_meteorological_month_weighting_scheme,
    get_typical_meteorological_month_weighting_scheme,
    tmy_hourly_series_key,
    tmy_weighting_variable_display_name,
)
from pvgis.api.series.models import MethodForInexactMatches
from pvgis.api.datetime.conversion import convert_utc_timestamps_for_display
from pvgis.api.datetime.time_offset import format_time_offset_mmss
from pvgis.api.tmy.epw import (
    assemble_epw_input_hourly_series,
    write_tmy_epw as write_epw_file,
)
from pvgis.api.tmy.plot import (
    plot_tmy,
    resolve_tmy_plot_default_filename,
    resolve_tmy_plot_function,
)
from pvgis.api.utilities.conversions import round_float_values
from pvgis.cli.formatting import get_display_column_name, get_symbolized_column_name
from pvgis.cli.print.helpers import (
    format_time_frequency_display,
    resolve_frequency_from_data,
)
from pvgis.log import logger
from pvgis.constants import (
    DEGREES,
    ELEVATION_COLUMN_NAME_WITH_SYMBOL,
    END_TIME_COLUMN_NAME_WITH_SYMBOL,
    FREQUENCY_COLUMN_NAME_WITH_SYMBOL,
    IRRADIANCE_UNIT,
    LATITUDE_COLUMN_NAME_WITH_SYMBOL,
    LOG_LEVEL_DEFAULT,
    LONGITUDE_COLUMN_NAME_WITH_SYMBOL,
    NOT_AVAILABLE,
    RADIANS,
    SOURCE_YEARS_COLUMN_NAME,
    START_TIME_COLUMN_NAME_WITH_SYMBOL,
    SYMBOL_DEGREES,
    SYMBOL_PERCENTAGE,
    SYMBOL_RADIANS,
    SYMBOL_UNIT_TEMPERATURE,
    SYMBOL_UNIT_WIND_SPEED,
    TIMEZONE_NAME,
    TIMEZONE_UTC,
    TMY_COLUMN_NAME,
    TYPICAL_MONTHS_COLUMN_NAME,
)

SOLAR_ALTITUDE_COLUMN_KEY = "solar_altitude"

LITERATURE_WEIGHTING_SCHEME_REFERENCES: dict[int, str] = {
    18: "ASHRAE (2001).",
    24: "Lund (1995).",
    32: "Pissimanis et al. (1988), Solar Energy.",
    33: "Petrakis et al. (1996), Environ. Software.",
    34: "Al-Azri (2016), Energy Sustain. Dev.",
    35: "Kalogirou (2003), Renewable Energy.",
    36: "Zang et al. (2016), Energies.",
    37: "Skeiker (2004), Energy Convers. Manag.",
    38: "Skeiker & Ghani (2008), Energy Convers. Manag.",
    39: "Skeiker & Ghani (2009), Renewable Energy.",
    40: "Sawaqed et al. (2005), Int. J. Energy Res.",
    41: "Jiang (2010), Energy.",
    42: "Lu (2004), PhD thesis.",
    43: "Siurna et al. (1984).",
    44: "Yang et al. (2011), Energy.",
    45: "Yang et al. (2007), Energy Convers. Manag.",
    46: "Meyer et al. (2009).",
    47: "Xu & Zang (2012), Electron. Electr. Eng.",
    48: "China Meteorological Administration & Tsinghua Univ. (2005).",
    49: "Petrakis et al. (1998), Renewable Energy.",
    50: "Pusat et al. (2015), Renewable Energy.",
}


def _tmy_series(statistics: dict) -> DataArray:
    tmy = statistics.get(TMY_COLUMN_NAME, NOT_AVAILABLE)
    if tmy is NOT_AVAILABLE:
        raise KeyError("TMY results are missing from the calculation output.")
    return tmy


def tmy_source_year_timestamps(tmy_series: DataArray) -> pd.DatetimeIndex:
    """Return the TMY time index with each row's real source ("typical") year.

    The assembled TMY time axis already uses source years by default. If a
    caller remapped onto a synthetic reference year, rewrite each timestamp
    with the ``source_year`` coordinate so statistics keep the real provenance
    (e.g. the coldest hour keeps its real year).
    """
    time_index = pd.DatetimeIndex(tmy_series.get_index("time"))
    if "source_year" not in tmy_series.coords:
        return time_index

    source_years = np.asarray(tmy_series["source_year"].values, dtype=int)
    if np.array_equal(time_index.year.to_numpy(), source_years):
        return time_index

    timestamps = [
        timestamp.replace(year=int(source_year))
        for timestamp, source_year in zip(time_index, source_years)
    ]
    return pd.DatetimeIndex(timestamps)


def print_tmy_csv(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    *,
    rounding_places: int | None,
) -> None:
    """Print the default flat CSV output (TMY values only)."""
    lines: list[str] = []
    for meteorological_variable, statistics in statistics_by_variable.items():
        tmy = _tmy_series(statistics)
        values = tmy.values.astype(float)
        if rounding_places is not None:
            values = round_float_values(values, rounding_places)
        lines.append(",".join(values.astype(str)))
    print("\n".join(lines))


def _csv_timestamp_label(value, time_offset_hours: float = 0.0) -> str:
    """Write the hour the offset was applied to, rounded to a whole second."""
    stamp = pd.Timestamp(value)
    if stamp.tzinfo is not None:
        stamp = stamp.tz_convert("UTC").tz_localize(None)
    if time_offset_hours:
        stamp = stamp - pd.Timedelta(hours=float(time_offset_hours))
    return stamp.round("s").strftime("%Y-%m-%d %H:%M:%S")


def _format_tmy_timestamp(value) -> str:
    if value is None:
        return "—"
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value)


def _display_timezone_label(timezone: ZoneInfo | None) -> str:
    if timezone is None:
        return TIMEZONE_UTC
    return str(timezone)


def _resolve_tmy_period_bounds(
    *,
    start_time,
    end_time,
    timestamps,
    statistics_by_variable: dict[MeteorologicalVariable, dict] | None,
) -> tuple[str, str]:
    if start_time is not None or end_time is not None:
        return _format_tmy_timestamp(start_time), _format_tmy_timestamp(end_time)

    if timestamps is not None and len(timestamps) > 0:
        return (
            _format_tmy_timestamp(timestamps[0]),
            _format_tmy_timestamp(timestamps[-1]),
        )

    if statistics_by_variable:
        reference = next(iter(statistics_by_variable.values()))
        source_years = reference.get(SOURCE_YEARS_COLUMN_NAME)
        if source_years is not None and source_years.size > 0:
            years = [int(year) for year in source_years.values]
            return f"{min(years)}-01-01 00:00", f"{max(years)}-12-31 23:00"

    return "—", "—"


def _assembled_tmy_frequency_timestamps(tmy: DataArray) -> pd.DatetimeIndex:
    """Return a monotonic slice of the TMY time axis for frequency inference.

    Source-year timestamps jump at month boundaries, so infer frequency from
    the first typical month rather than the full January–December series.
    """
    timestamps = pd.DatetimeIndex(tmy.get_index("time"))
    if "tmy_month" not in tmy.coords or tmy.sizes.get("time", 0) < 2:
        return timestamps
    months = np.asarray(tmy["tmy_month"].values)
    return timestamps[months == months[0]]


def _resolve_tmy_frequency_display(
    *,
    timestamps,
    statistics_by_variable: dict[MeteorologicalVariable, dict] | None,
) -> str:
    """Return a human-readable native timestep for the assembled TMY."""
    frequency_timestamps = None
    if statistics_by_variable:
        for statistics in statistics_by_variable.values():
            tmy = statistics.get(TMY_COLUMN_NAME)
            if tmy is not None and tmy.sizes.get("time", 0) >= 2:
                frequency_timestamps = _assembled_tmy_frequency_timestamps(tmy)
                break
    if frequency_timestamps is None and timestamps is not None and len(timestamps) >= 2:
        frequency_timestamps = pd.DatetimeIndex(timestamps)
    if frequency_timestamps is None:
        return "—"
    frequency, frequency_label_text = resolve_frequency_from_data(frequency_timestamps)
    return format_time_frequency_display(frequency, frequency_label_text)


def _format_source_year_coverage(
    statistics_by_variable: dict[MeteorologicalVariable, dict] | None,
) -> tuple[str, str]:
    """Return source-year span and distinct years used in typical months."""
    if not statistics_by_variable:
        return "—", "—"
    reference = next(iter(statistics_by_variable.values()))
    source_years = reference.get(SOURCE_YEARS_COLUMN_NAME)
    if source_years is None or source_years.size == 0:
        return "—", "—"
    years = [int(year) for year in source_years.values]
    distinct_years = sorted(set(years))
    return (
        f"{min(years)}–{max(years)} ({len(distinct_years)} distinct)",
        ", ".join(str(year) for year in distinct_years),
    )


def _legacy_weight_variable_for_output(
    variable: MeteorologicalVariable,
) -> PvgisLegacyMeteorologicalVariable:
    """Map output variable names back to legacy weighting variables."""
    if variable == MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE:
        return PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT
    return PvgisLegacyMeteorologicalVariable(variable.value)


def _format_method_weights(
    *,
    weighting_scheme: str,
    meteorological_variables: Sequence[MeteorologicalVariable],
) -> str:
    """Format per-variable weighting values for display in the Method panel."""
    lines: list[str] = []
    if weighting_scheme.startswith("PVGIS-legacy-"):
        legacy_scheme = coerce_pvgis_legacy_weighting_scheme(weighting_scheme)
        for variable in meteorological_variables:
            legacy_variable = _legacy_weight_variable_for_output(variable)
            weight = get_pvgis_legacy_weight(legacy_scheme, legacy_variable)
            lines.append(
                f"• {tmy_weighting_variable_display_name(variable)}: {weight:g}"
            )
        return "\n".join(lines)

    scheme = coerce_typical_meteorological_month_weighting_scheme(weighting_scheme)
    for variable in meteorological_variables:
        weight = get_typical_meteorological_month_weighting_scheme(scheme, variable)
        lines.append(
            f"• {tmy_weighting_variable_display_name(variable)}: {float(weight):g}"
        )
    return "\n".join(lines)


def format_weighting_scheme_label_and_reference(
    weighting_scheme: str,
) -> tuple[str, str | None]:
    """Return a readable scheme label and optional literature reference.

    Parameters
    ----------
    weighting_scheme : str
        Canonical scheme value, literature alias, or bracket form such as
        ``[50]``.

    Returns
    -------
    label : str
        Display label for the scheme, including a literature alias when known.
    reference : str or None
        Citation text for named schemes (``ISO-TMY``, ``Sandia``,
        ``NSRDB-TMY``), PVGIS-legacy schemes, and literature schemes,
        otherwise ``None``.
    """
    if str(weighting_scheme).startswith("PVGIS-legacy-"):
        try:
            legacy_scheme = coerce_pvgis_legacy_weighting_scheme(weighting_scheme)
        except ValueError:
            legacy_scheme = None
        if legacy_scheme is not None:
            return (
                legacy_scheme.value,
                PVGIS_LEGACY_WEIGHTING_SCHEME_REFERENCES.get(legacy_scheme),
            )

    try:
        scheme = coerce_typical_meteorological_month_weighting_scheme(weighting_scheme)
        scheme_value = scheme.value
    except ValueError:
        scheme = None
        scheme_value = weighting_scheme

    alias = next(
        (
            name
            for name, member in WEIGHTING_SCHEME_REFERENCE_ALIAS_LABELS.items()
            if member == scheme
        ),
        None,
    )

    if scheme_value.startswith("[") and scheme_value.endswith("]"):
        references: list[str] = []
        token = scheme_value.strip("[]")
        if "e" in token:
            start_str, end_str = token.split("e", maxsplit=1)
            if start_str.isdigit() and end_str.isdigit():
                start, end = int(start_str), int(end_str)
                references = [
                    f"[{idx}] {LITERATURE_WEIGHTING_SCHEME_REFERENCES[idx]}"
                    for idx in range(start, end + 1)
                    if idx in LITERATURE_WEIGHTING_SCHEME_REFERENCES
                ]
        else:
            indices = [
                int(part.strip()) for part in token.split(",") if part.strip().isdigit()
            ]
            references = [
                f"[{idx}] {LITERATURE_WEIGHTING_SCHEME_REFERENCES[idx]}"
                for idx in indices
                if idx in LITERATURE_WEIGHTING_SCHEME_REFERENCES
            ]
        label = f"Literature scheme {scheme_value}"
        if alias is not None:
            label = f"{label} ({alias})"
        return label, "\n".join(references) if references else None
    if scheme is not None:
        named_reference = WEIGHTING_SCHEME_REFERENCES.get(scheme)
        if named_reference is not None:
            return scheme_value, named_reference
    return scheme_value, None


def build_tmy_method_panel(
    *,
    weighting_scheme: str,
    finkelstein_schafer_method: str,
    meteorological_variables: Sequence[MeteorologicalVariable],
    statistics_by_variable: dict[MeteorologicalVariable, dict] | None = None,
) -> Panel:
    """Build a method panel for TMY scheme/algorithm metadata."""
    weighting_label, reference_label = format_weighting_scheme_label_and_reference(
        weighting_scheme
    )
    weights_text = _format_method_weights(
        weighting_scheme=weighting_scheme,
        meteorological_variables=meteorological_variables,
    )
    table = Table(box=None, show_header=False, show_edge=False, pad_edge=False)
    table.add_column(justify="right", style="bold cyan", no_wrap=True)
    table.add_column(justify="left", no_wrap=False)
    table.add_row("Weighting:", f"[bold green]{weighting_label}[/bold green]")
    if reference_label is not None:
        table.add_row("Reference:", f"[bold blue]{reference_label}[/bold blue]")
    table.add_row(
        "Algorithm:", f"[bold yellow]{finkelstein_schafer_method}[/bold yellow]"
    )
    table.add_row(
        "Variables:",
        f"[bold magenta]{', '.join(get_display_column_name(variable.value) for variable in meteorological_variables)}[/bold magenta]",
    )
    table.add_row("Weights:", f"[bold white]{weights_text}[/bold white]")
    return Panel(
        table,
        subtitle="Method",
        subtitle_align="right",
        safe_box=True,
        border_style="dim",
        padding=(0, 2),
        expand=False,
    )


def build_tmy_location_panel(
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    rounding_places: int | None,
) -> Panel:
    """Build a location panel (latitude, longitude, elevation)."""
    places = rounding_places if rounding_places is not None else 3
    table = Table(
        box=None,
        show_header=True,
        header_style="bold dim",
        show_edge=False,
        pad_edge=False,
    )
    table.add_column(
        LATITUDE_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold", no_wrap=True
    )
    table.add_column(
        LONGITUDE_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold", no_wrap=True
    )
    table.add_column(
        ELEVATION_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold", no_wrap=True
    )
    table.add_row(
        f"{round_float_values(latitude, places)}",
        f"{round_float_values(longitude, places)}",
        f"{elevation}",
    )
    return Panel(
        table,
        subtitle="Location",
        subtitle_align="right",
        safe_box=True,
        border_style="dim",
        padding=(0, 2),
        expand=False,
    )


def build_tmy_time_panel(
    *,
    start_time,
    end_time,
    timestamps,
    irradiance_time_offset: float,
    rounding_places: int | None,
    timezone: ZoneInfo | None = None,
    statistics_by_variable: dict[MeteorologicalVariable, dict] | None = None,
) -> Panel:
    """Build a time panel (start, end, frequency, timezone, irradiance offset).

    Calculations run in UTC. When ``timezone`` is set, period bounds are shown
    in that zone; otherwise they are shown as UTC. EPW export always uses the
    location local zone separately. Frequency is inferred from the assembled TMY
    series when available.

    Parameters
    ----------
    start_time : datetime or None
        Period start in UTC (naive or aware).
    end_time : datetime or None
        Period end in UTC (naive or aware).
    timestamps : DatetimeIndex or None
        Fallback timestamps used when start/end are unset.
    irradiance_time_offset : float
        Irradiance time offset in hours.
    rounding_places : int or None
        Decimal places for the offset display value.
    timezone : ZoneInfo or None, optional
        Display timezone. When ``None``, the panel shows UTC.
    statistics_by_variable : dict, optional
        TMY results used to infer period bounds and native frequency when
        start/end/timestamps are missing.

    Returns
    -------
    Panel
        Rich panel with the formatted time metadata.
    """
    places = rounding_places if rounding_places is not None else 3
    display_start = convert_utc_timestamps_for_display(
        pd.Timestamp(start_time) if start_time is not None else None,
        timezone,
    )
    display_end = convert_utc_timestamps_for_display(
        pd.Timestamp(end_time) if end_time is not None else None,
        timezone,
    )
    display_timestamps = convert_utc_timestamps_for_display(timestamps, timezone)
    period_start, period_end = _resolve_tmy_period_bounds(
        start_time=display_start,
        end_time=display_end,
        timestamps=display_timestamps,
        statistics_by_variable=statistics_by_variable,
    )
    frequency_display = _resolve_tmy_frequency_display(
        timestamps=display_timestamps,
        statistics_by_variable=statistics_by_variable,
    )

    table = Table(
        box=None,
        show_header=True,
        header_style="bold dim",
        show_edge=False,
        pad_edge=False,
    )
    table.add_column(
        START_TIME_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold", no_wrap=True
    )
    table.add_column(
        FREQUENCY_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold", no_wrap=True
    )
    table.add_column(
        END_TIME_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold", no_wrap=True
    )
    table.add_column(TIMEZONE_NAME, justify="center", style="bold", no_wrap=True)
    table.add_column(
        "Irradiance offset (h)",
        justify="center",
        style="bold",
        no_wrap=True,
    )
    table.add_row(
        period_start,
        frequency_display,
        period_end,
        _display_timezone_label(timezone),
        f"{round_float_values(irradiance_time_offset, places)}",
    )
    return Panel(
        table,
        subtitle="Time",
        subtitle_align="right",
        safe_box=True,
        border_style="dim",
        padding=(0, 2),
        expand=False,
    )


def print_tmy_location(
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    rounding_places: int | None,
) -> None:
    """Print a location panel (latitude, longitude, elevation) matching the CLI style."""
    Console().print(
        build_tmy_location_panel(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            rounding_places=rounding_places,
        )
    )


def print_tmy_location_and_time(
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    rounding_places: int | None,
    start_time,
    end_time,
    timestamps,
    irradiance_time_offset: float,
    weighting_scheme: str,
    finkelstein_schafer_method: str,
    meteorological_variables: Sequence[MeteorologicalVariable],
    timezone: ZoneInfo | None = None,
    statistics_by_variable: dict[MeteorologicalVariable, dict] | None = None,
) -> None:
    """Print location/time side by side, plus a separate method panel.

    Parameters
    ----------
    longitude : float
        Site longitude in degrees.
    latitude : float
        Site latitude in degrees.
    elevation : float
        Site elevation in metres.
    rounding_places : int or None
        Decimal places for location and offset values.
    start_time : datetime or None
        Period start in UTC.
    end_time : datetime or None
        Period end in UTC.
    timestamps : DatetimeIndex or None
        Fallback timestamps when start/end are unset.
    irradiance_time_offset : float
        Irradiance time offset in hours.
    weighting_scheme : str
        Weighting scheme label shown in the method panel.
    finkelstein_schafer_method : str
        Finkelstein-Schafer method label shown in the method panel.
    meteorological_variables : sequence of MeteorologicalVariable
        Variables included in the method panel.
    timezone : ZoneInfo or None, optional
        Display timezone for the time panel. When ``None``, UTC is shown.
    statistics_by_variable : dict, optional
        TMY results used for method-panel weights and period inference.

    Returns
    -------
    None
        Prints Rich panels to the console.
    """
    console = Console()
    console.print(
        Columns(
            [
                build_tmy_location_panel(
                    longitude=longitude,
                    latitude=latitude,
                    elevation=elevation,
                    rounding_places=rounding_places,
                ),
                build_tmy_time_panel(
                    start_time=start_time,
                    end_time=end_time,
                    timestamps=timestamps,
                    irradiance_time_offset=irradiance_time_offset,
                    rounding_places=rounding_places,
                    timezone=timezone,
                    statistics_by_variable=statistics_by_variable,
                ),
            ],
            expand=False,
            padding=2,
        )
    )
    console.print(
        build_tmy_method_panel(
            weighting_scheme=weighting_scheme,
            finkelstein_schafer_method=finkelstein_schafer_method,
            meteorological_variables=meteorological_variables,
            statistics_by_variable=statistics_by_variable,
        )
    )


def print_tmy_summary(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    *,
    rounding_places: int | None,
) -> None:
    """Print a compact 12-month TMY summary: source year and monthly mean per variable.

    The columns follow the same series set as the hourly table, the series CSV,
    and ``--uniplot``: the fixed series until a second ``-v``, which adds
    month-selection series that are not already in that set.
    """
    console = Console()

    variables = list(statistics_by_variable)
    if not variables:
        return

    source_years = statistics_by_variable[variables[0]].get(SOURCE_YEARS_COLUMN_NAME)

    table = Table(
        show_header=True,
        header_style="bold magenta",
        row_styles=["none", "dim"],
        box=SIMPLE_HEAD,
        highlight=True,
    )
    table.add_column("Month", justify="right", style="bright_blue", no_wrap=True)
    if source_years is not None:
        table.add_column("Source year", justify="right", style="green")
    for meteorological_variable in variables:
        table.add_column(
            _tmy_variable_display_name(meteorological_variable),
            justify="right",
            style="cyan",
        )

    monthly_means = {
        meteorological_variable: _monthly_summary_series(
            _tmy_series(statistics),
            meteorological_variable,
        )
        for meteorological_variable, statistics in statistics_by_variable.items()
    }

    months = (
        source_years.month.values
        if source_years is not None
        else monthly_means[variables[0]].month.values
    )
    for month in months:
        cells = [calendar.month_name[int(month)]]
        if source_years is not None:
            cells.append(str(int(source_years.sel(month=month).values.item())))
        for meteorological_variable in variables:
            value = float(
                monthly_means[meteorological_variable].sel(month=month).values.item()
            )
            if rounding_places is not None:
                value = round(value, rounding_places)
            cells.append(str(value))
        table.add_row(*cells)

    panel = Panel(
        table,
        title="[bold cyan]Typical Month Aggregates[/bold cyan]",
        title_align="center",
        subtitle="Typical Meteorological Year",
        subtitle_align="right",
        expand=False,
    )
    console.print(panel)


def _circular_mean_degrees(values: np.ndarray) -> float:
    """Mean of angles in degrees, on the circle."""
    radians = np.deg2rad(values)
    mean = np.arctan2(np.nanmean(np.sin(radians)), np.nanmean(np.cos(radians)))
    return float(np.rad2deg(mean) % 360.0)


def _monthly_summary_series(
    tmy_series: DataArray,
    meteorological_variable: MeteorologicalVariable,
) -> DataArray:
    """Return monthly summary values aligned with variable semantics.

    - ``MAX_*`` variables: monthly mean of daily maxima.
    - ``MIN_*`` variables: monthly mean of daily minima.
    - Other variables: monthly mean of hourly values.
    """
    time_index = pd.DatetimeIndex(tmy_series.get_index("time"))
    values = pd.Series(tmy_series.values.astype(float), index=time_index)
    if meteorological_variable == MeteorologicalVariable.WIND_DIRECTION:
        monthly_values = [
            _circular_mean_degrees(group.to_numpy(dtype=float))
            for _, group in values.groupby(time_index.month)
        ]
        months = list(values.groupby(time_index.month).groups)
        return DataArray(
            monthly_values,
            coords={"month": months},
            dims=["month"],
        )
    # Group by calendar parts so mixed source years (a non-monotonic index)
    # still yield one value per TMY month.
    if meteorological_variable.name.startswith("MAX_"):
        daily = values.groupby(
            [time_index.year, time_index.month, time_index.day]
        ).max()
        monthly = daily.groupby(level=1).mean()
    elif meteorological_variable.name.startswith("MIN_"):
        daily = values.groupby(
            [time_index.year, time_index.month, time_index.day]
        ).min()
        monthly = daily.groupby(level=1).mean()
    else:
        monthly = values.groupby(time_index.month).mean()

    return DataArray(
        monthly.to_numpy(),
        coords={"month": monthly.index.to_numpy()},
        dims=["month"],
    )


def solar_altitude_output_values(
    solar_altitude_radians: DataArray,
    *,
    angle_output_units: str,
    rounding_places: int | None = None,
) -> tuple[np.ndarray, str]:
    """Convert solar altitude from radians for ``--aou`` display."""
    values = np.asarray(solar_altitude_radians.values, dtype=float)
    if angle_output_units == DEGREES:
        values = np.degrees(values)
        unit = SYMBOL_DEGREES
    else:
        unit = SYMBOL_RADIANS
    if rounding_places is not None:
        values = np.round(values, rounding_places)
    return values, unit


def solar_altitude_column_label() -> str:
    """CLI label for the solar-position altitude column."""
    return get_display_column_name(SOLAR_ALTITUDE_COLUMN_KEY)


def print_tmy_verbose(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    *,
    longitude: float,
    latitude: float,
    rounding_places: int | None,
    index: bool,
    timezone: ZoneInfo | None = None,
    solar_altitude_radians: DataArray | None = None,
    angle_output_units: str = RADIANS,
) -> None:
    """Print the full TMY series as a single table with one column per variable.

    Parameters
    ----------
    statistics_by_variable : dict
        TMY results keyed by meteorological variable.
    longitude : float
        Site longitude in degrees (reserved for future caption use).
    latitude : float
        Site latitude in degrees (reserved for future caption use).
    rounding_places : int or None
        Decimal places applied to printed values.
    index : bool
        When ``True``, include a row-index column.
    timezone : ZoneInfo or None, optional
        Display timezone for the time axis. When ``None``, times are shown as
        UTC.
    solar_altitude_radians : DataArray or None, optional
        Solar position altitude in radians; appended last when given.
    angle_output_units : str, optional
        ``degrees`` or ``radians`` for solar altitude (``--aou``).

    Returns
    -------
    None
        Prints a Rich panel to the console.
    """
    console = Console()

    variables = list(statistics_by_variable)
    if not variables and solar_altitude_radians is None:
        return

    columns: dict[str, np.ndarray] = {}
    time_index: pd.DatetimeIndex | None = None
    for meteorological_variable, statistics in statistics_by_variable.items():
        tmy = _tmy_series(statistics)
        values = tmy.values.astype(float)
        if rounding_places is not None:
            values = np.round(values, rounding_places)
        columns[_tmy_hourly_series_display_name(meteorological_variable)] = values
        if time_index is None:
            time_index = pd.DatetimeIndex(tmy.get_index("time"))
    if solar_altitude_radians is not None:
        altitude_values, _ = solar_altitude_output_values(
            solar_altitude_radians,
            angle_output_units=angle_output_units,
            rounding_places=rounding_places,
        )
        columns[solar_altitude_column_label()] = altitude_values
        if time_index is None:
            time_index = pd.DatetimeIndex(solar_altitude_radians.get_index("time"))
    if time_index is None:
        return

    time_index = convert_utc_timestamps_for_display(time_index, timezone)

    table = Table(
        show_header=True,
        header_style="bold magenta",
        row_styles=["none", "dim"],
        box=SIMPLE_HEAD,
        highlight=True,
    )
    if index:
        table.add_column("#", justify="right", style="bright_blue", no_wrap=True)
    table.add_column("Datetime", justify="left", no_wrap=True)
    for label in columns:
        table.add_column(label, justify="right", style="cyan")

    time_labels = time_index.strftime("%Y-%m-%d %H:%M:%S")
    for row_index, time_label in enumerate(time_labels):
        cells: list[str] = []
        if index:
            cells.append(str(row_index))
        cells.append(time_label)
        cells.extend(str(values[row_index]) for values in columns.values())
        table.add_row(*cells)

    panel = Panel(
        table,
        subtitle="Typical Meteorological Year time series",
        subtitle_align="right",
        expand=False,
    )
    console.print(panel)


TMY_VARIABLE_UNITS: dict[MeteorologicalVariable, str] = {
    MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: SYMBOL_UNIT_TEMPERATURE,
    MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: SYMBOL_UNIT_TEMPERATURE,
    MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: SYMBOL_UNIT_TEMPERATURE,
    MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: SYMBOL_UNIT_TEMPERATURE,
    MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: SYMBOL_UNIT_TEMPERATURE,
    MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: SYMBOL_UNIT_TEMPERATURE,
    MeteorologicalVariable.MAX_WIND_SPEED: SYMBOL_UNIT_WIND_SPEED,
    MeteorologicalVariable.MEAN_WIND_SPEED: SYMBOL_UNIT_WIND_SPEED,
    MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: SYMBOL_PERCENTAGE,
    MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: IRRADIANCE_UNIT,
    MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: IRRADIANCE_UNIT,
    MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE: IRRADIANCE_UNIT,
    MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: IRRADIANCE_UNIT,
    MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS: IRRADIANCE_UNIT,
    MeteorologicalVariable.SURFACE_PRESSURE: "Pa",
    MeteorologicalVariable.WIND_DIRECTION: "°",
}

# Matplotlib defaults to DejaVu Sans, which lacks CLI emoji/special symbols.
TMY_VARIABLE_PLOT_UNITS: dict[MeteorologicalVariable, str] = {
    MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: "°C",
    MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: "°C",
    MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: "°C",
    MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: "°C",
    MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: "°C",
    MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: "°C",
    MeteorologicalVariable.MAX_WIND_SPEED: "m/s",
    MeteorologicalVariable.MEAN_WIND_SPEED: "m/s",
    MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: "%",
    MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: IRRADIANCE_UNIT,
    MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: IRRADIANCE_UNIT,
    MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE: IRRADIANCE_UNIT,
    MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: IRRADIANCE_UNIT,
    MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS: IRRADIANCE_UNIT,
    MeteorologicalVariable.SURFACE_PRESSURE: "Pa",
    MeteorologicalVariable.WIND_DIRECTION: "degrees",
}

MONTH_COLUMN_NAME = "month"
YEAR_COLUMN_NAME = "year"


def _tmy_column_name(variable: MeteorologicalVariable) -> str:
    """Return the snake_case API/component key for a meteorological variable."""
    return variable.value


def _tmy_variable_display_name(variable: MeteorologicalVariable) -> str:
    """Return the CLI table header for a TMY meteorological variable."""
    return get_symbolized_column_name(_tmy_column_name(variable))


def _tmy_hourly_series_display_name(variable: MeteorologicalVariable) -> str:
    """Name one column of the assembled series.

    The series keeps the input timestep. ``mean_`` belongs to the monthly
    aggregate and to the daily statistic used for month selection.
    """
    return get_display_column_name(tmy_hourly_series_key(variable))


def _tmy_variable_plot_label(variable: MeteorologicalVariable) -> str:
    """Return a DejaVu-safe axis label for matplotlib plots."""
    label = get_display_column_name(_tmy_column_name(variable))
    unit = TMY_VARIABLE_PLOT_UNITS.get(variable, "")
    if unit:
        return f"{label} ({unit})"
    return label


def _tmy_hourly_series_plot_label(variable: MeteorologicalVariable) -> str:
    """Axis label for the assembled series at its input timestep."""
    label = _tmy_hourly_series_display_name(variable)
    unit = TMY_VARIABLE_PLOT_UNITS.get(variable, "")
    if unit:
        return f"{label} ({unit})"
    return label


def tmy_variable_unit(variable: MeteorologicalVariable) -> str:
    """Return the display unit for a TMY meteorological variable."""
    return TMY_VARIABLE_UNITS.get(variable, "")


def uniplot_tmy_series(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    *,
    terminal_width_fraction: float,
    solar_altitude_radians: DataArray | None = None,
    angle_output_units: str = RADIANS,
) -> None:
    """Plot each TMY series in the terminal against a yearless day-of-year axis.

    Each typical month keeps its real source year on the time coordinate, so a
    datetime x-axis would jump between years. Day-of-year keeps the series in
    calendar order from January to December.
    """
    terminal_columns, _ = shutil.get_terminal_size()
    plot_width = int(terminal_columns * terminal_width_fraction)
    console = Console()

    for meteorological_variable, statistics in statistics_by_variable.items():
        tmy_series = _tmy_series(statistics)
        time_index = pd.DatetimeIndex(tmy_series.get_index("time"))
        day_of_year = (
            time_index.day_of_year
            + time_index.hour / 24.0
            + time_index.minute / 1440.0
        ).to_numpy(dtype=float)
        console.print("[reverse]Uniplot[/reverse]")
        uniplot_plot(
            xs=[day_of_year],
            ys=[tmy_series.values.astype(float)],
            lines=True,
            title=f"Typical Meteorological Year ({_tmy_hourly_series_display_name(meteorological_variable)})",
            legend_labels=["TMY"],
            x_unit=" day of year",
            y_unit=" " + tmy_variable_unit(meteorological_variable),
            width=plot_width,
        )
    if solar_altitude_radians is not None:
        time_index = pd.DatetimeIndex(solar_altitude_radians.get_index("time"))
        day_of_year = (
            time_index.dayofyear + time_index.hour / 24.0 + time_index.minute / 1440.0
        ).to_numpy(dtype=float)
        altitude_values, unit = solar_altitude_output_values(
            solar_altitude_radians,
            angle_output_units=angle_output_units,
        )
        console.print("[reverse]Uniplot[/reverse]")
        uniplot_plot(
            xs=[day_of_year],
            ys=[altitude_values],
            lines=True,
            title=f"Typical Meteorological Year ({solar_altitude_column_label()})",
            legend_labels=["TMY"],
            x_unit=" day of year",
            y_unit=" " + unit,
            width=plot_width,
        )


def _tmy_variable_plot_path(
    plot_output_dir: Path,
    default_filename: str,
    variable_suffix: str,
) -> Path:
    return plot_output_dir / default_filename.replace(".png", f"_{variable_suffix}.png")


def plot_tmy_year_results(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    *,
    weighting_scheme: str,
    limit_x_axis_to_tmy_extent: bool,
    show_input_series: bool,
    show_legend: bool,
    plot_output_dir: Path,
    quiet: bool,
) -> list[Path]:
    """Write the TMY year plot for each meteorological variable."""
    plot_output_dir.mkdir(parents=True, exist_ok=True)
    default_filename = resolve_tmy_plot_default_filename(TMYStatisticModel.tmy)
    saved_plots: list[Path] = []
    console = Console()

    for meteorological_variable, statistics in statistics_by_variable.items():
        variable_suffix = meteorological_variable.value
        plot_path = _tmy_variable_plot_path(
            plot_output_dir, default_filename, variable_suffix
        )
        plot_tmy(
            tmy_series=statistics.get(TMY_COLUMN_NAME),
            variable=variable_suffix,
            finkelstein_schafer_statistic=statistics.get(
                FinkelsteinSchaferStatisticModel.finkelsteinschafer.value
            ),
            typical_months=statistics.get(TYPICAL_MONTHS_COLUMN_NAME),
            input_series=statistics.get(meteorological_variable),
            limit_x_axis_to_tmy_extent=limit_x_axis_to_tmy_extent,
            show_input_series=show_input_series,
            show_legend=show_legend,
            title="Typical Meteorological Year",
            y_label=_tmy_hourly_series_plot_label(meteorological_variable),
            weighting_scheme=weighting_scheme,
            plot_path=str(plot_path),
            to_file=True,
        )
        saved_plots.append(plot_path)

    if not quiet:
        for plot_path in saved_plots:
            console.print(f"Wrote plot [bold]{plot_path.resolve()}[/bold]")

    return saved_plots


def _daily_statistics_x_label(statistic_data: Dataset | DataArray) -> str:
    coords = (
        statistic_data.coords
        if isinstance(statistic_data, DataArray)
        else statistic_data.coords
    )
    return "Date" if "time" in coords else "Day"


def plot_tmy_statistic_results(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    statistics: list,
    *,
    weighting_scheme: str,
    plot_output_dir: Path,
    quiet: bool,
) -> list[Path]:
    """Write additional meteorological-variable statistic plots to disk."""
    plot_output_dir.mkdir(parents=True, exist_ok=True)
    saved_plots: list[Path] = []
    console = Console()

    for meteorological_variable, variable_statistics in statistics_by_variable.items():
        variable_suffix = meteorological_variable.value
        for statistic in statistics:
            if statistic == TMYStatisticModel.tmy:
                continue

            result_key = tmy_statistic_result_key(statistic)
            statistic_data = variable_statistics.get(result_key)
            if statistic_data is None or statistic_data is NOT_AVAILABLE:
                logger.warning(
                    f"Skipping plot for {meteorological_variable.value} / "
                    f"{result_key}: no data available."
                )
                continue

            plot_function = resolve_tmy_plot_function(statistic)
            default_filename = resolve_tmy_plot_default_filename(statistic)
            plot_path = _tmy_variable_plot_path(
                plot_output_dir, default_filename, variable_suffix
            )

            if statistic == TMYStatisticModel.ranked:
                variable_label = _tmy_variable_plot_label(meteorological_variable)
                plot_function(
                    ranked_finkelstein_schafer_statistic=statistic_data,
                    weighting_scheme=weighting_scheme,
                    plot_path=str(plot_path),
                    to_file=True,
                    title=f"Ranked Finkelstein-Schafer statistic — {variable_label}",
                    colorbar_label="Rank",
                )
            elif statistic == TMYStatisticModel.daily_statistics:
                variable_label = _tmy_variable_plot_label(meteorological_variable)
                plot_function(
                    statistic_data,
                    plot_path=str(plot_path),
                    title=f"Daily statistics — {variable_label}",
                    y_label=variable_label,
                    x_label=_daily_statistics_x_label(statistic_data),
                )
            elif statistic == TMYStatisticModel.weighted:
                variable_label = _tmy_variable_plot_label(meteorological_variable)
                plot_function(
                    statistic_data,
                    plot_path=str(plot_path),
                    title=f"Weighted Finkelstein-Schafer statistic — {variable_label}",
                    colorbar_label="Weighted Finkelstein-Schafer statistic",
                )
            elif statistic == TMYStatisticModel.finkelsteinschafer:
                variable_label = _tmy_variable_plot_label(meteorological_variable)
                plot_function(
                    statistic_data,
                    plot_path=str(plot_path),
                    title=f"Finkelstein-Schafer statistic — {variable_label}",
                    colorbar_label="Finkelstein-Schafer statistic",
                )
            elif statistic == TMYStatisticModel.yearly_ecdf:
                variable_label = _tmy_variable_plot_label(meteorological_variable)
                plot_function(
                    statistic_data,
                    plot_path=str(plot_path),
                    title=f"Yearly monthly ECDFs — {variable_label}",
                )
            elif statistic == TMYStatisticModel.long_term_ecdf:
                variable_label = _tmy_variable_plot_label(meteorological_variable)
                plot_function(
                    statistic_data,
                    plot_path=str(plot_path),
                    title=f"Long-term monthly ECDFs — {variable_label}",
                )
            else:
                plot_function(statistic_data, plot_path=str(plot_path))

            if not plot_path.is_file():
                raise OSError(f"Plot was not written: {plot_path}")

            saved_plots.append(plot_path)

    if not quiet:
        for plot_path in saved_plots:
            console.print(f"Wrote plot [bold]{plot_path.resolve()}[/bold]")

    return saved_plots


# One ``-v`` prints the fixed hourly series. A second ``-v`` adds the series
# that entered month selection. A third ``-v`` adds solar altitude for DNI.
CALCULATION_VARIABLES_VERBOSITY = 2
SOLAR_ALTITUDE_VERBOSITY = 3


def tmy_series_for_verbosity(
    verbose: int,
    published: dict[MeteorologicalVariable, dict],
    selection_results: dict[MeteorologicalVariable, dict],
) -> dict[MeteorologicalVariable, dict]:
    """Series for the monthly mean table as verbosity increases.

    ``-vv`` adds scored meteorological series that are not in the fixed set
    (for example relative humidity for ``ISO-TMY``). DNI conversion inputs are
    not included here.
    """
    if verbose >= CALCULATION_VARIABLES_VERBOSITY:
        return include_calculation_variables(published, selection_results)
    return published


def tmy_hourly_series_for_verbosity(
    verbose: int,
    published: dict[MeteorologicalVariable, dict],
    selection_results: dict[MeteorologicalVariable, dict],
    *,
    dni_conversion_details: dict[MeteorologicalVariable, dict] | None = None,
) -> dict[MeteorologicalVariable, dict]:
    """Series for the hourly table, series CSV, and uniplot.

    Same as the monthly table. Optional ``dni_conversion_details`` may append
    extra columns after the fixed set when present (kept for compatibility;
    BHI is now published in the fixed set).
    """
    series = tmy_series_for_verbosity(verbose, published, selection_results)
    if verbose < CALCULATION_VARIABLES_VERBOSITY or not dni_conversion_details:
        return series
    from pvgis.algorithms.tmy.weighting_scheme_model import (
        TMY_DNI_CONVERSION_DETAIL_VARIABLES,
    )

    combined = dict(series)
    for variable in TMY_DNI_CONVERSION_DETAIL_VARIABLES:
        if variable in dni_conversion_details and variable not in combined:
            combined[variable] = dni_conversion_details[variable]
    return combined


def include_calculation_variables(
    published: dict[MeteorologicalVariable, dict],
    selection_results: dict[MeteorologicalVariable, dict],
) -> dict[MeteorologicalVariable, dict]:
    """Return the published series plus scored series not printed by default."""
    combined = dict(published)
    for variable, statistics in selection_results.items():
        if variable not in combined:
            combined[variable] = statistics
    return combined


def write_tmy_selection_csv(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    path: Path,
) -> None:
    """Write the TMY definition: which source year each typical month is taken from."""
    variables = list(statistics_by_variable)
    if not variables:
        return
    source_years = statistics_by_variable[variables[0]].get(SOURCE_YEARS_COLUMN_NAME)
    if source_years is None:
        return

    header = ",".join(
        get_display_column_name(name) for name in (MONTH_COLUMN_NAME, YEAR_COLUMN_NAME)
    )
    lines = [header]
    for month in source_years.month.values:
        year = int(source_years.sel(month=month).values)
        lines.append(f"{int(month)},{year}")
    path.write_text("\n".join(lines) + "\n")


def format_tmy_series_csv(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    *,
    rounding_places: int | None,
    timezone: ZoneInfo | None = None,
    time_offset_hours: float = 0.0,
    solar_altitude_radians: DataArray | None = None,
    angle_output_units: str = RADIANS,
) -> str:
    """Return the assembled TMY time series as a CSV string (CLI labels).

    ``Datetime`` is the source hour, rounded to a whole second. ``Time Offset``
    is the shift applied to that hour, as ``MM:SS.z``, repeated on every row.
    ``--timezone`` does not rewrite either column. Solar altitude, when given,
    is appended last and converted with ``angle_output_units`` (``--aou``).
    """
    columns: dict[str, np.ndarray] = {}
    time_index: pd.DatetimeIndex | None = None
    for meteorological_variable, statistics in statistics_by_variable.items():
        tmy = _tmy_series(statistics)
        values = tmy.values.astype(float)
        if rounding_places is not None:
            values = np.round(values, rounding_places)
        label = _tmy_hourly_series_display_name(meteorological_variable)
        columns[label] = values
        if time_index is None:
            time_index = pd.DatetimeIndex(tmy.get_index("time"))
    if solar_altitude_radians is not None:
        altitude_values, _ = solar_altitude_output_values(
            solar_altitude_radians,
            angle_output_units=angle_output_units,
            rounding_places=rounding_places,
        )
        columns[solar_altitude_column_label()] = altitude_values
        if time_index is None:
            time_index = pd.DatetimeIndex(solar_altitude_radians.get_index("time"))

    if time_index is None:
        return ""

    time_labels = [
        _csv_timestamp_label(stamp, time_offset_hours) for stamp in time_index
    ]
    offset_label = format_time_offset_mmss(time_offset_hours)
    header = ",".join(
        [
            get_display_column_name("datetime"),
            get_display_column_name("time_offset"),
            *columns,
        ]
    )
    lines = [header]
    for row_index, time_label in enumerate(time_labels):
        row_values = ",".join(str(values[row_index]) for values in columns.values())
        lines.append(f"{time_label},{offset_label},{row_values}")

    return "\n".join(lines) + "\n"


def write_tmy_series_csv(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    path: Path,
    *,
    rounding_places: int | None,
    timezone: ZoneInfo | None = None,
    time_offset_hours: float = 0.0,
    solar_altitude_radians: DataArray | None = None,
    angle_output_units: str = RADIANS,
) -> None:
    """Write the assembled TMY time series CSV to ``path`` (CLI labels)."""
    path.write_text(
        format_tmy_series_csv(
            statistics_by_variable,
            rounding_places=rounding_places,
            timezone=timezone,
            time_offset_hours=time_offset_hours,
            solar_altitude_radians=solar_altitude_radians,
            angle_output_units=angle_output_units,
        )
    )


def build_epw_input_hourly_series(
    *,
    meteorological_time_series: dict,
    global_horizontal_irradiance_series: Path | None,
    direct_horizontal_irradiance_series: Path | None,
    dew_point_temperature_series: Path | None = None,
    surface_thermal_radiation_series: Path | None = None,
    surface_pressure_series: Path | None = None,
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps,
    start_time,
    end_time,
    neighbor_lookup: MethodForInexactMatches,
    tolerance: float | None,
    mask_and_scale: bool,
    in_memory: bool,
    verbose: int,
    log: int = LOG_LEVEL_DEFAULT,
    legacy_beam_is_horizontal: bool = True,
) -> dict[MeteorologicalVariable, DataArray]:
    """Resolve hourly inputs needed for EPW export beyond the TMY weighting scheme."""
    return assemble_epw_input_hourly_series(
        meteorological_time_series=meteorological_time_series,
        global_horizontal_irradiance_series=global_horizontal_irradiance_series,
        direct_horizontal_irradiance_series=direct_horizontal_irradiance_series,
        dew_point_temperature_series=dew_point_temperature_series,
        surface_thermal_radiation_series=surface_thermal_radiation_series,
        surface_pressure_series=surface_pressure_series,
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        timestamps=timestamps,
        start_time=start_time,
        end_time=end_time,
        neighbor_lookup=neighbor_lookup,
        tolerance=tolerance,
        mask_and_scale=mask_and_scale,
        in_memory=in_memory,
        verbose=verbose,
        log=log,
        legacy_beam_is_horizontal=legacy_beam_is_horizontal,
    )


def write_tmy_epw(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    path: Path,
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    timezone_offset: float | None = None,
    irradiance_time_offset: float | Path = 0.0,
    legacy_beam_is_horizontal: bool = True,
    input_hourly_series: dict[MeteorologicalVariable, DataArray] | None = None,
    solar_time_includes_offset: bool = False,
) -> Path:
    """Write the assembled TMY to an EnergyPlus Weather (EPW) file."""
    return write_epw_file(
        path,
        statistics_by_variable=statistics_by_variable,
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        timezone_offset=timezone_offset,
        irradiance_time_offset=irradiance_time_offset,
        legacy_beam_is_horizontal=legacy_beam_is_horizontal,
        input_hourly_series=input_hourly_series,
        solar_time_includes_offset=solar_time_includes_offset,
    )


def write_tmy_csv(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    path: Path,
    *,
    rounding_places: int | None,
    timezone: ZoneInfo | None = None,
    time_offset_hours: float = 0.0,
    solar_altitude_radians: DataArray | None = None,
    angle_output_units: str = RADIANS,
) -> tuple[Path, Path]:
    """Write the TMY definition and its time series to two CSVs.

    ``path`` receives the TMY month-to-source-year definition. A companion file
    that shares the same name with a ``.series`` extension receives the
    assembled time series.

    Parameters
    ----------
    statistics_by_variable : dict
        TMY results keyed by meteorological variable.
    path : Path
        Destination path for the selection CSV.
    rounding_places : int or None
        Decimal places applied to series values.
    timezone : ZoneInfo or None, optional
        Unused. The series time column keeps the generated timestamps.
    time_offset_hours : float, optional
        Offset written in the ``Time Offset`` column as ``MM:SS.z``.
    solar_altitude_radians : DataArray or None, optional
        Solar position altitude in radians; appended last when given.
    angle_output_units : str, optional
        ``degrees`` or ``radians`` for solar altitude (``--aou``).

    Returns
    -------
    selection_path : Path
        Path of the written selection CSV.
    series_path : Path
        Path of the written series CSV.
    """
    series_path = path.with_name(f"{path.stem}.series{path.suffix}")
    write_tmy_selection_csv(statistics_by_variable, path)
    write_tmy_series_csv(
        statistics_by_variable,
        series_path,
        rounding_places=rounding_places,
        timezone=timezone,
        time_offset_hours=time_offset_hours,
        solar_altitude_radians=solar_altitude_radians,
        angle_output_units=angle_output_units,
    )
    return path, series_path
