from math import pi

import numpy as np

from pvgis import SurfaceOrientation, SurfaceTilt
from pvgis.constants import (
    REAR_SIDE_SURFACE_ORIENTATION_DEFAULT_IN_RADIANS,
    REAR_SIDE_SURFACE_TILT_DEFAULT_IN_RADIANS,
)
from pvgis.log import log_function_call
from pvgis.constants import ANGLE_OUTPUT_UNITS_DEFAULT, DEGREES
from pvgis.log import logger

from pvgis.api.utilities.conversions import convert_to_radians_if_requested
from pvgis.core.caching import custom_cached


@log_function_call
@custom_cached
def calculate_rear_side_surface_position(
    surface_orientation: SurfaceOrientation = SurfaceOrientation(
        value=REAR_SIDE_SURFACE_ORIENTATION_DEFAULT_IN_RADIANS,
        unit=ANGLE_OUTPUT_UNITS_DEFAULT,
    ),
    surface_tilt: SurfaceTilt = SurfaceTilt(
        value=REAR_SIDE_SURFACE_TILT_DEFAULT_IN_RADIANS, unit=ANGLE_OUTPUT_UNITS_DEFAULT
    ),
):
    """Calculate the rear side surface position of a bifacial photovoltaic module.

    This function computes the orientation and tilt angles for the rear side of a
    bifacial PV module based on the front side surface parameters. The rear side
    orientation is 180° (π radians) opposite to the front side, and the tilt
    is the complement angle (π - tilt).

    Parameters
    ----------
    surface_orientation : SurfaceOrientation, optional
        Front side surface orientation angle. Defaults to the rear side default
        orientation value. Can be in degrees or radians.
    surface_tilt : SurfaceTilt, optional
        Front side surface tilt angle. Defaults to the rear side default tilt
        value. Can be in degrees or radians.

    Returns
    -------
    tuple[SurfaceOrientation, SurfaceTilt]
        A tuple containing:
        - SurfaceOrientation: Rear side surface orientation (opposite to front)
        - SurfaceTilt: Rear side surface tilt (complement of front tilt)

    Notes
    -----
    - If input angles are in degrees, they are automatically converted to radians
    - The rear side orientation is calculated as front orientation + π
    - The rear side tilt is calculated as π - front tilt
    - Orientation values are normalized to the 0-2π range (0-360°)
    - Both returned angles are in radians with the default angle unit

    Examples
    --------
    >>> from pvgis import SurfaceOrientation, SurfaceTilt
    >>> front_orientation = SurfaceOrientation(value=0, unit="radians")
    >>> front_tilt = SurfaceTilt(value=0.5, unit="radians")
    >>> rear_orientation, rear_tilt = calculate_rear_side_surface_position(
    ...     front_orientation, front_tilt
    ... )
    >>> print(f"Rear orientation: {rear_orientation.value:.2f} rad")
    >>> print(f"Rear tilt: {rear_tilt.value:.2f} rad")
    """
    # NOTE THIS HAS TO CHANGE IN THE FUTURE, as the arguments should be SurfaceOrientation and SurfaceTilt objects ALWAYS!
    if isinstance(surface_orientation, float):
        surface_orientation = SurfaceOrientation(
            value=surface_orientation,
            unit=ANGLE_OUTPUT_UNITS_DEFAULT,
        )
    if isinstance(surface_tilt, float):
        surface_tilt = SurfaceTilt(
            value=surface_tilt,
            unit=ANGLE_OUTPUT_UNITS_DEFAULT,
        )

    # NOTE Handle arrays here. This occurs with the optimizer.
    if isinstance(surface_orientation, np.ndarray):
        surface_orientation = SurfaceOrientation(
            value=surface_orientation.item(),
            unit=ANGLE_OUTPUT_UNITS_DEFAULT,
        )
    if isinstance(surface_tilt, np.ndarray):
        surface_tilt = SurfaceTilt(
            value=surface_tilt.item(),
            unit=ANGLE_OUTPUT_UNITS_DEFAULT,
        )

    if surface_orientation.unit == DEGREES or surface_tilt.unit == DEGREES:
        logger.debug(
            "i [bold]Converting[/bold] the [magenta]surface orientation and tilt[/magenta] to [magenta]radians[/magenta]..."
        )
        surface_orientation = SurfaceOrientation(
            value=convert_to_radians_if_requested(surface_orientation),
            unit=ANGLE_OUTPUT_UNITS_DEFAULT,
        )
        surface_tilt = SurfaceTilt(
            value=convert_to_radians_if_requested(surface_tilt),
            unit=ANGLE_OUTPUT_UNITS_DEFAULT,
        )

    rear_side_surface_orientation = surface_orientation.value + pi
    # NOTE Normalize orientation to 0-2π range (0-360°)
    rear_side_surface_orientation = rear_side_surface_orientation % (2 * pi)
    rear_side_surface_orientation = SurfaceOrientation(
        value=rear_side_surface_orientation,
        unit=ANGLE_OUTPUT_UNITS_DEFAULT,
    )
    rear_side_surface_tilt = pi - surface_tilt.value
    rear_side_surface_tilt = SurfaceTilt(
        value=rear_side_surface_tilt,
        unit=ANGLE_OUTPUT_UNITS_DEFAULT,
    )

    # return rear_side_surface_orientation, rear_side_surface_tilt

    return (
        rear_side_surface_orientation.value,
        rear_side_surface_tilt.value,
    )
