"""Assemble the hourly series published for every TMY weighting scheme."""

from __future__ import annotations

from typing import Mapping

import numpy as np
from pandas import DatetimeIndex
from xarray import DataArray

from pvgis import Latitude, Longitude
from pvgis.algorithms.tmy.assemble import (
    assemble_typical_meteorological_year,
    name_tmy_series,
)
from pvgis.algorithms.tmy.weighting_scheme_model import (
    FIXED_TMY_OUTPUT_VARIABLES,
    MeteorologicalVariable,
)
from pvgis.algorithms.pvgis.direct.normal_from_horizontal import (
    calculate_direct_normal_from_horizontal_irradiance_series_pvgis,
)
from pvgis.api.datetime.timezone import ZONEINFO_UTC
from pvgis.api.position.altitude import model_solar_altitude_series
from pvgis.api.tmy.meteorology import (
    calculate_dew_point_temperature_from_relative_humidity,
    calculate_surface_pressure_from_elevation,
    calculate_surface_thermal_radiation_downwards_from_meteorology,
)
from pvgis.constants import (
    FINKELSTEIN_SCHAEFER_COLUMN_NAME,
    RANKED_COLUMN_NAME,
    SOURCE_YEARS_COLUMN_NAME,
    TMY_COLUMN_NAME,
    TYPICAL_MONTHS_COLUMN_NAME,
)

_REUSED_FROM_SELECTION = frozenset(
    {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
        MeteorologicalVariable.MEAN_WIND_SPEED,
        MeteorologicalVariable.SURFACE_PRESSURE,
        MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE,
    }
)


def assemble_on_typical_months(
    source: DataArray,
    template: dict,
) -> DataArray:
    """Copy one series onto the months already chosen for the TMY."""
    reference = template.get(RANKED_COLUMN_NAME)
    if reference is None:
        reference = template[FINKELSTEIN_SCHAEFER_COLUMN_NAME]
    assembled = assemble_typical_meteorological_year(
        source,
        template[TYPICAL_MONTHS_COLUMN_NAME],
        reference,
        use_source_year_calendar=True,
    )
    return assembled


def attach_fixed_tmy_output(
    tmy_results: dict[MeteorologicalVariable, dict],
    sources: Mapping[MeteorologicalVariable, DataArray],
    *,
    longitude: float,
    latitude: float,
    elevation: float,
) -> tuple[
    dict[MeteorologicalVariable, dict],
    dict[MeteorologicalVariable, dict],
    DataArray,
]:
    """Return fixed hourly series, empty conversion details, and solar altitude.

    Assembles series onto the months already selected. Does not smooth joins;
    callers apply ISO 15927-4 8 h + 8 h smoothing after month selection (skip
    solar radiation). Scored series that are also in the fixed set are reused.
    Fixed irradiance order is GHI, BHI (horizontal beam), DHI, then BNI
    (direct normal from BHI with the PVGIS solar geometry). Diffuse is
    ``max(GHI − BHI, 0)``. Wind direction is included when a source series is
    present.

    The second return value is kept for call-site compatibility (now empty; BHI
    is in the fixed set). The third is solar altitude in radians from the same
    geometry used for BNI, for ``-vvv`` hourly output; units follow ``--aou``.
    """
    template = next(iter(tmy_results.values()))
    published: dict[MeteorologicalVariable, dict] = {}

    def store(
        variable: MeteorologicalVariable,
        series: DataArray,
        *,
        input_series: DataArray | None = None,
    ) -> None:
        # Keep the multi-year input for year plots (grey background series).
        background = input_series
        if background is None and variable in tmy_results:
            background = tmy_results[variable].get(variable)
        if background is None:
            background = sources.get(variable)
        published[variable] = _pack_series(
            series, template, variable, input_series=background
        )

    for variable in (
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
        MeteorologicalVariable.MEAN_WIND_SPEED,
    ):
        store(variable, _series_for(variable, tmy_results, sources, template))

    direct_horizontal = _assembled_source(
        sources[MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE],
        template,
        MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE,
    )
    store(MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE, direct_horizontal)

    global_horizontal = published[MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE][
        TMY_COLUMN_NAME
    ]
    # Multi-year grey backdrop: prefer a loaded DHI source, else GHI − BHI.
    diffuse_background = sources.get(
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE
    )
    if diffuse_background is None:
        global_background = published[
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
        ].get(MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE)
        if global_background is None:
            global_background = sources.get(
                MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
            )
        direct_background = sources.get(
            MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE
        )
        if global_background is not None and direct_background is not None:
            diffuse_background = name_tmy_series(
                (global_background - direct_background).clip(min=0),
                MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE.value,
            )
    store(
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE,
        global_horizontal.copy(
            data=np.maximum(
                np.asarray(global_horizontal.values, dtype=float)
                - np.asarray(direct_horizontal.values, dtype=float),
                0.0,
            )
        ),
        input_series=diffuse_background,
    )

    solar_altitude_series = model_solar_altitude_series(
        longitude=Longitude(value=longitude, unit="degrees"),
        latitude=Latitude(value=latitude, unit="degrees"),
        timestamps=DatetimeIndex(direct_horizontal.get_index("time")),
        timezone=ZONEINFO_UTC,
    )
    solar_altitude = _values_on_tmy_index(
        direct_horizontal,
        solar_altitude_series.value,
        "solar_altitude",
    )
    # Multi-year grey backdrop: prefer selection/source DNI, else BHI → DNI.
    direct_normal_background = None
    if MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE in tmy_results:
        direct_normal_background = tmy_results[
            MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE
        ].get(MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE)
    if direct_normal_background is None:
        direct_normal_background = sources.get(
            MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE
        )
    if direct_normal_background is None:
        direct_background = sources.get(
            MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE
        )
        if direct_background is not None:
            solar_altitude_background = model_solar_altitude_series(
                longitude=Longitude(value=longitude, unit="degrees"),
                latitude=Latitude(value=latitude, unit="degrees"),
                timestamps=DatetimeIndex(direct_background.get_index("time")),
                timezone=ZONEINFO_UTC,
            )
            direct_normal_background = name_tmy_series(
                direct_background.copy(
                    data=calculate_direct_normal_from_horizontal_irradiance_series_pvgis(
                        direct_horizontal_irradiance=np.asarray(
                            direct_background.values, dtype=float
                        ),
                        solar_altitude_series=solar_altitude_background,
                        verbose=0,
                        log=0,
                    ).value,
                ),
                MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE.value,
            )
    store(
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
        _values_on_tmy_index(
            direct_horizontal,
            calculate_direct_normal_from_horizontal_irradiance_series_pvgis(
                direct_horizontal_irradiance=np.asarray(
                    direct_horizontal.values, dtype=float
                ),
                solar_altitude_series=solar_altitude_series,
                verbose=0,
                log=0,
            ).value,
            MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE.value,
        ),
        input_series=direct_normal_background,
    )

    conversion_details: dict[MeteorologicalVariable, dict] = {}

    if MeteorologicalVariable.WIND_DIRECTION in sources:
        store(
            MeteorologicalVariable.WIND_DIRECTION,
            _assembled_source(
                sources[MeteorologicalVariable.WIND_DIRECTION],
                template,
                MeteorologicalVariable.WIND_DIRECTION,
            ),
        )

    temperature = published[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE][
        TMY_COLUMN_NAME
    ]
    temperature_background = published[
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE
    ].get(MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE)
    if temperature_background is None:
        temperature_background = sources.get(
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE
        )
    if (
        MeteorologicalVariable.SURFACE_PRESSURE in tmy_results
        or MeteorologicalVariable.SURFACE_PRESSURE in sources
    ):
        store(
            MeteorologicalVariable.SURFACE_PRESSURE,
            _series_for(
                MeteorologicalVariable.SURFACE_PRESSURE,
                tmy_results,
                sources,
                template,
            ),
        )
    else:
        pressure_value = calculate_surface_pressure_from_elevation(elevation)
        pressure_background = None
        pressure_template = temperature_background
        if pressure_template is None:
            pressure_template = sources.get(
                MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE
            )
        if pressure_template is not None:
            pressure_background = _constant_like(
                pressure_template,
                pressure_value,
                MeteorologicalVariable.SURFACE_PRESSURE.value,
            )
        store(
            MeteorologicalVariable.SURFACE_PRESSURE,
            _constant_like(
                temperature,
                pressure_value,
                MeteorologicalVariable.SURFACE_PRESSURE.value,
            ),
            input_series=pressure_background,
        )

    if (
        MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS in tmy_results
        or MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS in sources
    ):
        store(
            MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS,
            _series_for(
                MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS,
                tmy_results,
                sources,
                template,
            ),
        )
    else:
        dew_point = _dew_point_on_tmy_index(
            temperature,
            tmy_results,
            sources,
            template,
        )
        longwave = calculate_surface_thermal_radiation_downwards_from_meteorology(
            np.asarray(temperature.values, dtype=float),
            np.asarray(dew_point.values, dtype=float),
        )
        thermal_background = None
        if temperature_background is not None:
            dew_point_variable = MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE
            dew_point_background = None
            if dew_point_variable in tmy_results:
                dew_point_background = tmy_results[dew_point_variable].get(
                    dew_point_variable
                )
            if dew_point_background is None:
                dew_point_background = sources.get(dew_point_variable)
            if dew_point_background is None:
                humidity_variable = MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY
                humidity_background = None
                if humidity_variable in tmy_results:
                    humidity_background = tmy_results[humidity_variable].get(
                        humidity_variable
                    )
                if humidity_background is None:
                    humidity_background = sources.get(humidity_variable)
                if humidity_background is not None:
                    dew_point_background = temperature_background.copy(
                        data=calculate_dew_point_temperature_from_relative_humidity(
                            np.asarray(temperature_background.values, dtype=float),
                            np.asarray(humidity_background.values, dtype=float),
                        )
                    )
            if dew_point_background is not None:
                thermal_background = name_tmy_series(
                    temperature_background.copy(
                        data=calculate_surface_thermal_radiation_downwards_from_meteorology(
                            np.asarray(temperature_background.values, dtype=float),
                            np.asarray(dew_point_background.values, dtype=float),
                        )
                    ),
                    MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS.value,
                )
        store(
            MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS,
            name_tmy_series(
                temperature.copy(data=longwave),
                MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS.value,
            ),
            input_series=thermal_background,
        )

    fixed = {
        variable: published[variable]
        for variable in FIXED_TMY_OUTPUT_VARIABLES
        if variable in published
    }
    return fixed, conversion_details, solar_altitude


def _series_for(
    variable: MeteorologicalVariable,
    tmy_results: dict[MeteorologicalVariable, dict],
    sources: Mapping[MeteorologicalVariable, DataArray],
    template: dict,
) -> DataArray:
    if variable in _REUSED_FROM_SELECTION and variable in tmy_results:
        return tmy_results[variable][TMY_COLUMN_NAME]
    return _assembled_source(sources[variable], template, variable)


def _assembled_source(
    source: DataArray,
    template: dict,
    variable: MeteorologicalVariable,
) -> DataArray:
    return name_tmy_series(
        assemble_on_typical_months(source, template),
        variable.value,
    )


def _values_on_tmy_index(
    template: DataArray,
    values,
    name: str,
) -> DataArray:
    """Put a flat numeric series onto the assembled TMY time axis."""
    return name_tmy_series(
        template.copy(data=np.asarray(values, dtype=float).reshape(-1)),
        name,
    )


def _pack_series(
    series: DataArray,
    template: dict,
    variable: MeteorologicalVariable,
    *,
    input_series: DataArray | None = None,
) -> dict:
    if (
        variable in _REUSED_FROM_SELECTION
        and series is template.get(TMY_COLUMN_NAME)
    ):
        return template
    packed = {
        TMY_COLUMN_NAME: series,
        TYPICAL_MONTHS_COLUMN_NAME: template[TYPICAL_MONTHS_COLUMN_NAME],
        SOURCE_YEARS_COLUMN_NAME: template[SOURCE_YEARS_COLUMN_NAME],
    }
    for key in (RANKED_COLUMN_NAME, FINKELSTEIN_SCHAEFER_COLUMN_NAME):
        if key in template:
            packed[key] = template[key]
    background = input_series if input_series is not None else template.get(variable)
    if background is not None:
        packed[variable] = background
    return packed


def _constant_like(template: DataArray, value: float, name: str) -> DataArray:
    return name_tmy_series(
        template.copy(data=np.full(template.sizes["time"], value, dtype=float)),
        name,
    )


def _dew_point_on_tmy_index(
    temperature: DataArray,
    tmy_results: dict[MeteorologicalVariable, dict],
    sources: Mapping[MeteorologicalVariable, DataArray],
    template: dict,
) -> DataArray:
    dew_point_variable = MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE
    if dew_point_variable in tmy_results:
        return tmy_results[dew_point_variable][TMY_COLUMN_NAME]
    if dew_point_variable in sources:
        return _assembled_source(sources[dew_point_variable], template, dew_point_variable)

    relative_humidity = _series_for(
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY,
        tmy_results,
        sources,
        template,
    )
    dew_point = calculate_dew_point_temperature_from_relative_humidity(
        np.asarray(temperature.values, dtype=float),
        np.asarray(relative_humidity.values, dtype=float),
    )
    return temperature.copy(data=dew_point)
