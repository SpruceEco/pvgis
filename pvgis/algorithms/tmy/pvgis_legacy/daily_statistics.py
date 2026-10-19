"""Daily statistics for the legacy PVGIS ``tmy_hourly`` implementation."""

from __future__ import annotations

import numpy as np
import pandas as pd
from xarray import DataArray, Dataset

from pvgis.algorithms.tmy.pvgis_legacy.series import (
    first_calendar_year,
    series_from_location_data,
    trim_to_complete_days,
)
from pvgis.log import log_function_call


def _legacy_sequential_daily_mean(values: np.ndarray) -> np.ndarray:
    """Plain legacy daily mean from sequential 24-hour blocks."""
    hourly = trim_to_complete_days(values)
    return hourly.reshape(-1, 24).mean(axis=1)


def _legacy_conditional_radiation_daily_mean(
    beam: np.ndarray,
    diffuse: np.ndarray,
    *,
    accumulate: str,
) -> np.ndarray:
    """Replicate radiation terms from ``calculateDailyAverages``."""
    beam_hourly = trim_to_complete_days(beam)
    diffuse_hourly = trim_to_complete_days(diffuse)
    beam_daily = beam_hourly.reshape(-1, 24)
    diffuse_daily = diffuse_hourly.reshape(-1, 24)
    sunlit = diffuse_daily > 0.0
    if accumulate == "beam":
        numerator = np.where(sunlit, beam_daily + diffuse_daily, 0.0).sum(axis=1)
    elif accumulate == "diff":
        numerator = np.where(sunlit, diffuse_daily, 0.0).sum(axis=1)
    else:
        raise ValueError(f"Unsupported legacy accumulation mode: {accumulate}")
    return numerator / 24.0


def _legacy_radiation_daily_mean(
    global_horizontal_irradiance: DataArray | Dataset,
    diffuse_horizontal_irradiance: DataArray | Dataset,
    *,
    accumulate: str,
) -> pd.Series:
    ghi = series_from_location_data(global_horizontal_irradiance)
    diffuse = series_from_location_data(diffuse_horizontal_irradiance)
    daily_values = _legacy_conditional_radiation_daily_mean(
        np.asarray(ghi.values - diffuse.values, dtype=float),
        np.asarray(diffuse.values, dtype=float),
        accumulate=accumulate,
    )
    timestamps = pd.DatetimeIndex(ghi.time.values)
    day_index = pd.DatetimeIndex(timestamps[: len(daily_values) * 24 : 24]).normalize()
    return pd.Series(daily_values, index=day_index)


@log_function_call
def calculate_pvgis_legacy_daily_beam_coefficient(
    global_horizontal_irradiance: DataArray | Dataset,
    diffuse_horizontal_irradiance: DataArray | Dataset,
) -> pd.Series:
    """Daily beam coefficient used by legacy ISO/PV FS (GHI when DHI > 0) / 24."""
    return _legacy_radiation_daily_mean(
        global_horizontal_irradiance,
        diffuse_horizontal_irradiance,
        accumulate="beam",
    )


@log_function_call
def calculate_pvgis_legacy_daily_diff_coefficient(
    global_horizontal_irradiance: DataArray | Dataset,
    diffuse_horizontal_irradiance: DataArray | Dataset,
) -> pd.Series:
    """Daily diffuse coefficient used by legacy PV FS (DHI when DHI > 0) / 24."""
    return _legacy_radiation_daily_mean(
        global_horizontal_irradiance,
        diffuse_horizontal_irradiance,
        accumulate="diff",
    )


def legacy_daily_time_index(
    location_series_data_array: DataArray | Dataset,
    num_daily_values: int,
) -> pd.DatetimeIndex:
    """Calendar day index for legacy sequential daily blocks."""
    data_array = series_from_location_data(location_series_data_array)
    timestamps = pd.DatetimeIndex(data_array.time.values)
    return pd.DatetimeIndex(timestamps[: num_daily_values * 24 : 24]).normalize()


@log_function_call
def calculate_pvgis_legacy_sequential_daily_values(
    location_series_data_array: DataArray | Dataset,
) -> np.ndarray:
    """Sequential daily means matching ``calculateDailyAverages`` for scalar variables."""
    data_array = series_from_location_data(location_series_data_array)
    return _legacy_sequential_daily_mean(np.asarray(data_array.values, dtype=float))


@log_function_call
def calculate_pvgis_legacy_daily_mean(
    location_series_data_array: DataArray | Dataset,
) -> pd.Series:
    """Plain legacy daily mean (temperature, relative humidity, wind)."""
    data_array = series_from_location_data(location_series_data_array)
    daily_values = _legacy_sequential_daily_mean(np.asarray(data_array.values, dtype=float))
    return pd.Series(
        daily_values,
        index=legacy_daily_time_index(location_series_data_array, len(daily_values)),
    )


def legacy_start_year_from_series(
    location_series_data_array: DataArray | Dataset,
) -> int:
    """First calendar year for a legacy hourly series."""
    return first_calendar_year(
        series_from_location_data(location_series_data_array).time.values
    )
