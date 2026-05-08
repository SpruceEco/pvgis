"""Degree days API: heating/cooling degree days with optional output unit (C/F/K).

Input (temperature series and thresholds) is always in Celsius. The core algorithm
runs in Celsius. This module converts only the results to the requested output unit.
"""

from __future__ import annotations
from devtools import debug

import numpy as np
from pandas import DatetimeIndex
from pvgis.constants import (
    COOLING_CUTOFF_DEFAULT,
    COOLING_THRESHOLD_DEFAULT,
    HEATING_CUTOFF_DEFAULT,
    HEATING_THRESHOLD_DEFAULT,
    LOG_LEVEL_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
    HASH_AFTER_THIS_VERBOSITY_LEVEL,
    FINGERPRINT_FLAG_DEFAULT,
    FINGERPRINT_COLUMN_NAME,
    ROUNDING_PLACES_DEFAULT,
    ROUNDING_PLACES_DEFAULT_FOR_FINGERPRINT,
)
from pvgis.core.hashing import generate_hash
from pvgis.algorithms.degree_days.degree_days import (
    calculate_degree_days as _calculate_degree_days,
)
from pvgis.algorithms.degree_days.models import (
    DegreeDaysMode,
    PeriodForDegreeDays,
    TemperatureUnit,
)
from pvgis.log import log_data_fingerprint, log_function_call
from pvgis.api.utilities.conversions import (
    celsius_to_fahrenheit,
    celsius_to_kelvin,
)
from pvgis.api.meteorological.helpers import normalize_unit


@log_function_call
def calculate_degree_days(
    temperature_series: np.ndarray,
    timestamps: DatetimeIndex,
    *,
    mode: DegreeDaysMode = DegreeDaysMode.ALL,
    period: PeriodForDegreeDays = PeriodForDegreeDays.MONTHLY,
    temperature_output_unit: TemperatureUnit | str = TemperatureUnit.CELSIUS,
    heating_threshold: float = HEATING_THRESHOLD_DEFAULT,
    cooling_threshold: float = COOLING_THRESHOLD_DEFAULT,
    heating_cutoff: float = HEATING_CUTOFF_DEFAULT,
    cooling_cutoff: float = COOLING_CUTOFF_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    fingerprint: bool = FINGERPRINT_FLAG_DEFAULT,
    rounding_places: int = ROUNDING_PLACES_DEFAULT,
):
    """Compute heating and/or cooling degree days and associated statistics.

    The input temperature series and all threshold/cutoff values are interpreted
    in Celsius and the core algorithm runs in Celsius. The results are then
    converted to the requested ``temperature_output_unit`` for reporting.

    Parameters
    ----------
    temperature_series : np.ndarray
        Temperature time series in Celsius.
    timestamps : DatetimeIndex
        Time index aligned with ``temperature_series``.
    mode : DegreeDaysMode, optional
        Which degree days to compute (heating, cooling, or both).
        Default is ``DegreeDaysMode.ALL``.
    period : PeriodForDegreeDays, optional
        Aggregation period for the results (daily, weekly, monthly, or yearly).
        Default is ``PeriodForDegreeDays.MONTHLY``.
    temperature_output_unit : TemperatureUnit or str, optional
        Output temperature unit for the reported values (``"C"``, ``"F"``, or ``"K"``).
        Default is Celsius.
    heating_threshold, cooling_threshold : float, optional
        Base temperatures in Celsius used to compute heating and cooling degree days.
    heating_cutoff, cooling_cutoff : float, optional
        Upper (for heating) and lower (for cooling) cutoff temperatures in Celsius
        beyond which additional degrees are not accumulated.
    log : int, optional
        Log level used for fingerprint logging of the returned data.
    verbose : int, optional
        Verbosity level; if higher than ``HASH_AFTER_THIS_VERBOSITY_LEVEL``, local
        variables are printed via ``devtools.debug``.

    Returns
    -------
    dict
        A dictionary with the following keys:

        - ``"heating_days"`` : dict or None
            Degree days for heating, keyed by aggregation period, in the
            requested ``temperature_output_unit`` (or Celsius-equivalent values
            when ``temperature_output_unit == "K"``).
        - ``"cooling_days"`` : dict or None
            Degree days for cooling, keyed by aggregation period, in the
            requested ``temperature_output_unit`` (or Celsius-equivalent values
            when ``temperature_output_unit == "K"``).
        - ``"average_temperature"`` : dict
            Mean temperature per aggregation period in the requested
            ``temperature_output_unit``.
        - ``"average_heating_days"`` : float or None
            Average heating degree days over all periods, same convention as
            ``"heating_days"`` for units.
        - ``"average_cooling_days"`` : float or None
            Average cooling degree days over all periods, same convention as
            ``"cooling_days"`` for units.
        - ``"mean_temperature"`` : float or None
            Mean temperature over all periods in the requested
            ``temperature_output_unit``.
        - ``"temperature_output_units"`` : str
            Normalized temperature unit code used for the output (``"C"``,
            ``"F"``, or ``"K"``).
    """
    unit_value = normalize_unit(temperature_output_unit)

    # Algorithm always in Celsius
    result = _calculate_degree_days(
        temperature_series=temperature_series,
        timestamps=timestamps,
        mode=mode,
        period=period,
        heating_threshold=heating_threshold,
        cooling_threshold=cooling_threshold,
        heating_cutoff=heating_cutoff,
        cooling_cutoff=cooling_cutoff,
        log=log,
        verbose=verbose,
        rounding_places=rounding_places,
    )
    heating_days = result["heating_days"]
    cooling_days = result["cooling_days"]
    average_temperature_per_period = result["average_temperature_per_period"]
    averages_over_periods = result["averages_over_periods"]

    # Convert results from Celsius to requested unit
    if unit_value == "F":
        if heating_days is not None:
            heating_days = {
                k: round(celsius_to_fahrenheit(v), rounding_places)
                for k, v in heating_days.items()
            }
        if cooling_days is not None:
            cooling_days = {
                k: round(celsius_to_fahrenheit(v), rounding_places)
                for k, v in cooling_days.items()
            }
        average_temperature = {
            k: round(celsius_to_fahrenheit(v), rounding_places)
            for k, v in average_temperature_per_period.items()
        }
        average_heating_days = (
            round(
                celsius_to_fahrenheit(averages_over_periods["average_heating_days"]),
                rounding_places,
            )
            if averages_over_periods["average_heating_days"] is not None
            else None
        )
        average_cooling_days = (
            round(
                celsius_to_fahrenheit(averages_over_periods["average_cooling_days"]),
                rounding_places,
            )
            if averages_over_periods["average_cooling_days"] is not None
            else None
        )
        mean_temperature = (
            round(
                celsius_to_fahrenheit(averages_over_periods["average_temperature"]),
                rounding_places,
            )
            if averages_over_periods["average_temperature"] is not None
            else None
        )
    elif unit_value == "K":
        if heating_days is not None:
            heating_days = {
                k: round(celsius_to_kelvin(v), rounding_places)
                for k, v in heating_days.items()
            }
        if cooling_days is not None:
            cooling_days = {
                k: round(celsius_to_kelvin(v), rounding_places)
                for k, v in cooling_days.items()
            }
        average_temperature = {
            k: round(celsius_to_kelvin(v), rounding_places)
            for k, v in average_temperature_per_period.items()
        }
        average_heating_days = (
            round(float(averages_over_periods["average_heating_days"]), rounding_places)
            if averages_over_periods["average_heating_days"] is not None
            else None
        )
        average_cooling_days = (
            round(float(averages_over_periods["average_cooling_days"]), rounding_places)
            if averages_over_periods["average_cooling_days"] is not None
            else None
        )
        mean_temperature = (
            round(
                celsius_to_kelvin(averages_over_periods["average_temperature"]),
                rounding_places,
            )
            if averages_over_periods["average_temperature"] is not None
            else None
        )
    else:
        if heating_days is not None:
            heating_days = {
                k: round(float(v), rounding_places) for k, v in heating_days.items()
            }
        if cooling_days is not None:
            cooling_days = {
                k: round(float(v), rounding_places) for k, v in cooling_days.items()
            }
        average_temperature = {
            k: round(float(v), rounding_places)
            for k, v in average_temperature_per_period.items()
        }
        average_heating_days = (
            round(float(averages_over_periods["average_heating_days"]), rounding_places)
            if averages_over_periods["average_heating_days"] is not None
            else None
        )
        average_cooling_days = (
            round(float(averages_over_periods["average_cooling_days"]), rounding_places)
            if averages_over_periods["average_cooling_days"] is not None
            else None
        )
        mean_temperature = (
            round(float(averages_over_periods["average_temperature"]), rounding_places)
            if averages_over_periods["average_temperature"] is not None
            else None
        )

    degree_days = {
        "heating_days": heating_days,
        "cooling_days": cooling_days,
        "average_temperature": average_temperature,
        "average_heating_days": average_heating_days,
        "average_cooling_days": average_cooling_days,
        "mean_temperature": mean_temperature,
        "temperature_output_units": unit_value,
        **(
            {
                FINGERPRINT_COLUMN_NAME: generate_hash(
                    {
                        "heating_days": {
                            k: round(v, ROUNDING_PLACES_DEFAULT_FOR_FINGERPRINT)
                            for k, v in heating_days.items()
                        }
                        if heating_days is not None
                        else {},
                        "cooling_days": {
                            k: round(v, ROUNDING_PLACES_DEFAULT_FOR_FINGERPRINT)
                            for k, v in cooling_days.items()
                        }
                        if cooling_days is not None
                        else {},
                        "average_temperature": {
                            k: round(v, ROUNDING_PLACES_DEFAULT_FOR_FINGERPRINT)
                            for k, v in average_temperature.items()
                        },
                        "average_heating_days": round(
                            average_heating_days,
                            ROUNDING_PLACES_DEFAULT_FOR_FINGERPRINT,
                        ),
                        "average_cooling_days": round(
                            average_cooling_days,
                            ROUNDING_PLACES_DEFAULT_FOR_FINGERPRINT,
                        ),
                        "mean_temperature": round(
                            mean_temperature, ROUNDING_PLACES_DEFAULT_FOR_FINGERPRINT
                        ),
                        "temperature_output_units": unit_value,
                    }
                )
            }
            if fingerprint
            else {}
        ),
    }

    log_data_fingerprint(
        data=degree_days,
        log_level=log,
        hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
    )

    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    return degree_days
