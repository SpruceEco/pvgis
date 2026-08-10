"""API wrapper for legacy PVGIS Finkelstein-Schafer statistics."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
from pandas import DatetimeIndex, Series, Timestamp
from xarray import DataArray, Dataset

from pvgis.algorithms.tmy.pvgis_legacy.finkelstein_schafer import (
    calculate_weighted_pvgis_legacy_finkelstein_schafer_statistics,
)
from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
)
from pvgis.api.series.models import MethodForInexactMatches
from pvgis.api.series.select import select_time_series
from pvgis.constants import (
    IN_MEMORY_FLAG_DEFAULT,
    MASK_AND_SCALE_FLAG_DEFAULT,
    NEIGHBOR_LOOKUP_DEFAULT,
    TOLERANCE_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
)
from pvgis.log import log_function_call


@log_function_call
def model_pvgis_legacy_finkelstein_schafer_statistics(
    time_series: Path | DataArray | Dataset,
    meteorological_variable: PvgisLegacyMeteorologicalVariable,
    longitude: float,
    latitude: float,
    timestamps: Timestamp | DatetimeIndex = Timestamp.now(),
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    variable_name_as_suffix: bool = True,
    neighbor_lookup: MethodForInexactMatches = NEIGHBOR_LOOKUP_DEFAULT,  # type: ignore[assignment]
    tolerance: float | None = TOLERANCE_DEFAULT,
    mask_and_scale: bool = MASK_AND_SCALE_FLAG_DEFAULT,
    in_memory: bool = IN_MEMORY_FLAG_DEFAULT,
    weighting_scheme: PvgisLegacyWeightingScheme = PvgisLegacyWeightingScheme.ISO,
    daily_mean_series: Series | None = None,
    variable: str | None = None,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
) -> dict:
    """Wrapper API for legacy PVGIS Finkelstein-Schafer statistics."""
    if isinstance(time_series, DataArray | Dataset):
        location_series_data_array = time_series
    else:
        location_series_data_array = select_time_series(
            time_series=time_series,
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            start_time=start_time,
            end_time=end_time,
            variable=variable,
            mask_and_scale=mask_and_scale,
            neighbor_lookup=neighbor_lookup,
            tolerance=tolerance,
            in_memory=in_memory,
            variable_name_as_suffix=variable_name_as_suffix,
            verbose=verbose,
        )

    return calculate_weighted_pvgis_legacy_finkelstein_schafer_statistics(
        location_series_data_array=location_series_data_array,
        meteorological_variable=meteorological_variable,
        weighting_scheme=weighting_scheme,
        daily_mean_series=daily_mean_series,
    )
