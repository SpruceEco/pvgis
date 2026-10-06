from __future__ import annotations

import numpy as np

from pvgis.constants import (
    LATENT_HEAT_OVER_GAS_CONSTANT_K,
    SEA_LEVEL_PRESSURE_PA,
    STEFAN_BOLTZMANN_CONSTANT,
)
from pvgis.log import logger


def calculate_dew_point_temperature_from_relative_humidity(
    dry_bulb_temperature: np.ndarray,
    relative_humidity: np.ndarray,
) -> np.ndarray:
    """Match legacy ``calculateDewpointTemperature`` in ``tmy_hourly``.

    Parameters
    ----------
    dry_bulb_temperature : ndarray
        Dry-bulb air temperature in degrees Celsius.
    relative_humidity : ndarray
        Relative humidity in percent.

    Returns
    -------
    ndarray
        Dew-point temperature in degrees Celsius, capped just below dry-bulb.
    """
    temperature = np.asarray(dry_bulb_temperature, dtype=float)
    humidity = np.clip(np.asarray(relative_humidity, dtype=float), 0.01, 100.0)
    bfactor = np.log(humidity / 100.0) + 17.625 * temperature / (temperature + 243.04)
    dew_point_temperature = -243.04 * bfactor / (bfactor - 17.625)
    return np.minimum(dew_point_temperature, temperature - 0.1)


def calculate_relative_humidity_from_dew_point_temperature(
    dry_bulb_temperature: np.ndarray,
    dew_point_temperature: np.ndarray,
) -> np.ndarray:
    """Calculate relative humidity from dry-bulb and dew-point temperature.

    Uses the approximate Clausius–Clapeyron relation
    ``RH = 100 * exp(K * (1/T - 1/Td))`` with temperatures converted to kelvin.

    Parameters
    ----------
    dry_bulb_temperature : ndarray
        Dry-bulb air temperature in degrees Celsius.
    dew_point_temperature : ndarray
        Dew-point temperature in degrees Celsius.

    Returns
    -------
    ndarray
        Relative humidity in percent, clipped to the closed interval ``[0, 100]``.
    """
    logger.debug(
        "Calculating relative humidity from dry-bulb and dew-point temperatures..."
    )
    temperature_k = np.asarray(dry_bulb_temperature, dtype=float) + 273.15
    dew_point_k = np.asarray(dew_point_temperature, dtype=float) + 273.15

    relative_humidity = 100.0 * np.exp(
        LATENT_HEAT_OVER_GAS_CONSTANT_K * ((1.0 / temperature_k) - (1.0 / dew_point_k))
    )
    relative_humidity = np.where(relative_humidity < 100, relative_humidity, 100)
    relative_humidity = np.where(relative_humidity > 0, relative_humidity, 0)

    return relative_humidity


def calculate_pressure_correction_for_elevation(elevation_m: float) -> float:
    """Match legacy ``pressureCorrection`` in ``tmy_hourly``.

    Parameters
    ----------
    elevation_m : float
        Site elevation above sea level in metres.

    Returns
    -------
    float
        Dimensionless pressure correction factor relative to sea level.
    """
    return float((1.0 - 2.25577e-5 * elevation_m) ** 5.25588)


def calculate_surface_pressure_from_elevation(elevation_m: float) -> float:
    """Calculate surface pressure from elevation when no series is provided.

    Parameters
    ----------
    elevation_m : float
        Site elevation above sea level in metres.

    Returns
    -------
    float
        Surface pressure in pascals.
    """
    return SEA_LEVEL_PRESSURE_PA * calculate_pressure_correction_for_elevation(
        elevation_m
    )


def calculate_surface_thermal_radiation_downwards_from_meteorology(
    dry_bulb_temperature: np.ndarray,
    dew_point_temperature: np.ndarray,
) -> np.ndarray:
    """Calculate surface thermal radiation downwards from temperature and dew point.

    Parameters
    ----------
    dry_bulb_temperature : ndarray
        Dry-bulb air temperature in degrees Celsius.
    dew_point_temperature : ndarray
        Dew-point temperature in degrees Celsius.

    Returns
    -------
    ndarray
        Downwelling longwave irradiance in W/m².
    """
    temperature_k = np.asarray(dry_bulb_temperature, dtype=float) + 273.15
    dew_point = np.asarray(dew_point_temperature, dtype=float)
    vapor_pressure_hpa = 6.112 * np.exp(17.67 * dew_point / (dew_point + 243.5))
    emissivity = 1.24 * np.power(
        np.maximum(vapor_pressure_hpa, 0.01) / temperature_k,
        1.0 / 7.0,
    )
    return emissivity * STEFAN_BOLTZMANN_CONSTANT * np.power(temperature_k, 4)
