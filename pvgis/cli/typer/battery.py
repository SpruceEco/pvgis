"""Typer options for the off-grid power / performance commands.

Each ``typer_option_*`` is a :class:`typer.Option` placed in the
**Off-grid options** rich help panel. Command signatures import these
symbols instead of inlining help text.
"""

from enum import StrEnum

import typer

from pvgis.algorithms.pvgis.battery.consumption import Consumption, read_consumption
from pvgis.api.power.models import (
    BatteryModel,
    BatteryType,
    PhotovoltaicModel,
)
from pvgis.cli.rich_help_panel_names import rich_help_panel_battery
from pvgis.constants import PERFORMANCE_RATIO, PHOTOVOLTAIC_POWER_NAME


def consumption_from_option(source: str | Consumption) -> Consumption:
    """Read ``--consumption`` (value, comma-separated values, or .json/.csv file)."""
    if not isinstance(source, str):
        return source
    try:
        return read_consumption(source)
    except (OSError, ValueError) as error:
        raise typer.BadParameter(str(error), param_hint="'--consumption'") from error


def parse_enum_in_any_case(enum_class: type[StrEnum]):
    """Build a Typer parser that matches ``enum_class`` values in any letter case.

    Typer's own ``case_sensitive=False`` lists the choices lowercased in the
    help; this parser keeps the values as the enum defines them.
    """

    def parse(value: str | StrEnum) -> StrEnum:
        folded = str(value).casefold()
        for member in enum_class:
            if member.value.casefold() == folded:
                return member
        choices = ", ".join(repr(member.value) for member in enum_class)
        raise typer.BadParameter(f"{value!r} is not one of {choices}.")

    return parse


def enum_choices(enum_class: type[StrEnum]) -> str:
    """Help metavar listing the ``enum_class`` values, e.g. ``[Simple|Coupled-IV]``."""
    return "[" + "|".join(member.value for member in enum_class) + "]"


typer_option_photovoltaic_model = typer.Option(
    "--photovoltaic-model",
    help=(
        f"{PHOTOVOLTAIC_POWER_NAME} model: Simplified "
        f"(irradiance × performance-ratio × peak kWp) or PVGIS "
        f"({PHOTOVOLTAIC_POWER_NAME} series). Ignored for "
        "battery-model Coupled-IV. Simplified needs global and direct "
        "horizontal irradiance together. Case-insensitive."
    ),
    parser=parse_enum_in_any_case(PhotovoltaicModel),
    metavar=enum_choices(PhotovoltaicModel),
    rich_help_panel=rich_help_panel_battery,
)
typer_option_performance_ratio = typer.Option(
    "--performance-ratio",
    help=(
        "Constant performance ratio for --photovoltaic-model "
        f"Simplified (default {PERFORMANCE_RATIO}). Unused by "
        "--photovoltaic-model PVGIS."
    ),
    rich_help_panel=rich_help_panel_battery,
)
typer_option_battery_model = typer.Option(
    "--battery-model",
    help=(
        "Battery SOC model: Simple (Wh balance), Maximum-Power-Point "
        "(battery V(I) Newton), or Coupled-IV (PV I(V) + battery V(I)). "
        "Case-insensitive."
    ),
    parser=parse_enum_in_any_case(BatteryModel),
    metavar=enum_choices(BatteryModel),
    rich_help_panel=rich_help_panel_battery,
)
typer_option_battery_type = typer.Option(
    "--battery-type",
    help=(
        "Built-in battery chemistry / voltage table "
        "(e.g. LI-ION-12V). Used when no custom charge matrix is passed. "
        "Case-insensitive."
    ),
    parser=parse_enum_in_any_case(BatteryType),
    metavar=enum_choices(BatteryType),
    rich_help_panel=rich_help_panel_battery,
)
typer_option_consumption_alignment = typer.Option(
    "--consumption-alignment",
    help=(
        "Built-in load profile alignment: timezone (local civil hours "
        "via timestamps / timezonefinder) or longitude (legacy "
        "trunc(longitude/15) roll)."
    ),
    rich_help_panel=rich_help_panel_battery,
)
typer_option_battery_size = typer.Option(
    "--battery-size",
    help="Battery capacity in Wh.",
    rich_help_panel=rich_help_panel_battery,
)
typer_option_battery_cutoff = typer.Option(
    "--battery-cutoff",
    help="Discharge cutoff in percent of battery capacity.",
    rich_help_panel=rich_help_panel_battery,
)
typer_option_consumption = typer.Option(
    "--consumption",
    help=(
        "Electricity consumption in Wh: a value, comma-separated values, "
        "or a .json / .csv file. Values are read by their count: 1 = Wh "
        "per day, 24 = Wh per local hour of a typical day, 365 or 366 = Wh "
        "per day of a typical year, 8760 or 8784 = Wh per local hour of a "
        'typical year. JSON {"timestamps": [...], "values": [...], '
        '"timezone": "UTC", "units": "Wh"} or CSV with the columns '
        "timestamps,values,timezone,units holds daily (midnight) or hourly "
        "energy that cover the period, or span one year reused as a typical "
        "year. timezone is an IANA name (default UTC); units is Wh "
        "(default) or kWh. 29 February reuses 28 February when missing. "
        "Example files: bdew_h0.json, bdew_h0.csv (BDEW H0 household)."
    ),
    rich_help_panel=rich_help_panel_battery,
)
