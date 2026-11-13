import pvlib
from pandas import DatetimeIndex

from pvgis import SolarDeclination
from pvgis.core.caching import custom_cached
from pvgis.constants import RADIANS
from pvgis.validation.functions import (
    CalculateSolarDeclinationSeriesPVLIBInput,
    validate_with_pydantic,
)


@custom_cached
@validate_with_pydantic(CalculateSolarDeclinationSeriesPVLIBInput)
def calculate_solar_declination_series_pvlib(
    timestamps: DatetimeIndex,
) -> SolarDeclination:
    """Calculate the solar declination in radians"""
    days_of_year = timestamps.day_of_year
    solar_declination_series = pvlib.solarposition.declination_spencer71(days_of_year)
    # solar_declination = pvlib.solarposition.declination_spencer71(doy)
    # if (
    #         not isfinite(solar_declination.degrees)
    #         or not solar_declination.min_degrees <= solar_declination.degrees <= solar_declination.max_degrees
    # ):
    #         raise ValueError(
    #         f"The calculated solar declination angle {solar_declination.degrees} is out of the expected range\
    #         [{solar_declination.min_degrees}, {solar_declination.max_degrees}] degrees"
    #         )
    return SolarDeclination(
        value=solar_declination_series.values,
        unit=RADIANS,
        position_algorithm="pvlib (Spencer, 1971)",
        timing_algorithm="pvlib",
    )
