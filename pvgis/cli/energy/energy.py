import typer

from pvgis.cli.deprecated import deprecated_alias, deprecated_command_kwargs
from pvgis.cli.energy.photovoltaic import (
    photovoltaic_power_output_series,
    photovoltaic_power_output_series_from_multiple_surfaces,
)
from pvgis.cli.energy.introduction import photovoltaic_performance_introduction
from pvgis.cli.energy.photovoltaic_battery import battery
from pvgis.cli.energy.photovoltaic_multiple_surfaces_battery import (
    multiple_surfaces_battery,
)
from pvgis.cli.energy.spectral import spectral_photovoltaic_performance_analysis
from pvgis.cli.energy.spectral_effect import spectral_factor
from pvgis.cli.rich_help_panel_names import (
    rich_help_panel_introduction,
    rich_help_panel_energy,
    rich_help_panel_spectral_factor,
)
from pvgis.cli.typer.group import OrderCommands
from pvgis.constants import (
    SYMBOL_BATTERY,
    SYMBOL_ENERGY,
    SYMBOL_INTRODUCTION,
    SYMBOL_SPECTRALLY_RESOLVED_IRRADIANCE,
)
from pvgis.cli.messages import NOT_IMPLEMENTED_CLI

app = typer.Typer(
    cls=OrderCommands,
    add_completion=False,
    add_help_option=True,
    rich_markup_mode="rich",
    help=":electric_plug: Analyse aggregated photovoltaic energy over a time series",
)

_SUMMARY_HELP = "Analyse photovoltaic energy from irradiance and meteorological data."
_SUMMARY_SURFACE_HELP = f"{SYMBOL_ENERGY} Analyse photovoltaic energy for one surface."
_SUMMARY_MULTI_HELP = (
    f"{SYMBOL_ENERGY} Analyse photovoltaic energy for multiple surfaces (summed)"
)
_SUMMARY_SURFACE_BATTERY_HELP = (
    f"{SYMBOL_BATTERY} Analyse photovoltaic energy for one surface with a "
    "battery ([bold]surface-with-battery[/bold] or [bold]battery[/bold]) "
    "[bold yellow]Prototype[/bold yellow]"
)
_SUMMARY_BATTERY_HELP = _SUMMARY_SURFACE_BATTERY_HELP
_SUMMARY_MULTI_BATTERY_HELP = (
    f"{SYMBOL_BATTERY} Analyse photovoltaic energy for multiple surfaces "
    "with a battery (summed) [bold yellow]Prototype[/bold yellow]"
)

summary_app = typer.Typer(
    cls=OrderCommands,
    add_completion=False,
    add_help_option=True,
    rich_markup_mode="rich",
    help=_SUMMARY_HELP,
    no_args_is_help=True,
)
summary_app.command(
    name="surface",
    help=_SUMMARY_SURFACE_HELP,
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_energy,
)(photovoltaic_power_output_series)
summary_app.command(
    name="surface-with-battery",
    help=_SUMMARY_SURFACE_BATTERY_HELP,
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_energy,
)(battery)
summary_app.command(
    name="battery",
    help=_SUMMARY_BATTERY_HELP,
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_energy,
)(battery)
summary_app.command(
    name="multiple-surfaces",
    help=_SUMMARY_MULTI_HELP,
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_energy,
)(photovoltaic_power_output_series_from_multiple_surfaces)
summary_app.command(
    name="multiple-surfaces-with-battery",
    help=_SUMMARY_MULTI_BATTERY_HELP,
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_energy,
)(multiple_surfaces_battery)

app.command(
    name="introduction",
    help=f"{SYMBOL_INTRODUCTION} A short primer on photovoltaic energy",
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_introduction,
)(photovoltaic_performance_introduction)
app.add_typer(
    summary_app,
    name="summary",
    help=_SUMMARY_HELP,
    rich_help_panel=rich_help_panel_energy,
)
# Deprecated aliases — former public broadband names only.
app.command(
    **deprecated_command_kwargs(
        "broadband", _SUMMARY_SURFACE_HELP, successor="summary surface"
    ),
    no_args_is_help=True,
)(deprecated_alias("broadband", "summary surface")(photovoltaic_power_output_series))
app.command(
    **deprecated_command_kwargs(
        "broadband-multi",
        _SUMMARY_MULTI_HELP,
        successor="summary multiple-surfaces",
    ),
    no_args_is_help=True,
)(
    deprecated_alias("broadband-multi", "summary multiple-surfaces")(
        photovoltaic_power_output_series_from_multiple_surfaces
    )
)
app.command(
    name="spectral",
    help=(
        f"{SYMBOL_SPECTRALLY_RESOLVED_IRRADIANCE} Analyse aggregated "
        "photovoltaic energy from [bold]spectrally resolved irradiance[/bold], "
        f"ambient temperature and wind speed {NOT_IMPLEMENTED_CLI}"
    ),
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_energy,
)(spectral_photovoltaic_performance_analysis)
app.command(
    name="spectral-factor",
    help="Estimate the spectral factor",
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_spectral_factor,
)(spectral_factor)
