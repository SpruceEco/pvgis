"""Clear-sky irradiance simulation used by the TMY command as a fallback.

When the user does not provide a global horizontal irradiance (GHI) or direct
normal irradiance (DNI) time series, these helpers reproduce the PVGIS clear-sky
model over the requested time axis so the TMY algorithm still has an irradiance
input to work with.
"""

from __future__ import annotations

import numpy as np
from pandas import DatetimeIndex

from pvgis import LinkeTurbidityFactor
from pvgis.api.irradiance.direct.horizontal import (
    calculate_direct_horizontal_irradiance_series,
)
from pvgis.api.irradiance.direct.normal_from_horizontal import (
    calculate_direct_normal_from_horizontal_irradiance_series,
)
from pvgis.api.irradiance.shortwave.horizontal import (
    calculate_global_horizontal_irradiance_series,
)
from pvgis.api.utilities.conversions import convert_float_to_radians_if_requested
from pvgis.constants import (
    DATA_TYPE_DEFAULT,
    LINKE_TURBIDITY_DEFAULT,
    LINKE_TURBIDITY_UNIT,
    LOG_LEVEL_DEFAULT,
    RADIANS,
)


def _default_linke_turbidity_factor_series(
    timestamps: DatetimeIndex,
) -> LinkeTurbidityFactor:
    """Build a constant Linke turbidity series matching the time axis length."""
    return LinkeTurbidityFactor(
        value=np.full(len(timestamps), LINKE_TURBIDITY_DEFAULT, dtype=DATA_TYPE_DEFAULT),
        unit=LINKE_TURBIDITY_UNIT,
    )


def clear_sky_global_horizontal_irradiance(
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps: DatetimeIndex,
    log: int = LOG_LEVEL_DEFAULT,
) -> np.ndarray:
    """Simulate clear-sky GHI (W/m²) over ``timestamps`` for the location.

    ``longitude`` and ``latitude`` are given in decimal degrees; the clear-sky
    (shortwave) API expects radians, so they are converted here.
    """
    timestamps = DatetimeIndex(timestamps)
    irradiance = calculate_global_horizontal_irradiance_series(
        longitude=convert_float_to_radians_if_requested(longitude, RADIANS),
        latitude=convert_float_to_radians_if_requested(latitude, RADIANS),
        elevation=elevation,
        timestamps=timestamps,
        linke_turbidity_factor_series=_default_linke_turbidity_factor_series(timestamps),
        verbose=0,
        log=log,
    )
    return np.asarray(irradiance.value).reshape(-1)


def clear_sky_direct_horizontal_irradiance(
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps: DatetimeIndex,
    log: int = LOG_LEVEL_DEFAULT,
) -> np.ndarray:
    """Simulate clear-sky direct horizontal irradiance (W/m²) over ``timestamps``."""
    timestamps = DatetimeIndex(timestamps)
    return np.asarray(
        calculate_direct_horizontal_irradiance_series(
            longitude=convert_float_to_radians_if_requested(longitude, RADIANS),
            latitude=convert_float_to_radians_if_requested(latitude, RADIANS),
            elevation=elevation,
            timestamps=timestamps,
            linke_turbidity_factor_series=_default_linke_turbidity_factor_series(
                timestamps
            ),
            verbose=0,
            log=log,
        ).value
    ).reshape(-1)


def clear_sky_direct_normal_irradiance(
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps: DatetimeIndex,
    log: int = LOG_LEVEL_DEFAULT,
) -> np.ndarray:
    """Simulate clear-sky DNI (W/m²) over ``timestamps`` for the location.

    The direct normal component is derived from the location-aware clear-sky
    direct horizontal irradiance and the solar altitude (Hofierka 2002).

    ``longitude`` and ``latitude`` are given in decimal degrees. The clear-sky
    direct horizontal API expects radians, while the direct-normal-from-
    horizontal API converts degrees internally, so each is fed the units it
    expects.
    """
    timestamps = DatetimeIndex(timestamps)
    direct_horizontal_irradiance = clear_sky_direct_horizontal_irradiance(
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        timestamps=timestamps,
        log=log,
    )
    direct_normal_irradiance = calculate_direct_normal_from_horizontal_irradiance_series(
        direct_horizontal_irradiance=direct_horizontal_irradiance,
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        verbose=0,
        log=log,
    )
    return np.asarray(direct_normal_irradiance.value).reshape(-1)
