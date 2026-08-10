"""Typical Meteorological Year (TMY) plotting options."""

from enum import Enum
from pathlib import Path

import typer

from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme
from pvgis.algorithms.tmy.weighting_scheme_model import (
    TypicalMeteorologicalMonthWeightingScheme,
    weighting_scheme_reference_aliases_display,
)
from pvgis.cli.rich_help_panel_names import (
    rich_help_panel_meteorology,
    rich_help_panel_plotting,
)


def _enum_option_values(enum_type: type[Enum], *, exclude: set[str] | None = None) -> list[str]:
    """Return display values for an enum, omitting sentinel members like ``all``."""
    excluded = exclude or {"all", "All"}
    return [member.value for member in enum_type if member.value not in excluded]


def _format_enum_choices(enum_type: type[Enum], *, exclude: set[str] | None = None) -> str:
    """Format enum members as a comma-separated list for CLI help text."""
    return ", ".join(_enum_option_values(enum_type, exclude=exclude))


_ISO_WEIGHTING_SCHEME_CHOICES = _format_enum_choices(
    TypicalMeteorologicalMonthWeightingScheme
)
_LEGACY_WEIGHTING_SCHEME_CHOICES = _format_enum_choices(PvgisLegacyWeightingScheme)
_LITERATURE_WEIGHTING_SCHEME_ALIASES = weighting_scheme_reference_aliases_display()

typer_option_weighting_scheme = typer.Option(
    "--weighting-scheme",
    help=(
        "TMY month-selection weighting scheme.\n"
        "ISO-15927-4-ECDF schemes: "
        f"{_ISO_WEIGHTING_SCHEME_CHOICES}.\n"
        "Literature aliases (name and bracket forms):\n"
        f"  {_LITERATURE_WEIGHTING_SCHEME_ALIASES}\n"
        "Examples: `Pusat2015`, `Lund1995Pissimanis1988`, `[50]`.\n"
        "Reference: Sun et al. (2020) "
        "https://www.sciencedirect.com/science/article/pii/S0960148120311009.\n"
        "PVGIS-legacy-sorted schemes: "
        f"{_LEGACY_WEIGHTING_SCHEME_CHOICES}."
    ),
    show_default=True,
    case_sensitive=False,
    rich_help_panel=rich_help_panel_meteorology,
)

typer_option_iso_weighting_scheme = typer.Option(
    "--weighting-scheme",
    help=(
        "TMY month-selection weighting scheme.\n"
        "ISO-15927-4-ECDF schemes: "
        f"{_ISO_WEIGHTING_SCHEME_CHOICES}.\n"
        "Literature aliases (name and bracket forms):\n"
        f"  {_LITERATURE_WEIGHTING_SCHEME_ALIASES}\n"
        "Examples: `Pusat2015`, `Lund1995Pissimanis1988`, `[50]`.\n"
        "Reference: Sun et al. (2020) "
        "https://www.sciencedirect.com/science/article/pii/S0960148120311009."
    ),
    show_default=True,
    case_sensitive=False,
    rich_help_panel=rich_help_panel_meteorology,
)

typer_option_finkelstein_schafer_method = typer.Option(
    "--finkelstein-schafer-method",
    help=(
        "Finkelstein-Schafer statistic method: "
        "'ISO-15927-4-ECDF' (default) or 'PVGIS-legacy-sorted' "
        "to match the legacy `C` implementation"
    ),
    case_sensitive=False,
    show_default=True,
    rich_help_panel=rich_help_panel_meteorology,
)

typer_option_plot_statistic = typer.Option(
    help=(
        "Write TMY and/or Finkelstein-Schafer statistic plots as PNG files "
        "to --plot-output-dir (e.g. tmy, ranked, all)"
    ),
    rich_help_panel=rich_help_panel_plotting,
)

typer_option_limit_x_axis_to_tmy_extent = typer.Option(
    help="Zoom the x-axis to the calendar span of the selected typical months",
    rich_help_panel=rich_help_panel_plotting,
)

typer_option_show_input_series = typer.Option(
    "--show-input-series/--no-input-series",
    help="Show the full input time series in grey behind typical months",
    rich_help_panel=rich_help_panel_plotting,
)

typer_option_show_legend = typer.Option(
    "--legend/--no-legend",
    help="Show the plot legend for the TMY chart",
    rich_help_panel=rich_help_panel_plotting,
)

typer_option_plot_output_dir = typer.Option(
    "--plot-output-dir",
    help="Directory where --plot-statistic PNG files are written",
    rich_help_panel=rich_help_panel_plotting,
)

TMY_PLOT_OUTPUT_DIR_DEFAULT = Path(".")
