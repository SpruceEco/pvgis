"""Horizontal beam ↔ direct normal irradiance.

Shared numeric kernel used by PVGIS algorithms (including inclined / broadband),
TMY/EPW assembly, and any other path that derives DNI from horizontal beam
(or the reverse).
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from pvgis.api.irradiance.limits import (
    LOWER_PHYSICALLY_POSSIBLE_LIMIT,
    MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM,
    UPPER_PHYSICALLY_POSSIBLE_LIMIT,
)


def calculate_direct_normal_from_horizontal_irradiance(
    direct_horizontal_irradiance: ArrayLike,
    solar_altitude_radians: ArrayLike,
    *,
    minimum_solar_altitude_radians: float = MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM,
    clip_to_physically_possible_limits: bool = True,
    lower_limit: float = LOWER_PHYSICALLY_POSSIBLE_LIMIT,
    upper_limit: float = UPPER_PHYSICALLY_POSSIBLE_LIMIT,
) -> np.ndarray:
    """Calculate direct normal irradiance (DNI) from horizontal beam (BHI).

    ``DNI = BHI / sin(altitude)`` when altitude exceeds
    ``minimum_solar_altitude_radians``; otherwise the result is 0 so low-sun
    hours cannot produce unphysical spikes. Negative horizontal beam is
    treated as 0. Optionally clip to ``[lower_limit, upper_limit]``.

    Parameters
    ----------
    direct_horizontal_irradiance:
        Horizontal beam irradiance, W·m⁻².
    solar_altitude_radians:
        Solar altitude angle in radians (same shape as the irradiance).
    minimum_solar_altitude_radians:
        Minimum solar altitude required to perform the division.
        Default is the PVGIS / r.sun low-sun cutoff (0.04 rad ≈ 2.3°).
    clip_to_physically_possible_limits:
        If true, clip the result to ``[lower_limit, upper_limit]``.
    lower_limit, upper_limit:
        Physical bounds applied when clipping is enabled.

    Returns
    -------
    numpy.ndarray
        Direct normal irradiance, W·m⁻².
    """
    horizontal = np.maximum(np.asarray(direct_horizontal_irradiance, dtype=float), 0.0)
    altitude = np.asarray(solar_altitude_radians, dtype=float)
    sin_altitude = np.sin(altitude)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        direct_normal = np.where(
            altitude > minimum_solar_altitude_radians,
            horizontal / sin_altitude,
            0.0,
        )

    direct_normal = np.nan_to_num(direct_normal, nan=0.0, posinf=0.0, neginf=0.0)
    if clip_to_physically_possible_limits:
        direct_normal = np.clip(direct_normal, lower_limit, upper_limit)
    return direct_normal


def calculate_direct_horizontal_from_normal_irradiance(
    direct_normal_irradiance: ArrayLike,
    solar_altitude_radians: ArrayLike,
    *,
    minimum_solar_altitude_radians: float = MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM,
) -> np.ndarray:
    """Calculate horizontal beam irradiance (BHI) from direct normal (DNI).

    ``BHI = DNI * sin(altitude)`` when altitude exceeds
    ``minimum_solar_altitude_radians``; otherwise 0. Negative DNI is treated
    as 0.
    """
    direct_normal = np.maximum(np.asarray(direct_normal_irradiance, dtype=float), 0.0)
    altitude = np.asarray(solar_altitude_radians, dtype=float)
    return np.where(
        altitude > minimum_solar_altitude_radians,
        direct_normal * np.sin(altitude),
        0.0,
    )
