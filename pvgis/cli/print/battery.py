"""Print helpers for off-grid Custom BatteryPower and performance summaries."""

from __future__ import annotations

import calendar

import numpy as np
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pvgis import BatteryPower
from pvgis.algorithms.pvgis.battery import (
    BatteryPerformance,
    battery_annual_summary,
    battery_charge_histogram_summary,
    battery_monthly_summary,
    battery_performance_from_power,
)
from pvgis.constants import (
    BATTERY_PERFORMANCE_COLUMN_NAME,
    CONSUMPTION_COLUMN_NAME,
    ENERGY_CAPACITY_COLUMN_NAME,
    ENERGY_LOST_COLUMN_NAME,
    ENERGY_MISSING_COLUMN_NAME,
    ENERGY_USED_COLUMN_NAME,
    FINGERPRINT_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_NAME,
    PRODUCED_ENERGY_COLUMN_NAME,
    STATE_OF_CHARGE_COLUMN_NAME,
    TITLE_KEY_NAME,
)
from pvgis.core.hashing import generate_hash


def _format_number(value: float) -> str:
    return f"{value:.2f}"


def battery_performance_summary(
    power: BatteryPower,
    timestamps=None,
) -> dict:
    """Annual battery performance scalars for QR / metadata export.

    Parameters
    ----------
    power : BatteryPower
        Full-length balance series.
    timestamps : array_like or None, optional
        Series timestamps for calendar-day tagging.

    Returns
    -------
    dict
        Compact annual summary matching the performance table quantities.
    """
    result: BatteryPerformance = battery_performance_from_power(
        power, timestamps=timestamps
    )
    summary = battery_annual_summary(result).row(0, named=True)
    return {
        "days": int(summary["days"]),
        "days_full_percentage": float(summary["days_full_percentage"]),
        "days_empty_percentage": float(summary["days_empty_percentage"]),
        "energy_lost_wh_per_full_day": float(summary["energy_lost_wh_per_full_day"]),
        "energy_missing_wh_per_empty_day": float(
            summary["energy_missing_wh_per_empty_day"]
        ),
        "energy_used_wh_per_day": float(summary["energy_used_wh_per_day"]),
        "energy_produced_wh_per_day": float(summary["energy_produced_wh_per_day"]),
        "energy_lost_percentage_of_production": float(
            summary["energy_lost_percentage_of_production"]
        ),
    }


def build_battery_components(
    power: BatteryPower,
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    photovoltaic_model: str,
    battery_model: str,
    battery_type: str,
    fingerprint: bool = False,
    timestamps=None,
) -> dict:
    """Build a components dictionary for QR / fingerprint / CSV metadata.

    Preserves photovoltaic verbose components already attached on
    ``power.components`` (from the pvgis / simplified PV path). When
    ``timestamps`` are provided, also attaches the annual battery
    performance summary used by the QR payload.

    Parameters
    ----------
    power : BatteryPower
        Balance series to expose as columns.
    longitude, latitude, elevation : float
        Site metadata stored on the components dict.
    photovoltaic_model, battery_model, battery_type : str
        Selected CLI / API mode labels.
    fingerprint : bool, optional
        If ``True``, add a hash of the components under the fingerprint
        column name.
    timestamps : array_like or None, optional
        Series timestamps for the battery performance summary.

    Returns
    -------
    dict
        Nested-friendly metadata and series arrays for print / export.
    """
    photovoltaic_components = dict(power.components or {})
    photovoltaic_title = photovoltaic_components.pop(TITLE_KEY_NAME, None)
    components: dict = {
        TITLE_KEY_NAME: "Battery balance",
        "longitude": longitude,
        "latitude": latitude,
        "elevation": elevation,
        "photovoltaic_model": photovoltaic_model,
        "battery_model": battery_model,
        "battery_type": battery_type,
        ENERGY_CAPACITY_COLUMN_NAME: float(power.energy_capacity_wh),
        STATE_OF_CHARGE_COLUMN_NAME: np.asarray(power.value, dtype=float),
        PRODUCED_ENERGY_COLUMN_NAME: np.asarray(power.produced_wh, dtype=float),
        CONSUMPTION_COLUMN_NAME: np.asarray(power.consumption_wh, dtype=float),
        ENERGY_USED_COLUMN_NAME: np.asarray(power.energy_used_wh, dtype=float),
        ENERGY_LOST_COLUMN_NAME: np.asarray(power.energy_lost_wh, dtype=float),
        ENERGY_MISSING_COLUMN_NAME: np.asarray(power.energy_missing_wh, dtype=float),
        "active": np.asarray(power.active),
        BATTERY_PERFORMANCE_COLUMN_NAME: battery_performance_summary(
            power, timestamps=timestamps
        ),
    }
    for key, value in photovoltaic_components.items():
        if key not in components:
            components[key] = value
    if photovoltaic_title:
        components["_photovoltaic_title"] = photovoltaic_title
    if fingerprint:
        components[FINGERPRINT_COLUMN_NAME] = generate_hash(
            {
                "value": np.asarray(power.value, dtype=float),
                PRODUCED_ENERGY_COLUMN_NAME: np.asarray(power.produced_wh, dtype=float),
                CONSUMPTION_COLUMN_NAME: np.asarray(power.consumption_wh, dtype=float),
                ENERGY_USED_COLUMN_NAME: np.asarray(power.energy_used_wh, dtype=float),
                ENERGY_LOST_COLUMN_NAME: np.asarray(power.energy_lost_wh, dtype=float),
                ENERGY_MISSING_COLUMN_NAME: np.asarray(
                    power.energy_missing_wh, dtype=float
                ),
                BATTERY_PERFORMANCE_COLUMN_NAME: components[
                    BATTERY_PERFORMANCE_COLUMN_NAME
                ],
            }
        )
    return components


def _battery_series_dictionary(power: BatteryPower, verbose: int) -> tuple[dict, bool]:
    """Battery columns first, then photovoltaic verbose components."""
    from pvgis.constants import (
        SURFACE_ORIENTATION_COLUMN_NAME,
        SURFACE_TILT_COLUMN_NAME,
    )

    # Photovoltaic components already use pvgis/simplified keys
    # (``PHOTOVOLTAIC_POWER_COLUMN_NAME``, title, …). Prefer that `power`
    # series; fall back to produced energy only if components omitted it.
    photovoltaic_components = dict(power.components or {})
    pv_title = photovoltaic_components.pop(
        "_photovoltaic_title",
        photovoltaic_components.pop(TITLE_KEY_NAME, None),
    )
    pv_power = photovoltaic_components.pop(
        PHOTOVOLTAIC_POWER_COLUMN_NAME,
        np.asarray(power.produced_wh, dtype=float),
    )

    dictionary: dict = {
        TITLE_KEY_NAME: "Off-grid battery",
        STATE_OF_CHARGE_COLUMN_NAME: np.asarray(power.value, dtype=float),
        PHOTOVOLTAIC_POWER_COLUMN_NAME: np.asarray(pv_power, dtype=float),
        CONSUMPTION_COLUMN_NAME: np.asarray(power.consumption_wh, dtype=float),
        ENERGY_USED_COLUMN_NAME: np.asarray(power.energy_used_wh, dtype=float),
        ENERGY_LOST_COLUMN_NAME: np.asarray(power.energy_lost_wh, dtype=float),
        ENERGY_MISSING_COLUMN_NAME: np.asarray(power.energy_missing_wh, dtype=float),
    }
    if verbose > 1:
        dictionary["active"] = np.asarray(power.active, dtype=int)

    battery_keys = set(dictionary)
    skip_metadata = {
        "longitude",
        "latitude",
        "elevation",
        "photovoltaic_model",
        "battery_model",
        "battery_type",
        ENERGY_CAPACITY_COLUMN_NAME,
        FINGERPRINT_COLUMN_NAME,
        "_photovoltaic_title",
        PRODUCED_ENERGY_COLUMN_NAME,
    }
    if verbose <= 1:
        skip_metadata.add("active")
    for key, value in photovoltaic_components.items():
        if key in battery_keys or key in skip_metadata:
            continue
        dictionary[key] = value

    if pv_title and verbose > 3:
        dictionary[TITLE_KEY_NAME] = f"Off-grid battery & {pv_title}"

    has_surface = (
        SURFACE_ORIENTATION_COLUMN_NAME in dictionary
        or SURFACE_TILT_COLUMN_NAME in dictionary
    )
    return dictionary, has_surface


def print_battery_series_table(
    power: BatteryPower,
    *,
    timestamps,
    longitude: float,
    latitude: float,
    elevation: float,
    rounding_places: int,
    index: bool = False,
    verbose: int = 1,
) -> None:
    """Print the hourly off-grid series in the shared coloured CLI table.

    Parameters
    ----------
    power : BatteryPower
        Full-length balance series.
    timestamps : array_like
        Time axis for the table rows.
    longitude, latitude, elevation : float
        Site header fields.
    rounding_places : int
        Digits after the decimal for numeric cells.
    index : bool, optional
        Whether to show a row index column.
    verbose : int, optional
        Verbosity forwarded to the shared irradiance table printer.
    """
    from pvgis.cli.print.irradiance import print_irradiance_table_2

    dictionary, has_surface = _battery_series_dictionary(power, verbose)
    title = dictionary.get(TITLE_KEY_NAME, "Battery balance")
    if isinstance(title, str) and "series" not in title.lower():
        table_title = f"{title} series [Wh]"
    else:
        table_title = f"{title} [Wh]"

    print_irradiance_table_2(
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        timestamps=timestamps,
        dictionary=dictionary,
        title=table_title,
        rounding_places=rounding_places,
        index=index,
        surface_orientation=has_surface,
        surface_tilt=has_surface,
        verbose=verbose,
    )


def print_battery_performance_tables(
    power: BatteryPower,
    timestamps=None,
) -> None:
    """Print annual / monthly Rich tables.

    Parameters
    ----------
    power : BatteryPower
        Full-length balance series.
    timestamps : array_like or None, optional
        Series timestamps for calendar-month tagging.
    """
    result: BatteryPerformance = battery_performance_from_power(
        power, timestamps=timestamps
    )
    console = Console()
    summary = battery_annual_summary(result).row(0, named=True)

    years_spanned = max(1, int(np.ceil(result.days / 365.0))) if result.days else 1
    month_title = (
        "Battery balance by calendar month"
        if years_spanned == 1
        else "Battery balance by calendar month, all years combined"
    )
    month_caption = (
        "Months follow the real calendar dates of counted days. "
        "Days with no production are skipped. "
        "A day can count as both full and empty. "
        f"{PHOTOVOLTAIC_POWER_NAME} is summed from the produced energy series. "
        "Energy kept is production that was stored or used; surplus dumped "
        "is production discarded when the battery was full. "
        "Averages are per counted day in the month."
    )
    if years_spanned > 1:
        month_caption = (
            f"Each row stacks the same calendar month across about {years_spanned} "
            f"years of counted days ({result.days} days in total). " + month_caption
        )

    annual = Table(
        box=box.SIMPLE_HEAD,
        header_style="bold magenta",
        row_styles=["none", "dim"],
        highlight=True,
    )
    annual.add_column("Quantity", style="magenta", no_wrap=True)
    annual.add_column("Value", justify="right", style="cyan")
    annual.add_row("Days counted", str(summary["days"]))
    annual.add_row(
        "Days with battery full",
        f"{_format_number(summary['days_full_percentage'])} %",
    )
    annual.add_row(
        "Average surplus dumped when full",
        f"{_format_number(summary['energy_lost_wh_per_full_day'])} Wh/day",
    )
    annual.add_row(
        "Days with battery empty",
        f"{_format_number(summary['days_empty_percentage'])} %",
    )
    annual.add_row(
        "Average energy missing when empty",
        f"{_format_number(summary['energy_missing_wh_per_empty_day'])} Wh/day",
    )
    annual.add_row(
        "Average energy kept",
        f"{_format_number(summary['energy_used_wh_per_day'])} Wh/day",
    )
    annual.add_row(
        f"Average {PHOTOVOLTAIC_POWER_NAME}",
        f"{_format_number(summary['energy_produced_wh_per_day'])} Wh/day",
    )
    annual.add_row(
        "Share of production dumped",
        f"{_format_number(summary['energy_lost_percentage_of_production'])} %",
    )
    console.print(
        Panel(
            annual,
            title="Battery balance",
            expand=False,
            border_style="dim",
        )
    )

    monthly = Table(
        caption=month_caption,
        caption_style="dim",
        box=box.SIMPLE_HEAD,
        header_style="bold magenta",
        row_styles=["none", "dim"],
        highlight=True,
    )
    monthly.add_column("Month", style="magenta", no_wrap=True)
    monthly.add_column("Days counted", justify="right", style="cyan")
    monthly.add_column("Days full", justify="right", style="cyan")
    monthly.add_column("Days full %", justify="right", style="cyan")
    monthly.add_column("Days empty", justify="right", style="cyan")
    monthly.add_column("Days empty %", justify="right", style="cyan")
    monthly.add_column(PHOTOVOLTAIC_POWER_NAME, justify="right", style="cyan")
    monthly.add_column("Energy kept", justify="right", style="cyan")
    monthly.add_column("Surplus dumped", justify="right", style="cyan")
    for row in battery_monthly_summary(result).iter_rows(named=True):
        monthly.add_row(
            calendar.month_name[row["month"]],
            str(row["days"]),
            str(row["days_full"]),
            f"{_format_number(row['days_full_percentage'])} %",
            str(row["days_empty"]),
            f"{_format_number(row['days_empty_percentage'])} %",
            f"{_format_number(row['energy_produced_wh_per_day'])} Wh/day",
            f"{_format_number(row['energy_used_wh_per_day'])} Wh/day",
            f"{_format_number(row['energy_lost_wh_per_day'])} Wh/day",
        )
    console.print(
        Panel(
            monthly,
            title=month_title,
            expand=False,
            border_style="dim",
        )
    )


def print_battery_charge_state_frequency(
    power: BatteryPower,
    timestamps=None,
) -> None:
    """Print the charge-state frequency uniplot (hours per SOC band).

    Parameters
    ----------
    power : BatteryPower
        Full-length balance series.
    timestamps : array_like or None, optional
        Series timestamps used when deriving the performance histogram.
    """
    from uniplot import plot_to_string

    result: BatteryPerformance = battery_performance_from_power(
        power, timestamps=timestamps
    )
    # Frequency = hours spent in each SOC band (samples × series Δt).
    # Keep this plot colourless: ANSI from uniplot + Rich console.print
    # breaks the frame layout.
    histogram = battery_charge_histogram_summary(result)
    counts = histogram["hours"].to_list()
    edges: list[float] = []
    heights: list[float] = []
    for lower, upper, count in histogram.iter_rows():
        edges.extend([lower, upper])
        heights.extend([count, count])
    plot_limits: dict[str, float] = {"y_min": 0}
    if max(counts, default=0.0) == 0.0:
        plot_limits["y_max"] = 1
    Console().print(
        plot_to_string(
            ys=heights,
            xs=edges,
            lines=True,
            color=False,
            title="Charge state frequency",
            x_unit="%",
            y_unit="h",
            x_min=0,
            x_max=100,
            width=60,
            height=12,
            **plot_limits,
        ),
        markup=False,
    )
