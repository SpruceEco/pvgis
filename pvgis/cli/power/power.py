import typer

from pvgis.cli.deprecated import deprecated_alias, deprecated_command_kwargs
from pvgis.cli.messages import NOT_IMPLEMENTED_CLI
from pvgis.cli.power.average_photon_energy import average_photon_energy
from pvgis.cli.power.photovoltaic_surface import photovoltaic_power_output_series
from pvgis.cli.power.photovoltaic_multiple_surfaces import (
    photovoltaic_power_output_series_from_multiple_surfaces,
)
from pvgis.cli.power.efficiency import photovoltaic_efficiency_series
from pvgis.cli.power.introduction import photovoltaic_power_introduction
from pvgis.cli.power.photovoltaic_battery import battery
from pvgis.cli.power.photovoltaic_multiple_surfaces_battery import (
    multiple_surfaces_battery,
)
from pvgis.cli.power.spectral import spectral_photovoltaic_power_output_series
from pvgis.cli.rich_help_panel_names import (
    rich_help_panel_introduction,
    rich_help_panel_energy,
    rich_help_panel_energy_toolbox,
)
from pvgis.cli.typer.group import OrderCommands
from pvgis.constants import (
    PHOTOVOLTAIC_POWER_NAME,
    SYMBOL_BATTERY,
    SYMBOL_INTRODUCTION,
    SYMBOL_POWER,
    SYMBOL_SPECTRALLY_RESOLVED_IRRADIANCE,
)

app = typer.Typer(
    cls=OrderCommands,
    add_completion=False,
    add_help_option=True,
    rich_markup_mode="rich",
    help=":electric_plug: Estimate the photovoltaic power over a time series",
)

_SERIES_HELP = (
    f"Estimate {PHOTOVOLTAIC_POWER_NAME} from irradiance and meteorological data."
)
_SERIES_SURFACE_HELP = (
    f"{SYMBOL_POWER} Estimate {PHOTOVOLTAIC_POWER_NAME} for one surface."
)
_SERIES_MULTI_HELP = (
    f"{SYMBOL_POWER} Estimate {PHOTOVOLTAIC_POWER_NAME} for multiple surfaces "
    "(summed)"
)
_SERIES_SURFACE_BATTERY_HELP = (
    f"{SYMBOL_BATTERY} Estimate battery state-of-charge for one surface "
    f"([bold]surface-with-battery[/bold] or [bold]battery[/bold]; hourly "
    f"{PHOTOVOLTAIC_POWER_NAME} and consumption) "
    "[bold yellow]Prototype[/bold yellow]"
)
_SERIES_BATTERY_HELP = _SERIES_SURFACE_BATTERY_HELP
_SERIES_MULTI_BATTERY_HELP = (
    f"{SYMBOL_BATTERY} Estimate battery state-of-charge from multiple surfaces "
    f"(summed) [bold yellow]Prototype[/bold yellow]"
)

series_app = typer.Typer(
    cls=OrderCommands,
    add_completion=False,
    add_help_option=True,
    rich_markup_mode="rich",
    help=_SERIES_HELP,
    no_args_is_help=True,
)
series_app.command(
    name="surface",
    help=_SERIES_SURFACE_HELP,
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_energy,
)(photovoltaic_power_output_series)
series_app.command(
    name="surface-with-battery",
    help=_SERIES_SURFACE_BATTERY_HELP,
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_energy,
)(battery)
series_app.command(
    name="battery",
    help=_SERIES_BATTERY_HELP,
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_energy,
)(battery)
series_app.command(
    name="multiple-surfaces",
    help=_SERIES_MULTI_HELP,
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_energy,
)(photovoltaic_power_output_series_from_multiple_surfaces)
series_app.command(
    name="multiple-surfaces-with-battery",
    help=_SERIES_MULTI_BATTERY_HELP,
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_energy,
)(multiple_surfaces_battery)

app.command(
    name="introduction",
    help=f"{SYMBOL_INTRODUCTION} A short primer on photovoltaic power",
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_introduction,
)(photovoltaic_power_introduction)
app.add_typer(
    series_app,
    name="series",
    help=_SERIES_HELP,
    rich_help_panel=rich_help_panel_energy,
)
# Deprecated aliases — former public broadband names only.
app.command(
    **deprecated_command_kwargs(
        "broadband", _SERIES_SURFACE_HELP, successor="series surface"
    ),
    no_args_is_help=True,
)(deprecated_alias("broadband", "series surface")(photovoltaic_power_output_series))
app.command(
    **deprecated_command_kwargs(
        "broadband-multi",
        _SERIES_MULTI_HELP,
        successor="series multiple-surfaces",
    ),
    no_args_is_help=True,
)(
    deprecated_alias("broadband-multi", "series multiple-surfaces")(
        photovoltaic_power_output_series_from_multiple_surfaces
    )
)
app.command(
    name="spectral",
    help=(
        f"{SYMBOL_SPECTRALLY_RESOLVED_IRRADIANCE} Estimate photovoltaic "
        "power series from [bold]spectrally resolved irradiance[/bold], "
        f"ambient temperature and wind speed {NOT_IMPLEMENTED_CLI}"
    ),
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_energy,
)(spectral_photovoltaic_power_output_series)
app.command(
    name="efficiency",
    help="Calculate the efficiency of a photovoltaic system",
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_energy_toolbox,
)(photovoltaic_efficiency_series)
app.command(
    name="photon-energy",  # "ape",
    help=":electric_plug: Estimate the average photon energy (APE)",
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_energy_toolbox,
)(average_photon_energy)
