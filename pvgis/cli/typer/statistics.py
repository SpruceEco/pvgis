"""
Statistics related options
"""

import typer

from pvgis.cli.rich_help_panel_names import rich_help_panel_statistics

typer_option_statistics = typer.Option(
    help="Calculate and display summary statistics",
    rich_help_panel=rich_help_panel_statistics,
)
typer_option_groupby = typer.Option(
    help="Group statistics, ex. M or 3h. A number and date/time unit : (Y)ear, (S)eason, (M)onth, (D)ay, (W)eek, (h)our. See Xarray's group-by operations.",
    rich_help_panel=rich_help_panel_statistics,
)
typer_option_analysis = typer.Option(
    help="Analysis of energy. Ensures verbosity is high enough for reflectivity components (verbose ≥ 6).",
    rich_help_panel=rich_help_panel_statistics,
)
typer_option_nomenclature = typer.Option(
    help="Nomenclature",
    rich_help_panel=rich_help_panel_statistics,
)
