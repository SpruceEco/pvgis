"""Assemble the hourly series published for every TMY weighting scheme."""

from __future__ import annotations

from typing import Mapping

import numpy as np
from xarray import DataArray

from pvgis.algorithms.tmy.assemble import (
    assemble_typical_meteorological_year,
    name_tmy_series,
)
from pvgis.algorithms.tmy.weighting_scheme_model import (
    FIXED_TMY_OUTPUT_VARIABLES,
    MeteorologicalVariable,
)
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
    elevation: float,
) -> dict[MeteorologicalVariable, dict]:
    """Return the fixed hourly series for every weighting scheme.

    Month selection is unchanged. A series that was already assembled for the
    score is reused. Diffuse horizontal irradiance is global minus direct
    horizontal, floored at zero. Wind direction is included when a source
    series is present.
    """
    template = next(iter(tmy_results.values()))
    published: dict[MeteorologicalVariable, dict] = {}

    def store(variable: MeteorologicalVariable, series: DataArray) -> None:
        published[variable] = _pack_series(series, template, variable)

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
    diffuse = global_horizontal.copy(
        data=np.maximum(
            np.asarray(global_horizontal.values, dtype=float)
            - np.asarray(direct_horizontal.values, dtype=float),
            0.0,
        )
    )
    store(MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE, diffuse)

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
        store(
            MeteorologicalVariable.SURFACE_PRESSURE,
            _constant_like(
                temperature,
                calculate_surface_pressure_from_elevation(elevation),
                MeteorologicalVariable.SURFACE_PRESSURE.value,
            ),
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
        store(
            MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS,
            name_tmy_series(
                temperature.copy(data=longwave),
                MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS.value,
            ),
        )

    return {
        variable: published[variable]
        for variable in FIXED_TMY_OUTPUT_VARIABLES
        if variable in published
    }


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


def _pack_series(
    series: DataArray,
    template: dict,
    variable: MeteorologicalVariable,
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
