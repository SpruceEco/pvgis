"""Shared helpers for legacy ``tmy_hourly`` time-series inputs."""

from __future__ import annotations

import numpy as np
import pandas as pd
from xarray import DataArray, Dataset


def series_from_location_data(
    location_series_data_array: DataArray | Dataset,
) -> DataArray:
    """Return the primary data variable from a location series."""
    if isinstance(location_series_data_array, DataArray):
        return location_series_data_array
    if not location_series_data_array.data_vars:
        raise ValueError("Dataset has no data variables.")
    variable_name = next(iter(location_series_data_array.data_vars))
    return location_series_data_array[variable_name]


def first_calendar_year(time_values) -> int:
    """Return the calendar year of the first timestamp."""
    return int(pd.DatetimeIndex(time_values).year[0])


def trim_to_complete_days(values: np.ndarray) -> np.ndarray:
    """Trim hourly values to an integer number of 24-hour blocks."""
    num_complete_hours = (len(values) // 24) * 24
    if num_complete_hours == 0:
        raise ValueError("Hourly legacy inputs must contain at least one full day.")
    return np.asarray(values[:num_complete_hours], dtype=float)
