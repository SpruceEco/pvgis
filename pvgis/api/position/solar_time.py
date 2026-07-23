from re import UNICODE
from typing import Dict, List
from zoneinfo import ZoneInfo

from devtools import debug
from pandas import DatetimeIndex

from pvgis import Longitude
from pvgis.algorithms.milne1921.solar_time import calculate_apparent_solar_time_series_milne1921
from pvgis.algorithms.noaa.solar_time import (
    calculate_true_solar_time_series_noaa,
)
from pvgis.constants import (
    ARRAY_BACKEND_DEFAULT,
    DATA_TYPE_DEFAULT,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    LOG_LEVEL_DEFAULT,
    MINUTES,
    NOT_AVAILABLE,
    SOLAR_TIME_NAME,
    TIME_ALGORITHM_NAME,
    UNITS_COLUMN_NAME,
    VERBOSE_LEVEL_DEFAULT,
    VALIDATE_OUTPUT_DEFAULT,
)
from pvgis.log import log_function_call
from pvgis.validation.functions import (
    ModelSolarTimeTimeSeriesInputModel,
    validate_with_pydantic,
)

from .models import SolarTimeModel


@log_function_call
@validate_with_pydantic(ModelSolarTimeTimeSeriesInputModel)
def model_solar_time_series(
    longitude: Longitude,
    # latitude: Latitude,
    timestamps: DatetimeIndex,
    timezone: ZoneInfo,
    solar_time_model: SolarTimeModel = SolarTimeModel.noaa,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    validate_output: bool = VALIDATE_OUTPUT_DEFAULT,
):
    """Calculates the solar time using the requested _algorithm_.

    Parameters
    ----------
    longitude : Longitude
        Observer longitude.
    timestamps : DatetimeIndex
        UTC (or aligned) timestamps for the series.
    timezone : ZoneInfo
        Local timezone for solar time conversions.
    solar_time_model : SolarTimeModel, optional
        Algorithm to use (default: NOAA).
    dtype : str, optional
        Array dtype.
    array_backend : str, optional
        Array backend identifier.
    verbose : int, optional
        Verbosity level.
    log : int, optional
        Logging level.
    validate_output : bool, optional
        Whether to validate model outputs.

    Returns
    -------
    object
        Time series object produced by the selected ``solar_time_model`` (minutes-based).
    """
    solar_time_series = None

    if solar_time_model.value == SolarTimeModel.milne:
        pass

        solar_time_series = calculate_apparent_solar_time_series_milne1921(
            longitude=longitude,
            timestamps=timestamps,
            dtype=dtype,
            array_backend=array_backend,
            verbose=verbose,
            log=log,
            validate_output=validate_output,
        )

    if solar_time_model.value == SolarTimeModel.pvgis:
        # Requires : time_offset_global, hour_offset
        pass

    if solar_time_model.value == SolarTimeModel.noaa:

        solar_time_series = calculate_true_solar_time_series_noaa(
            longitude=longitude,
            timestamps=timestamps,
            timezone=timezone,
            dtype=dtype,
            array_backend=array_backend,
            verbose=verbose,
            log=log,
            validate_output=validate_output,
        )

    if solar_time_model.value == SolarTimeModel.skyfield:
        pass

        # # vvv vvv vvv --------------------------------------- expects degrees!
        # solar_time = calculate_solar_time_skyfield(
        #     longitude=longitude,
        #     latitude=latitude,
        #     timestamp=timestamp,
        #     timezone=timezone,
        #     verbose=verbose,
        # )
        # # ^^^ ^^^ ^^^ --------------------------------------- expects degrees!
    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    return solar_time_series


def calculate_solar_time_series(
    longitude: Longitude,
    timestamps: DatetimeIndex,
    timezone: ZoneInfo,
    solar_time_models: List[SolarTimeModel] = [SolarTimeModel.noaa],
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = VERBOSE_LEVEL_DEFAULT,
    validate_output: bool = VALIDATE_OUTPUT_DEFAULT,
) -> Dict:
    """Calculates the solar time using all models and returns the results in a table.

    Parameters
    ----------
    longitude : Longitude
        Observer longitude.
    timestamps : DatetimeIndex
        Timestamps for the evaluation grid.
    timezone : ZoneInfo
        Local timezone for solar time conversions.
    solar_time_models : list of SolarTimeModel, optional
        Models to evaluate (default: NOAA only).
    dtype : str, optional
        Array dtype.
    array_backend : str, optional
        Array backend identifier.
    verbose : int, optional
        Verbosity level.
    log : int, optional
        Logging level.
    validate_output : bool, optional
        Whether to validate model outputs.

    Returns
    -------
    dict
        Nested overview keyed by model name with timing algorithm, solar time
        series, and unit metadata.
    """
    results = {}
    # solar_time_models = select_models(SolarTimeModel, solar_time_model)  # Using a callback fails!
    for solar_time_model in solar_time_models:
        if (
            solar_time_model != SolarTimeModel.all
        ):  # ignore 'all' in the enumeration
            solar_time_series = model_solar_time_series(
                longitude=longitude,
                timestamps=timestamps,
                timezone=timezone,
                solar_time_model=solar_time_model,
                dtype=dtype,
                array_backend=array_backend,
                verbose=verbose,
                log=log,
                validate_output=validate_output,
            )
            solar_time_model_overview = {
                solar_time_model.name: {
                    TIME_ALGORITHM_NAME: (
                        solar_time_model.value if solar_time_model else NOT_AVAILABLE
                    ),
                    SOLAR_TIME_NAME: (
                        solar_time_series if solar_time_series else NOT_AVAILABLE
                    ),
                    UNITS_COLUMN_NAME: MINUTES,
                }
            }
            results = results | solar_time_model_overview

    return results
