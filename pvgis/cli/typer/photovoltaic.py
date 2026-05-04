"""
Generic input and output function parameters
"""

import typer
from pvgis.cli.rich_help_panel_names import rich_help_panel_efficiency


def parse_peak_power_list(value: str) -> list[float]:
    if isinstance(value, str):
        return [float(peak_power) for peak_power in value.split(",")]
    else:
        return value


def peak_power_list_callback(value: list[float]) -> list[float]:
    return [float(peak_power) for peak_power in value]


typer_option_photovoltaic_module_type = typer.Option(
    help="Photovoltaic module type",
    show_default=True,
    rich_help_panel=rich_help_panel_efficiency,
)
typer_argument_pv_technology = typer.Argument(
    help="Technology of the PV module: crystalline silicon cells, thin film modules made from CIS or CIGS, thin film modules made from Cadmium Telluride (CdTe), other/unknown",
    show_default=False,
    rich_help_panel=rich_help_panel_efficiency,
)
typer_option_photovoltaic_module_peak_power = typer.Option(
    help="The declared power in kilowatt-peak (kWp) the module can produce under standard test conditions (1000 W/m² of in-plane solar irradiance, at 25°C of module temperature.",
    show_default=True,
    rich_help_panel=rich_help_panel_efficiency,
)
typer_option_photovoltaic_module_peak_power_list = typer.Option(
    help="The declared power in kilowatt-peak (kWp) the module can produce under standard test conditions (1000 W/m² of in-plane solar irradiance, at 25°C of module temperature.",
    show_default=True,
    rich_help_panel=rich_help_panel_efficiency,
    parser=parse_peak_power_list,
    callback=peak_power_list_callback,
)
typer_option_photovoltaic_module_conversion_efficiency = typer.Option(
    help="The declared conversion efficiency (in percent)",
    show_default=False,
    rich_help_panel=rich_help_panel_efficiency,
)
typer_argument_mounting_type = typer.Argument(
    help="Type of mounting",  # in PVGIS : mountingplace
    # default_factory = 'free',  # see PVGIS for more!
    show_default=False,
    rich_help_panel=rich_help_panel_efficiency,
)
typer_argument_area = typer.Argument(
    help="The area of the modules in m²",
    min=0.001,
    show_default=False,
    rich_help_panel=rich_help_panel_efficiency,
)
typer_option_photovoltaic_module_model = typer.Option(
    "--photovoltaic-module",
    help="Technology and type of the photovoltaic module",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    # callback=_parse_model,  # This did not work!
    rich_help_panel=rich_help_panel_efficiency,
)
typer_option_module_height = typer.Option(
    help="The height of the module in meters. Only used for bifacial modules",
    show_default=True,
    rich_help_panel=rich_help_panel_efficiency,
)
typer_option_module_length = typer.Option(
    help="The length of the module in meters. Only used for bifacial modules",
    show_default=True,
    rich_help_panel=rich_help_panel_efficiency,
)
typer_option_bifacialy_factor = typer.Option(
    help="The bifaciality factor of the module",
    show_default=True,
    rich_help_panel=rich_help_panel_efficiency,
)
