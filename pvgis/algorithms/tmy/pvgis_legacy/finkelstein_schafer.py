"""Legacy PVGIS ``tmy_hourly`` Finkelstein-Schafer statistics."""

from __future__ import annotations

import numpy as np
import pandas as pd
from pandas import DatetimeIndex
from xarray import DataArray, Dataset

from pvgis.api.datetime.frequency import require_at_least_daily_timestamps
from pvgis.algorithms.tmy.pvgis_legacy.c_indexing import (
    calculate_legacy_finkelstein_schafer_statistics,
    legacy_num_years_for_daily_count,
)
from pvgis.algorithms.tmy.pvgis_legacy.daily_statistics import (
    calculate_pvgis_legacy_sequential_daily_values,
    legacy_daily_time_index,
    legacy_start_year_from_series,
)
from pvgis.algorithms.tmy.pvgis_legacy.series import first_calendar_year
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
    PvgisLegacyWeightingScheme,
    get_pvgis_legacy_weight,
)
from pvgis.constants import (
    DAILY_STATISTICS_COLUMN_NAME,
    FINKELSTEIN_SCHAEFER_COLUMN_NAME,
    FINKELSTEIN_SCHAEFER_METHOD_COLUMN_NAME,
    RANKED_COLUMN_NAME,
    WEIGHTED_COLUMN_NAME,
    WEIGHTING_SCHEME_COLUMN_NAME,
    WEIGHTING_VARIABLE_COLUMN_NAME,
    WEIGHTS_COLUMN_NAME,
)
from pvgis.log import log_function_call


def _resolve_legacy_daily_inputs(
    location_series_data_array: DataArray | Dataset | None,
    *,
    daily_mean_series: pd.Series | None,
    start_year: int | None,
) -> tuple[np.ndarray, int, pd.DatetimeIndex | None]:
    if daily_mean_series is None:
        if location_series_data_array is None:
            raise ValueError(
                "Either hourly location data or a precomputed daily mean series is required."
            )
        require_at_least_daily_timestamps(
            DatetimeIndex(location_series_data_array.get_index("time")),
            context="legacy TMY input series",
        )
        daily_values = calculate_pvgis_legacy_sequential_daily_values(
            location_series_data_array
        )
        resolved_start_year = (
            start_year
            if start_year is not None
            else legacy_start_year_from_series(location_series_data_array)
        )
        time_index = legacy_daily_time_index(
            location_series_data_array,
            len(daily_values),
        )
    else:
        daily_values = np.asarray(daily_mean_series.to_numpy(dtype=float), dtype=float)
        if start_year is not None:
            resolved_start_year = start_year
        elif isinstance(daily_mean_series.index, pd.DatetimeIndex):
            resolved_start_year = first_calendar_year(daily_mean_series.index)
        else:
            raise ValueError(
                "start_year is required when daily_mean_series has no DatetimeIndex."
            )
        time_index = (
            pd.DatetimeIndex(daily_mean_series.index)
            if isinstance(daily_mean_series.index, pd.DatetimeIndex)
            else None
        )
    return daily_values, resolved_start_year, time_index


def _legacy_daily_statistics_dataset(
    daily_values: np.ndarray,
    *,
    time_index: pd.DatetimeIndex | None,
) -> Dataset:
    if time_index is not None:
        return Dataset(
            {"mean": (["time"], daily_values)},
            coords={"time": time_index},
        )
    return Dataset(
        {"mean": (["day"], daily_values)},
        coords={"day": np.arange(len(daily_values))},
    )


@log_function_call
def calculate_pvgis_finkelstein_schafer_statistics(
    location_series_data_array: DataArray | Dataset | None,
    *,
    daily_mean_series: pd.Series | None = None,
    start_year: int | None = None,
) -> tuple[DataArray, Dataset]:
    """Calculate the legacy PVGIS ``tmy_hourly`` Finkelstein-Schafer statistic.

    Daily values are indexed sequentially (24-hour blocks) using the same
    day layout as ``calculateDailyAverages`` in C. The extra day after
    February follows the calendar year in both the pooled month and the
    single-year month.
    """
    daily_values, resolved_start_year, time_index = _resolve_legacy_daily_inputs(
        location_series_data_array,
        daily_mean_series=daily_mean_series,
        start_year=start_year,
    )
    num_years = legacy_num_years_for_daily_count(resolved_start_year, len(daily_values))
    statistic, years = calculate_legacy_finkelstein_schafer_statistics(
        daily_values,
        start_year=resolved_start_year,
        num_years=num_years,
    )
    daily_statistics = _legacy_daily_statistics_dataset(
        daily_values,
        time_index=time_index,
    )
    finkelstein_schafer_statistic = DataArray(
        statistic,
        coords={"year": years, "month": np.arange(1, 13)},
        dims=["year", "month"],
        name="finkelstein_schafer_statistic",
    )
    return finkelstein_schafer_statistic, daily_statistics


@log_function_call
def calculate_weighted_pvgis_legacy_finkelstein_schafer_statistics(
    location_series_data_array: DataArray | Dataset,
    meteorological_variable: PvgisLegacyMeteorologicalVariable,
    weighting_scheme: PvgisLegacyWeightingScheme,
    *,
    daily_mean_series: pd.Series | None = None,
) -> dict:
    """Calculate legacy FS statistics and rank them per month."""
    finkelstein_schafer_statistic, daily_statistics = (
        calculate_pvgis_finkelstein_schafer_statistics(
            location_series_data_array,
            daily_mean_series=daily_mean_series,
        )
    )
    weight = get_pvgis_legacy_weight(weighting_scheme, meteorological_variable)
    ranked_finkelstein_schafer_statistic = finkelstein_schafer_statistic.rank(
        dim="year",
        keep_attrs=True,
    )

    return {
        FINKELSTEIN_SCHAEFER_METHOD_COLUMN_NAME: "PVGIS-legacy-sorted",
        RANKED_COLUMN_NAME: ranked_finkelstein_schafer_statistic,
        WEIGHTED_COLUMN_NAME: finkelstein_schafer_statistic,
        WEIGHTS_COLUMN_NAME: weight,
        WEIGHTING_SCHEME_COLUMN_NAME: weighting_scheme,
        WEIGHTING_VARIABLE_COLUMN_NAME: meteorological_variable,
        FINKELSTEIN_SCHAEFER_COLUMN_NAME: finkelstein_schafer_statistic,
        DAILY_STATISTICS_COLUMN_NAME: daily_statistics,
    }
