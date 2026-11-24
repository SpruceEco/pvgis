"""
This Python module is part of PVGIS' Algorithms. It implements functions to calculate
the direct solar irradiance.

_Direct_ or _beam_ irradiance is one of the main components of solar
irradiance. It comes perpendicular from the Sun and is not scattered before it
irradiates a surface.

During a cloudy day the sunlight will be partially absorbed and scattered by
different air molecules. The latter part is defined as the _diffuse_
irradiance. The remaining part is the _direct_ irradiance.
"""

import numpy as np
from devtools import debug
from pandas import DatetimeIndex, Timestamp

from pvgis import DirectIrradiance, LinkeTurbidityFactor, SolarAltitude
from pvgis.api.irradiance.direct.horizontal_to_normal import (
    calculate_direct_horizontal_from_normal_irradiance,
)
from pvgis.api.irradiance.direct.normal import (
    calculate_direct_normal_irradiance_series,
)
from pvgis.api.irradiance.direct.rayleigh_optical_thickness import (
    calculate_optical_air_mass_series,
    calculate_refracted_solar_altitude_series,
)
from pvgis.api.irradiance.limits import (
    MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM,
)
from pvgis.core.caching import custom_cached
from pvgis.constants import (
    ARRAY_BACKEND_DEFAULT,
    DATA_TYPE_DEFAULT,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    DIRECT_HORIZONTAL_IRRADIANCE,
    ECCENTRICITY_CORRECTION_FACTOR,
    FINGERPRINT_FLAG_DEFAULT,
    HASH_AFTER_THIS_VERBOSITY_LEVEL,
    HOFIERKA_2002,
    IRRADIANCE_UNIT,
    LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    LOG_LEVEL_DEFAULT,
    PERIGEE_OFFSET,
    SOLAR_CONSTANT,
    VERBOSE_LEVEL_DEFAULT,
)
from pvgis.api.series.hardcodings import exclamation_mark
from pvgis.log import log_data_fingerprint, log_function_call, logger
from numpy import ndarray


@log_function_call
@custom_cached
def calculate_direct_horizontal_irradiance_series_pvgis(
    elevation: float,
    timestamps: DatetimeIndex | None = DatetimeIndex([Timestamp.now(tz='UTC')]),
    solar_altitude_series: SolarAltitude | None = None,
    surface_in_shade_series: ndarray | None = None,
    linke_turbidity_factor_series: LinkeTurbidityFactor = LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    solar_constant: float = SOLAR_CONSTANT,
    perigee_offset: float = PERIGEE_OFFSET,
    eccentricity_correction_factor: float = ECCENTRICITY_CORRECTION_FACTOR,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    fingerprint: bool = FINGERPRINT_FLAG_DEFAULT,
) -> np.ndarray:
    """Calculate the direct horizontal irradiance

    This function implements the algorithm described by Hofierka [1]_.

    Notes
    -----
    Known also as : SID, units : W*m-2

    References
    ----------
    .. [1] Hofierka, J. (2002). Some title of the paper. Journal Name, vol(issue), pages.

    """
    if solar_altitude_series is None:
        error_message = (
            f"{exclamation_mark} Aborting: a solar altitude series is required "
            f"to calculate the direct horizontal irradiance."
        )
        logger.error(
            error_message,
            alt=(
                f"{exclamation_mark} [red]Aborting[/red]: a "
                f"[code]solar_altitude_series[/code] is required to calculate "
                f"the direct horizontal irradiance."
            ),
        )
        raise ValueError(error_message)

    # expects solar altitude in degrees! ----------------------------------vvv
    refracted_solar_altitude_series = calculate_refracted_solar_altitude_series(
        solar_altitude_series=solar_altitude_series,  # expects altitude in degrees!
        dtype=dtype,
        array_backend=array_backend,
        verbose=verbose,
        log=log,
    )
    optical_air_mass_series = calculate_optical_air_mass_series(
        elevation=elevation,
        refracted_solar_altitude_series=refracted_solar_altitude_series,
        dtype=dtype,
        array_backend=array_backend,
        verbose=verbose,
        log=log,
    )
    # ^^^ --------------------------------- expects solar altitude in degrees!
    direct_normal_irradiance_series = calculate_direct_normal_irradiance_series(
        timestamps=timestamps,
        linke_turbidity_factor_series=linke_turbidity_factor_series,
        optical_air_mass_series=optical_air_mass_series,
        solar_constant=solar_constant,
        perigee_offset=perigee_offset,
        eccentricity_correction_factor=eccentricity_correction_factor,
        dtype=dtype,
        array_backend=array_backend,
        verbose=verbose,
    )

    direct_horizontal_irradiance_series = (
        calculate_direct_horizontal_from_normal_irradiance(
            direct_normal_irradiance_series.value,
            solar_altitude_series.radians,
            minimum_solar_altitude_radians=MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM,
        )
    )
    if surface_in_shade_series is not None:
        direct_horizontal_irradiance_series = np.where(
            ~np.asarray(surface_in_shade_series, dtype=bool),
            direct_horizontal_irradiance_series,
            0.0,
        )

    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    log_data_fingerprint(
        data=direct_horizontal_irradiance_series,
        log_level=log,
        hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
    )

    return DirectIrradiance(
        value=direct_horizontal_irradiance_series,
        unit=IRRADIANCE_UNIT,
        title=DIRECT_HORIZONTAL_IRRADIANCE,
        solar_radiation_model=HOFIERKA_2002,
        elevation=elevation,
        solar_altitude=solar_altitude_series.value,
        refracted_solar_altitude=refracted_solar_altitude_series.value,
        optical_air_mass=optical_air_mass_series.value,
        direct_normal_irradiance=direct_normal_irradiance_series.value,
        surface_in_shade=surface_in_shade_series,
        data_source=HOFIERKA_2002,
    )
