import typer
from pvgis.cli.irradiance.introduction import solar_irradiance_introduction
from pvgis.cli.irradiance.shortwave.shortwave import app as global_irradiance
from pvgis.cli.irradiance.direct.direct import app as direct_irradiance
from pvgis.cli.irradiance.diffuse.diffuse import app as diffuse_irradiance
from pvgis.cli.irradiance.ground_reflected import (
    get_ground_reflected_inclined_irradiance_series,
)
from pvgis.cli.irradiance.extraterrestrial import (
    get_extraterrestrial_normal_irradiance_series,
)
from pvgis.cli.irradiance.reflectivity import app as reflectivity_factor
from pvgis.cli.irradiance.limits import app as limits
from pvgis.cli.irradiance.kato_bands import print_kato_spectral_bands
from pvgis.cli.messages import NOT_COMPLETE_CLI
from pvgis.cli.rich_help_panel_names import (
    rich_help_panel_introduction,
    rich_help_panel_irradiance_series,
    rich_help_panel_toolbox,
)
from pvgis.cli.typer.group import OrderCommands
from pvgis.constants import (
    DIFFUSE_IRRADIANCE_TYPER_HELP,
    DIFFUSE_IRRADIANCE_TYPER_HELP_SHORT,
    DIRECT_IRRADIANCE_TYPER_HELP,
    DIRECT_IRRADIANCE_TYPER_HELP_SHORT,
    EXTRATERRESTRIAL_IRRADIANCE_TYPER_HELP,
    EXTRATERRESTRIAL_IRRADIANCE_TYPER_HELP_SHORT,
    GLOBAL_IRRADIANCE_TYPER_HELP,
    GLOBAL_IRRADIANCE_TYPER_HELP_SHORT,
    GROUND_REFLECTED_IRRADIANCE_TYPER_HELP,
    GROUND_REFLECTED_IRRADIANCE_TYPER_HELP_SHORT,
    SYMBOL_IRRADIANCE_LIMITS,
)

app = typer.Typer(
    cls=OrderCommands,
    add_completion=False,
    add_help_option=True,
    rich_markup_mode="rich",
    help=":sun_with_face: Calculate the solar irradiance incident on a solar surface",
)
app.command(
    name="introduction",
    help="A short primer on solar irradiance",
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_introduction,
)(solar_irradiance_introduction)
app.add_typer(
    global_irradiance,
    name="global",
    help=GLOBAL_IRRADIANCE_TYPER_HELP,
    short_help=GLOBAL_IRRADIANCE_TYPER_HELP_SHORT,
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_irradiance_series,
)
app.add_typer(
    direct_irradiance,
    name="direct",
    help=DIRECT_IRRADIANCE_TYPER_HELP,
    short_help=DIRECT_IRRADIANCE_TYPER_HELP_SHORT,
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_irradiance_series,
)
app.add_typer(
    diffuse_irradiance,
    name="diffuse",
    help=DIFFUSE_IRRADIANCE_TYPER_HELP,
    short_help=DIFFUSE_IRRADIANCE_TYPER_HELP_SHORT,
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_irradiance_series,
)
app.command(
    name="ground-reflected",
    help=GROUND_REFLECTED_IRRADIANCE_TYPER_HELP,
    short_help=GROUND_REFLECTED_IRRADIANCE_TYPER_HELP_SHORT,
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_irradiance_series,
)(get_ground_reflected_inclined_irradiance_series)
app.command(
    name="extraterrestrial",
    help=EXTRATERRESTRIAL_IRRADIANCE_TYPER_HELP,
    short_help=EXTRATERRESTRIAL_IRRADIANCE_TYPER_HELP_SHORT,
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_irradiance_series,
)(get_extraterrestrial_normal_irradiance_series)
app.add_typer(
    reflectivity_factor,
    name="reflectivity",
    help=f"⦟ Calculate the reflectivity effect factor for inclined irradiance components {NOT_COMPLETE_CLI}",
    short_help=f"⦟ Calculate the reflectivity effect factor {NOT_COMPLETE_CLI}",
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_toolbox,
)
app.add_typer(
    limits,
    name="limits",
    help=f"{SYMBOL_IRRADIANCE_LIMITS} Calculate physically possible irradiance limits",
    short_help=f"{SYMBOL_IRRADIANCE_LIMITS} Calculate physically possible irradiance limits",
    no_args_is_help=True,
    rich_help_panel=rich_help_panel_toolbox,
)
app.command(
    name="kato-bands",
    help=f"{SYMBOL_IRRADIANCE_LIMITS} Print limits and center wavelengths of KATO spectral bands",
    short_help=f"{SYMBOL_IRRADIANCE_LIMITS} Kato spectral bands limits and center wavelengths",
    no_args_is_help=False,
    rich_help_panel=rich_help_panel_toolbox,
)(print_kato_spectral_bands)
