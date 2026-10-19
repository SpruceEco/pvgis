"""Convert ISO meteorological variable mappings for legacy PVGIS TMY."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

from xarray import DataArray, Dataset

from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
)
from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable


STANDARD_TO_LEGACY_VARIABLE: dict[
    MeteorologicalVariable, PvgisLegacyMeteorologicalVariable
] = {
    MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: (
        PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE
    ),
    MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: (
        PvgisLegacyMeteorologicalVariable.MEAN_RELATIVE_HUMIDITY
    ),
    MeteorologicalVariable.MEAN_WIND_SPEED: (
        PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED
    ),
    MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: (
        PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
    ),
    MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: (
        # Legacy beam coefficient series (horizontal beam / SID), not true DNI.
        PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT
    ),
    MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: (
        PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE
    ),
}


def convert_meteorological_time_series_to_legacy(
    meteorological_time_series: Mapping[
        MeteorologicalVariable, Path | DataArray | Dataset
    ],
    data_variables: Mapping[MeteorologicalVariable, str | None] | None = None,
) -> tuple[
    dict[PvgisLegacyMeteorologicalVariable, Path | DataArray | Dataset],
    dict[PvgisLegacyMeteorologicalVariable, str | None],
]:
    """Map ISO meteorological variable keys to legacy PVGIS variable keys."""
    legacy_time_series: dict[
        PvgisLegacyMeteorologicalVariable, Path | DataArray | Dataset
    ] = {}
    legacy_data_variables: dict[PvgisLegacyMeteorologicalVariable, str | None] = {}
    for variable, series in meteorological_time_series.items():
        legacy_variable = STANDARD_TO_LEGACY_VARIABLE.get(variable)
        if legacy_variable is None:
            continue
        legacy_time_series[legacy_variable] = series
        if data_variables is not None and variable in data_variables:
            legacy_data_variables[legacy_variable] = data_variables[variable]
    return legacy_time_series, legacy_data_variables
