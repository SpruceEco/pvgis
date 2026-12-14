from math import pi, radians

import numpy as np

from pvgis import SurfaceOrientation, SurfaceTilt
from pvgis.constants import (
    REAR_SIDE_SURFACE_ORIENTATION_DEFAULT_IN_RADIANS,
    REAR_SIDE_SURFACE_TILT_DEFAULT_IN_RADIANS,
)
from pvgis.log import log_function_call
from pvgis.constants import ANGLE_OUTPUT_UNITS_DEFAULT, DEGREES, RADIANS
from pvgis.log import logger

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
    angle_output_units: str = ANGLE_OUTPUT_UNITS_DEFAULT,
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
    from pvgis.api.surface.tracking import as_radians_array

    # Scalars, angle models, or tracked pose series.
    if isinstance(surface_orientation, (SurfaceOrientation, SurfaceTilt)):
        if surface_orientation.unit == DEGREES:
            logger.debug(
                "i [bold]Converting[/bold] the [magenta]surface orientation[/magenta] to [magenta]radians[/magenta]..."
            )
            orientation = np.asarray(radians(surface_orientation.value), dtype=float)
        else:
            orientation = as_radians_array(surface_orientation)
    else:
        orientation = as_radians_array(surface_orientation)

    if isinstance(surface_tilt, (SurfaceOrientation, SurfaceTilt)):
        if surface_tilt.unit == DEGREES:
            logger.debug(
                "i [bold]Converting[/bold] the [magenta]surface tilt[/magenta] to [magenta]radians[/magenta]..."
            )
            tilt = np.asarray(radians(surface_tilt.value), dtype=float)
        else:
            tilt = as_radians_array(surface_tilt)
    else:
        tilt = as_radians_array(surface_tilt)

    rear_side_surface_orientation = np.mod(orientation + pi, 2 * pi)
    rear_side_surface_tilt = pi - tilt

    if rear_side_surface_orientation.size == 1:
        return (
            float(rear_side_surface_orientation.reshape(-1)[0]),
            float(rear_side_surface_tilt.reshape(-1)[0]),
        )
    return rear_side_surface_orientation, rear_side_surface_tilt
