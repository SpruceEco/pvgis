"""
Solar position and solar surface position parameters
"""

from math import radians

from typing import List

import typer

from pvgis import SurfaceOrientation, SurfaceTilt
from pvgis.api.position.models import SolarPositionParameter
from pvgis.api.utilities.conversions import convert_to_radians
from pvgis.cli.rich_help_panel_names import (
    rich_help_panel_earth_orbit,
    rich_help_panel_solar_position,
    rich_help_panel_surface_geometry,
)
from pvgis.constants import (
    SOLAR_CONSTANT_MINIMUM,
    SOLAR_DECLINATION_MAXIMUM,
    SOLAR_DECLINATION_MINIMUM,
    SURFACE_ORIENTATION_DEFAULT,
    SURFACE_ORIENTATION_MAXIMUM,
    SURFACE_ORIENTATION_MINIMUM,
    SURFACE_TILT_MAXIMUM,
    SURFACE_TILT_MINIMUM,
    RADIANS,
)


def solar_position_parameter_callback(
    ctx: typer.Context,
    position_parameter: List[SolarPositionParameter],
) -> List[SolarPositionParameter]:
    """Select specific solar position parameters if uniplot is aked.

    Notes
    -----
    The context is updated as expected. The CLI interface, however, does not
    return the expected output. Need to use in the CLI function body the
    ctx.params.get('position_parameter') in order to make use of the updated
    parameter!

    """
    if ctx.params.get("uniplot") and ctx.command.name == "series":
        from pvgis.log import logger

        logger.warning(
            f"Attention ! You asked for a uniplot along with {ctx.command.name} and I think its less consfusing to only plot the incidence along with the altitude and azimuth angles!",
            alt=f"Attention ! You asked for a uniplot along with [code]{ctx.command.name}[/code] and I think its less consfusing to only plot the [bold]incidence[/bold] along with the [bold]altitude[bold] and [bold]azimuth[bold] angles!",
        )
        # from rich import print

        # print(
        #     f"Attention ! You asked for a uniplot along with [code]{ctx.command.name}[/code] and I think its less consfusing to only plot the [bold]incidence[/bold] along with the [bold]altitude[bold] and [bold]azimuth[bold] angles!",
        # )
        position_parameters = [
            SolarPositionParameter.altitude,
            SolarPositionParameter.azimuth,
            SolarPositionParameter.incidence,
        ]
        if ctx.params.get("horizon_profile") is not None:
            position_parameters.append(SolarPositionParameter.visible)

        return position_parameters

    return position_parameter


typer_option_solar_position_parameter = typer.Option(
    "--solar-position-parameter",
    "--position-parameter",
    help="Solar position parameter to calculate",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    callback=solar_position_parameter_callback,  # Works but does not return correctly in the inreface!
    rich_help_panel=rich_help_panel_solar_position,
)
typer_option_solar_declination_model = typer.Option(
    "--solar-declination-model",
    "--declination-model",
    help="Model to calculate the solar declination angle",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    # callback=_parse_model,  # This did not work!
    rich_help_panel=rich_help_panel_solar_position,
)
typer_argument_solar_declination = typer.Argument(
    help="Solar declination angle",
    min=SOLAR_DECLINATION_MINIMUM,
    max=SOLAR_DECLINATION_MAXIMUM,
    callback=convert_to_radians,
    show_default=False,
)
typer_option_solar_declination = typer.Option(
    help="Solar declination angle",
    min=SOLAR_DECLINATION_MINIMUM,
    max=SOLAR_DECLINATION_MAXIMUM,
    callback=convert_to_radians,
)
solar_constant_typer_help = "Top-of-Atmosphere mean solar electromagnetic radiation (W/m-2) 1 au (astronomical unit) away from the Sun."  #  (~1360.8 W/m2)
typer_argument_solar_constant = typer.Argument(
    help=solar_constant_typer_help,
    min=SOLAR_CONSTANT_MINIMUM,
    rich_help_panel=rich_help_panel_earth_orbit,
    # default_factory = SOLAR_CONSTANT,
    show_default=False,
)
typer_option_solar_constant = typer.Option(
    help=solar_constant_typer_help,
    min=SOLAR_CONSTANT_MINIMUM,
    rich_help_panel=rich_help_panel_earth_orbit,
    # default_factory = SOLAR_CONSTANT,
)
typer_option_solar_position_model = typer.Option(
    "--solar-position-model",
    "--position-model",
    "--positioning-model",
    help="Model to calculate solar position",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    # callback=_parse_model,  # This did not work!
    rich_help_panel=rich_help_panel_solar_position,
)
typer_option_sun_horizon_position = typer.Option(
    "--sun-horizon-position",
    "--sun-horizon",
    help="Specify the solar position relative to the horizon: all positions, above, low angle, or below.",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    # callback=_parse_model, ?
    rich_help_panel=rich_help_panel_solar_position,
)
typer_argument_solar_altitude = typer.Argument(
    help="Solar altitude",
    rich_help_panel=rich_help_panel_solar_position,
    show_default=False,
)
typer_argument_solar_altitude_series = typer.Argument(
    help="Solar altitude series",
    rich_help_panel=rich_help_panel_solar_position,
    show_default=False,
)
typer_argument_refracted_solar_altitude = typer.Argument(
    help="Refracted solar altitude",
    rich_help_panel=rich_help_panel_solar_position,
)
typer_argument_refracted_solar_altitude_series = typer.Argument(
    help="Refracted solar altitude",
    rich_help_panel=rich_help_panel_solar_position,
)
typer_option_solar_incidence_model = typer.Option(
    "--solar-incidence-model",
    "--incidence-model",
    help="Method to calculate the solar incidence angle",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    rich_help_panel=rich_help_panel_solar_position,
)
typer_option_sun_to_surface_plane_incidence_angle = typer.Option(
    "--sun-vector-to-surface-plane/--sun-vector-to-surface-normal",
    "--sun-to-plane/--sun-to-normal",
    help="Incidence angle between Sun-Vector and Surface- Normal or Plane",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    rich_help_panel=rich_help_panel_solar_position,
)
typer_argument_solar_incidence = typer.Argument(
    help="Solar incidence",
    rich_help_panel=rich_help_panel_solar_position,
    show_default=False,
)
typer_argument_solar_incidence_series = typer.Argument(
    help="Solar incidence series",
    rich_help_panel=rich_help_panel_solar_position,
    show_default=False,
)
typer_option_zero_negative_solar_incidence_angle = typer.Option(
    "--zero-negative-solar-incidence-angle/--do-not-zero-negative-solar-incidence-angle",
    "--zero-negative-incidence-angle/--do-not-zero-negative-incidence-angle",
    "--zero-negative-incidence/--do-not-zero-negative-incidence",
    help="Set negative solar incidence angles to zero",
    show_default=True,
    show_choices=True,
    case_sensitive=False,
    rich_help_panel=rich_help_panel_solar_position,
)


def surface_orientation_callback(
    ctx: typer.Context,
    surface_orientation: float,
) -> SurfaceOrientation:
    """Convert surface orientation from degrees to radians for CLI processing.

    This callback function processes surface orientation input from the CLI,
    converting the user-provided angle in degrees to radians for internal
    calculations. It handles resilient parsing mode to avoid errors during
    CLI help generation.

    Parameters
    ----------
    ctx : typer.Context
        Typer context object containing CLI state and parameters
    surface_orientation : float
        Surface orientation angle in degrees (0-360°)

    Returns
    -------
    float
        Surface orientation angle converted to radians

    Notes
    -----
    - Input angle is expected to be in degrees (0-360° range)
    - Output angle is in radians for internal calculations
    - Returns early if resilient parsing is enabled to avoid errors
    - This callback is used by Typer CLI options for surface orientation

    Examples
    --------
    >>> ctx = typer.Context()
    >>> ctx.resilient_parsing = False
    >>> surface_orientation_callback(ctx, 180.0)
    3.141592653589793
    >>> surface_orientation_callback(ctx, 90.0)
    1.5707963267948966
    """
    if ctx.resilient_parsing:
        return

    surface_orientation = SurfaceOrientation(
        value=radians(surface_orientation), unit=RADIANS
    )

    return surface_orientation


# Note, in PVGIS <= 5.x : '0=south, 90=west, -90=east' ? ----------------------------
surface_orientation_typer_help = "Solar surface orientation angle. [yellow]Due north is 0 degrees.[/yellow]"  # also known as : azimuth, in PVGIS : aspect
rear_side_surface_orientation_typer_help = "Enter the front-side solar surface orientation angle. [yellow]Due north is 0 degrees.[/yellow] The rear-side orientation is calculated internally as the Front-side Orientation + π"  # also known as : azimuth, in PVGIS : aspect
typer_argument_surface_orientation = typer.Argument(
    help=surface_orientation_typer_help,
    min=SURFACE_ORIENTATION_MINIMUM,
    max=SURFACE_ORIENTATION_MAXIMUM,
    is_eager=True,
    callback=surface_orientation_callback,
    rich_help_panel=rich_help_panel_surface_geometry,
    show_default=False,
)

typer_option_surface_orientation = typer.Option(
    "--surface-orientation",
    "--panel-orientation",
    help=surface_orientation_typer_help,
    min=SURFACE_ORIENTATION_MINIMUM,
    max=SURFACE_ORIENTATION_MAXIMUM,
    is_eager=True,
    callback=surface_orientation_callback,
    rich_help_panel=rich_help_panel_surface_geometry,
)
typer_option_random_surface_orientation = typer.Option(
    "--random-surface-orientation",
    "--random-panel-orientation",
    help="Random solar surface orientation angle. [yellow]Due north is 0 degrees.[/yellow]",
    # min=SURFACE_ORIENTATION_MINIMUM,
    # max=SURFACE_ORIENTATION_MAXIMUM,
    # callback=random_surface_orientation,
    rich_help_panel=rich_help_panel_surface_geometry,
    # default_factory = SURFACE_ORIENTATION_DEFAULT,
)


def surface_tilt_callback(
    ctx: typer.Context,
    surface_tilt: float,
) -> SurfaceTilt:
    """Convert surface tilt from degrees to radians and create SurfaceTilt object.

    This callback function processes surface tilt input from the CLI,
    converting the user-provided angle in degrees to radians and creating
    a SurfaceTilt object with the appropriate unit. It handles resilient
    parsing mode to avoid errors during CLI help generation.

    Parameters
    ----------
    ctx : typer.Context
        Typer context object containing CLI state and parameters
    surface_tilt : float
        Surface tilt angle in degrees (0-90°)

    Returns
    -------
    SurfaceTilt
        SurfaceTilt object with the angle converted to radians and unit set to RADIANS

    Notes
    -----
    - Input angle is expected to be in degrees (0-90° range)
    - Output is a SurfaceTilt object with radians unit
    - Returns early if resilient parsing is enabled to avoid errors
    - This callback is used by Typer CLI options for surface tilt

    Examples
    --------
    >>> ctx = typer.Context()
    >>> ctx.resilient_parsing = False
    >>> result = surface_tilt_callback(ctx, 30.0)
    >>> print(f"Tilt value: {result.value:.2f} rad, Unit: {result.unit}")
    Tilt value: 0.52 rad, Unit: radians
    """
    if ctx.resilient_parsing:
        return

    surface_tilt = SurfaceTilt(value=radians(surface_tilt), unit=RADIANS)

    return surface_tilt


def rear_side_surface_tilt_callback(
    ctx: typer.Context,
    # param: typer.CallbackParam,
    surface_tilt: float,
) -> float:
    """Set the default surface tilt equal to the latitude

    Notes
    -----
    Redesign Me ?

    """
    if ctx.resilient_parsing:
        return

    if surface_tilt is None:
        surface_tilt = ctx.params.get("latitude")
        from rich import print

        print(
            "[yellow]* No rear-side surface tilt defined, matched to the supplementary of the input latitude as a rule of thumb[/yellow]!"
        )
    else:
        from math import radians

        surface_tilt = radians(surface_tilt)

    from math import pi

    return pi - surface_tilt  # rear-side, the complementary angle


surface_tilt_typer_help = (
    "Solar surface tilt angle from the horizontal plane"  # in PVGIS : slope
)
rear_side_surface_tilt_typer_help = "Enter the front-side tilt angle of a solar surface from the horizontal plane. The rear-side tilt angle is calculated internally as `π - Front-side Τilt`."
typer_argument_surface_tilt = typer.Argument(
    help=surface_tilt_typer_help,
    min=SURFACE_TILT_MINIMUM,
    max=SURFACE_TILT_MAXIMUM,
    is_eager=True,
    callback=surface_tilt_callback,
    rich_help_panel=rich_help_panel_surface_geometry,
    show_default=False,
)
typer_argument_rear_side_surface_tilt = typer.Argument(
    help=rear_side_surface_tilt_typer_help,
    min=SURFACE_TILT_MINIMUM,
    max=SURFACE_TILT_MAXIMUM,
    is_eager=True,
    callback=rear_side_surface_tilt_callback,
    rich_help_panel=rich_help_panel_surface_geometry,
    # default_factory = SURFACE_TILT_DEFAULT,
    show_default=False,
)
typer_option_surface_tilt = typer.Option(
    "--surface-tilt",
    "--panel-tilt",
    help=surface_tilt_typer_help,
    min=SURFACE_TILT_MINIMUM,
    max=SURFACE_TILT_MAXIMUM,
    is_eager=True,
    callback=surface_tilt_callback,
    rich_help_panel=rich_help_panel_surface_geometry,
    # default_factory = SURFACE_TILT_DEFAULT,
)
typer_option_random_surface_tilt = typer.Option(
    "--random-surface-tilt",
    "--random-panel-tilt",
    help="Random solar surface tilt angle",
    # min=SURFACE_TILT_MINIMUM,
    # max=SURFACE_TILT_MAXIMUM,
    # callback=random_surface_tilt,
    is_eager=True,
    rich_help_panel=rich_help_panel_surface_geometry,
    # default_factory = SURFACE_TILT_DEFAULT,
)
# Prefer ``typer_option_optimise`` in ``pvgis.cli.typer.mounting`` (single
# ``--optimise Tilt|Orientation|Orientation & Tilt``). These boolean flags
# remain for the legacy ``energy_`` CLI only.
typer_option_optimise_surface_tilt = typer.Option(
    "--optimise-surface-tilt/--no-optimise-surface-tilt",
    "--optimise-panel-tilt/--no-optimise-panel-tilt",
    help="Optimise inclination for a fixed PV system",  # in PVGIS : optimalinclination
    rich_help_panel=rich_help_panel_surface_geometry,
)
typer_option_optimise_surface_geometry = typer.Option(
    "--optimise-surface-position/--no-optimise-surface-position",
    "--optimise-panel-position/--no-optimise-panel-position",
    help="Optimise inclination and orientation for a fixed PV system",  # in PVGIS : optimalangles
    rich_help_panel=rich_help_panel_surface_geometry,
)


def parse_surface_orientation_multi(
    surface_orientation_multi_input: str,
):
    if isinstance(surface_orientation_multi_input, str):
        return list(map(float, surface_orientation_multi_input.split(",")))
    else:
        return surface_orientation_multi_input


def surface_orientation_multi_callback(
    ctx: typer.Context,
    surface_orientation_multi: list[float],
):
    if len(surface_orientation_multi) == 1:
        from pvgis.log import logger

        logger.warning(
            f"Attention ! You are running {ctx.command.name} which expected multiple surface orientation angles!",
            alt=f"Attention ! You are running [code]{ctx.command.name}[/code] which expected multiple surface orientation angles!",
        )
    # Change to convert to radians if requested
    surface_orientation_multi_output = [
        convert_to_radians(ctx, None, surface_orientation)
        for surface_orientation in surface_orientation_multi
    ]
    return surface_orientation_multi_output


surface_orientation_multi_help = "Multiple solar surface orientation angles."
typer_option_surface_orientation_multi = typer.Option(
    help=surface_orientation_multi_help,
    rich_help_panel=rich_help_panel_surface_geometry,
    is_eager=True,
    parser=parse_surface_orientation_multi,
    callback=surface_orientation_multi_callback,
    show_default=False,
)


def parse_surface_tilt_multi(
    surface_tilt_multi_input: str,
):
    if isinstance(surface_tilt_multi_input, str):
        return list(map(float, surface_tilt_multi_input.split(",")))
    else:
        return surface_tilt_multi_input


def surface_tilt_multi_callback(
    ctx: typer.Context,
    surface_tilt_multi: list[float],
):
    if len(surface_tilt_multi) == 1:
        from pvgis.log import logger

        logger.warning(
            f"Attention ! You are running {ctx.command.name} which expected multiple surface tilt angles!",
            alt=f"Attention ! You are running [code]{ctx.command.name}[/code] which expected multiple surface tilt angles!",
        )
    surface_tilt_multi_output = [
        convert_to_radians(ctx, None, surface_tilt)
        for surface_tilt in surface_tilt_multi
    ]
    return surface_tilt_multi_output


surface_tilt_multi_help = (
    "Multiple solar surface tilt angles from the horizontal plane."
)
typer_option_surface_tilt_multi = typer.Option(
    help=surface_tilt_multi_help,
    rich_help_panel=rich_help_panel_surface_geometry,
    parser=parse_surface_tilt_multi,
    callback=surface_tilt_multi_callback,
    show_default=False,
)
