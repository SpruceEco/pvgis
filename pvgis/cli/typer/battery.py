"""Typer options for the series/summary battery CLI commands.

Each ``typer_option_*`` is a :class:`typer.Option` placed in the
**Battery** rich help panel. Command signatures import these
symbols instead of inlining help text.
"""

from enum import Enum, StrEnum

import typer
from click import Context

from pvgis.algorithms.pvgis.battery.consumption import Consumption, read_consumption
from pvgis.api.power.models import (
    BatteryModel,
    BatteryType,
    PhotovoltaicModel,
)
from pvgis.cli.rich_help_panel_names import rich_help_panel_battery
from pvgis.constants import PHOTOVOLTAIC_POWER_NAME


def resource_group_name(ctx: Context) -> str:
    """Return ``power`` or ``energy`` from the CLI context chain.

    Groups such as ``series`` / ``summary`` sit between the resource
    group and the leaf command; walk parents until one of those is found.
    """
    current = ctx.parent
    while current is not None:
        name = ""
        info = getattr(current, "info", None)
        name = getattr(info, "name", "") or ""
        if not name:
            command = getattr(current, "command", None)
            name = getattr(command, "name", "") or ""
        if name in ("power", "energy"):
            return name
        current = getattr(current, "parent", None)
    return ""


def consumption_from_option(source: str | Consumption) -> Consumption:
    """Read ``--consumption`` (value, comma-separated values, or .json/.csv file)."""
    if not isinstance(source, str):
        return source
    try:
        return read_consumption(source)
    except (OSError, ValueError) as error:
        raise typer.BadParameter(str(error), param_hint="'--consumption'") from error


def _normalize_enum_token(token: str) -> str:
    """Casefold and treat ``_``, ``-``, and spaces as equivalent."""
    return token.casefold().replace("_", "-").replace(" ", "")


def parse_enum_in_any_case(enum_class: type[Enum]):
    """Build a Typer parser that matches enum values or names in any letter case.

    Accepts forms like ``fixed`` / ``Fixed`` / ``FIXED``, and for hyphenated
    values also ``horizontal_ns`` ↔ ``horizontal-ns``. Already-resolved enum
    members are returned unchanged.
    """

    def parse(value: str | Enum) -> Enum:
        if isinstance(value, enum_class):
            return value
        folded = _normalize_enum_token(str(value))
        for member in enum_class:
            if _normalize_enum_token(str(member.value)) == folded:
                return member
            if _normalize_enum_token(member.name) == folded:
                return member
        choices = ", ".join(repr(member.value) for member in enum_class)
        raise typer.BadParameter(f"{value!r} is not one of {choices}.")

    return parse


def enum_choices(enum_class: type[Enum]) -> str:
    """Help metavar listing the ``enum_class`` values, e.g. ``[Simple|Coupled-IV]``."""
    return "[" + "|".join(str(member.value) for member in enum_class) + "]"


typer_option_photovoltaic_model = typer.Option(
    "--photovoltaic-model",
    help=(
        f"{PHOTOVOLTAIC_POWER_NAME} model: PVGIS "
        f"({PHOTOVOLTAIC_POWER_NAME} series, default) or Simplified "
        f"(irradiance × system-efficiency × peak kWp). Tracking requires "
        "PVGIS (error with Simplified). Bifacial requires PVGIS "
        "(Simplified warns and ignores it). Ignored for battery-model "
        "Coupled-IV. Simplified needs global and direct horizontal "
        "irradiance together. Case-insensitive."
    ),
    parser=parse_enum_in_any_case(PhotovoltaicModel),
    metavar=enum_choices(PhotovoltaicModel),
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
