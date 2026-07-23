from typing import Dict, List
from zoneinfo import ZoneInfo

from devtools import debug
from pandas import DatetimeIndex

from pvgis import SolarDeclination
from pvgis.algorithms.noaa.solar_declination import (
    calculate_solar_declination_series_noaa,
)
from pvgis.algorithms.pvgis.solar_declination import (
    calculate_solar_declination_series_hofierka,
)
from pvgis.algorithms.pvlib.solar_declination import (
    calculate_solar_declination_series_pvlib,
)
from pvgis.api.position.models import SolarDeclinationModel
from pvgis.api.utilities.conversions import (
    convert_series_to_degrees_if_requested,
)
from pvgis.core.caching import custom_cached
from pvgis.constants import (
    ARRAY_BACKEND_DEFAULT,
    DATA_TYPE_DEFAULT,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    DECLINATION_NAME,
    ECCENTRICITY_CORRECTION_FACTOR,
    FINGERPRINT_COLUMN_NAME,
    FINGERPRINT_FLAG_DEFAULT,
    HASH_AFTER_THIS_VERBOSITY_LEVEL,
    LOG_LEVEL_DEFAULT,
    NOT_AVAILABLE,
    PERIGEE_OFFSET,
    POSITION_ALGORITHM_NAME,
    RADIANS,
    UNITS_COLUMN_NAME,
    VERBOSE_LEVEL_DEFAULT,
    VALIDATE_OUTPUT_DEFAULT,
)
from pvgis.core.hashing import generate_hash
from pvgis.log import log_data_fingerprint, log_function_call


@log_function_call
@custom_cached
def model_solar_declination_series(
    timestamps: DatetimeIndex,
    timezone: ZoneInfo = ZoneInfo("UTC"),
    solar_declination_model: SolarDeclinationModel = SolarDeclinationModel.pvgis,
    perigee_offset: float = PERIGEE_OFFSET,
    eccentricity_correction_factor: float = ECCENTRICITY_CORRECTION_FACTOR,
    angle_output_units: str = RADIANS,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = VERBOSE_LEVEL_DEFAULT,
    validate_output: bool = VALIDATE_OUTPUT_DEFAULT,
) -> SolarDeclination:
    """ """
    solar_declination_series = None

    if solar_declination_model.value == SolarDeclinationModel.noaa:
        solar_declination_series = calculate_solar_declination_series_noaa(
            timestamps=timestamps,
            dtype=dtype,
            array_backend=array_backend,
            verbose=verbose,
            log=log,
            validate_output=validate_output,
        )
        solar_declination_series = convert_series_to_degrees_if_requested(
            solar_declination_series,
            angle_output_units,
        )

    if solar_declination_model.value == SolarDeclinationModel.pvgis:
        # if solar_position_model.value == SolarPositionModel.hofierka:

        solar_declination_series = calculate_solar_declination_series_hofierka(
            timestamps=timestamps,
            dtype=dtype,
            array_backend=array_backend,
            verbose=verbose,
            log=log,
        )

    if solar_declination_model.value == SolarDeclinationModel.hargreaves:
        pass

    if solar_declination_model.value == SolarDeclinationModel.pvlib:
        solar_declination_series = calculate_solar_declination_series_pvlib(
            timestamps=timestamps,
            # dtype=dtype,
            # array_backend=array_backend,
            # verbose=verbose,
            # log=log,
        )

    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    log_data_fingerprint(
        data=solar_declination_series.value,
        log_level=log,
        hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
    )

    return solar_declination_series


def calculate_solar_declination_series(
    timestamps: DatetimeIndex,
    timezone: ZoneInfo,
    solar_declination_models: List[SolarDeclinationModel] = [
        SolarDeclinationModel.pvgis
    ],
    perigee_offset: float = PERIGEE_OFFSET,
    eccentricity_correction_factor: float = ECCENTRICITY_CORRECTION_FACTOR,
    angle_output_units: str = RADIANS,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    validate_output: bool = VALIDATE_OUTPUT_DEFAULT,
    fingerprint: bool = FINGERPRINT_FLAG_DEFAULT,
) -> Dict:
    """Calculate the solar declination angle

    The solar declination is the angle between the rays of the sun and the
    equator of the earth. It is used to calculate the solar elevation and
    azimuth angles.
    """
    results = {}
    for solar_declination_model in solar_declination_models:
        if (
            solar_declination_model != SolarDeclinationModel.all
        ):  # ignore 'all' in the enumeration
            solar_declination_series = model_solar_declination_series(
                timestamps=timestamps,
                timezone=timezone,
                solar_declination_model=solar_declination_model,
                perigee_offset=perigee_offset,
                eccentricity_correction_factor=eccentricity_correction_factor,
                array_backend=array_backend,
                dtype=dtype,
                verbose=verbose,
                log=log,
                validate_output=validate_output,
            )
            declination_values = getattr(
                solar_declination_series, angle_output_units, NOT_AVAILABLE
            )
            model_entry = {
                POSITION_ALGORITHM_NAME: solar_declination_model.value,
                DECLINATION_NAME: declination_values,
                UNITS_COLUMN_NAME: angle_output_units,
            }
            if fingerprint:
                model_entry[FINGERPRINT_COLUMN_NAME] = generate_hash(
                    declination_values
                )
            results = results | {solar_declination_model.name: model_entry}

    return results
