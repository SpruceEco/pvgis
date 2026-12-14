from pvgis.api.power.photovoltaic import (
    calculate_photovoltaic_power_output_series,
)
from pvgis.api.surface.parameter_models import SurfacePositionOptimizerMode
import numpy as np

"""
Create the functions that the optimizer will minimize, in order to find the point where the 
power output/irradiance are maximized.

A function for each case. Is it necessary??? 
    - Maybe I can have just one function (although i think scipy function works differently
     when calling the function if it's one or two variables )
    - Anyway, maybe I could have two functions (for the 1D problem and the 2D problem) 

"""


def _surface_angle_scalars(
    surface_angle,
    mode: SurfacePositionOptimizerMode,
) -> float | tuple[float, float]:
    """Convert SciPy optimizer vectors to Python float scalars."""
    values = np.asarray(surface_angle, dtype=float).ravel()
    if mode == SurfacePositionOptimizerMode.Orientation_and_Tilt:
        return values[0].item(), values[1].item()
    return values[0].item()


def calculate_mean_negative_photovoltaic_power_output(
    surface_angle: tuple,
    objective_function_arguments: dict,
    mode: SurfacePositionOptimizerMode = SurfacePositionOptimizerMode.Tilt,
):
    """
    Calculate the mean negative photovoltaic power output.

    Parameters
    ----------
    surface_angle : tuple
        The angle(s) of the surface to be optimized.
    objective_function_arguments : dict
        The arguments to be passed to the function that calculates the photovoltaic
        power output.
    mode : SurfacePositionOptimizerMode
        The mode of the optimization. If `SurfacePositionOptimizerMode.Tilt`, the
        function will calculate the photovoltaic power output for the given surface
        tilt. If `SurfacePositionOptimizerMode.Orientation`, the function will
        calculate the photovoltaic power output for the given surface orientation. If
        `SurfacePositionOptimizerMode.Orientation_and_Tilt`, the function will
        calculate the photovoltaic power output for the given surface orientation and
        tilt.

    Returns
    -------
    float
        The mean negative photovoltaic power output.
    """
    if mode == SurfacePositionOptimizerMode.Tilt:
        # Trial tilt is axis/panel tilt; with mounting=tracking this scores
        # tracked poses (5.3 optimizeSlope + updateGeometryYear behaviour).
        surface_tilt = _surface_angle_scalars(surface_angle, mode)
        photovoltaic_power_output_series = calculate_photovoltaic_power_output_series(
            surface_tilt=surface_tilt,
            **objective_function_arguments,
        )

    if mode == SurfacePositionOptimizerMode.Orientation:
        surface_orientation = _surface_angle_scalars(surface_angle, mode)
        photovoltaic_power_output_series = calculate_photovoltaic_power_output_series(
            surface_orientation=surface_orientation,
            **objective_function_arguments,
        )

    if mode == SurfacePositionOptimizerMode.Orientation_and_Tilt:
        surface_orientation, surface_tilt = _surface_angle_scalars(surface_angle, mode)
        photovoltaic_power_output_series = calculate_photovoltaic_power_output_series(
            surface_orientation=surface_orientation,
            surface_tilt=surface_tilt,
            **objective_function_arguments,
        )

    # Replace NaN values with 0 (no irradiance = no power output) and calculate mean
    power_values = np.nan_to_num(photovoltaic_power_output_series.value, nan=0.0)
    return -power_values.mean()
