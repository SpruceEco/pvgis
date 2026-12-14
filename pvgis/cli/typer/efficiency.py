import typer

from pvgis.cli.rich_help_panel_names import rich_help_panel_efficiency

typer_argument_conversion_efficiency = typer.Argument(
    help="Conversion efficiency in %",
    min=0,
    max=100,
    default_factory=None,
    show_default=False,
)
typer_option_system_efficiency = typer.Option(
    "--system-efficiency-factor",
    "-se",
    help=(
        "System efficiency factor (PV-only default 0.86; "
        "series|summary battery / multiple-surfaces-with-battery default "
        "0.76 — also scales Simplified production; lower battery default "
        "proxies charge-path losses)"
    ),
    show_default=True,
    rich_help_panel=rich_help_panel_efficiency,
    # rich_help_panel=rich_help_panel_series_irradiance,
    # default_factory=SYSTEM_EFFICIENCY_DEFAULT,
)
typer_option_efficiency = typer.Option(
    "--efficiency-factor",
    "-e",
    help="PV efficiency factor. [red]Overrides internal PV module efficiency algorithms![/red]",
    rich_help_panel=rich_help_panel_efficiency,
    # rich_help_panel=rich_help_panel_series_irradiance,
    # default_factory=EFFICIENCY_DEFAULT,
)
typer_option_pv_power_algorithm = typer.Option(
    "--power-model",
    "-pm",
    help="Algorithms for calculation of the PV power output of a photovoltaic system as a function of total irradiance and temperature",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    rich_help_panel=rich_help_panel_efficiency,
    # default_factory='King'
)
typer_option_module_temperature_algorithm = typer.Option(
    "--temperature-model",
    "-tm",
    help="Algorithms for calculation of the effect of temperature on the power output of a photovoltaic system as a function of temperature and optionally wind speed",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    rich_help_panel=rich_help_panel_efficiency,
    # default_factory='Faiman'
)
