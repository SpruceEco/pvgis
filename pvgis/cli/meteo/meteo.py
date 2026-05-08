import typer
from rich import print
from typing import Annotated
from pvgis.cli.typer.verbosity import typer_option_verbose
from pvgis.cli.typer.group import OrderCommands
from pvgis.constants import VERBOSE_LEVEL_DEFAULT, SYMBOL_INTRODUCTION
from pvgis.cli.meteo.introduction import introduction
from pvgis.cli.meteo.tmy import tmy
from pvgis.cli.meteo.tmy import tmy_weighting
from pvgis.cli.rich_help_panel_names import rich_help_panel_introduction
from pvgis.cli.rich_help_panel_names import rich_help_panel_meteorology
from pvgis.cli.messages import NOT_COMPLETE_CLI
from pvgis.cli.meteo.degree_days import degree_days


app = typer.Typer(
    cls=OrderCommands,
    add_completion=True,
    add_help_option=True,
    rich_markup_mode="rich",
    help=f":sun_behind_rain_cloud: Typical Meteorological Year",
)


@app.callback()
def main(
    ctx: typer.Context,
    verbose: Annotated[int, typer_option_verbose] = VERBOSE_LEVEL_DEFAULT,
    debug: Annotated[bool, typer.Option("--debug", help="Enable debug mode")] = False,
):
    """
    Typical Meteorological Year
    """
    # if verbose > 2:
    #     print(f"Executing command: {ctx.invoked_subcommand}")
    if verbose > 0:
        print("Will output verbosely")
        # state["verbose"] = True

    app.debug_mode = debug


app.command(
    name="introduction",
    help=f"{SYMBOL_INTRODUCTION} A short primer on the meteorological tools in PVGIS",
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_introduction,
)(introduction)
app.command(
    "tmy",
    help=f":sun_behind_rain_cloud: Typical Meteorological Year",
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_meteorology,
)(tmy)
app.command(
    "weighting",
    help=f":sun_behind_rain_cloud: Weighting schemes for Typical Meteorological Year {NOT_COMPLETE_CLI}",
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_meteorology,
)(tmy_weighting)
app.command(
    "degree-days",
    help=f":sun_behind_rain_cloud: Degree days",
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_meteorology,
)(degree_days)
