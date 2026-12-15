import typer

from pvgis.cli.rich_help_panel_names import rich_help_panel_output
from pvgis.constants import (
    PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE,
    VERBOSE_LEVEL_MULTI_MODULE_DEFAULT,
)


def callback_analysis_of_performance(
    ctx: typer.Context,
    verbose: int,
):
    """Raise verbosity when analysis or QR needs reflectivity / full components."""
    analysis = ctx.params.get("analysis")
    quick_response_code = ctx.params.get("quick_response_code")
    if quick_response_code:
        verbose = max(verbose, VERBOSE_LEVEL_MULTI_MODULE_DEFAULT)
    if analysis:
        verbose = max(verbose, PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE)
    return verbose


typer_option_verbose = typer.Option(
    "--verbose",
    "-v",
    help="Show details while executing commands",
    rich_help_panel=rich_help_panel_output,
    count=True,
    is_flag=False,
    show_default=True,
    callback=callback_analysis_of_performance,
)
typer_option_quiet = typer.Option(
    "--quiet",
    help="Do not print out the output",
    is_flag=True,
    show_default=True,
    rich_help_panel=rich_help_panel_output,
)
