"""Location timezone and irradiance time-offset helpers for TMY/EPW."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from timezonefinder import TimezoneFinder
from xarray import DataArray

_TIMEZONE_FINDER = TimezoneFinder()

from pvgis.api.series.open import read_data_array_or_set, select_coordinates

DEFAULT_IRRADIANCE_TIME_OFFSET_HOURS = 0.0


def _scalar_to_hours(value) -> float:
    """Convert a scalar timedelta or numeric value to hours."""
    scalar = np.asarray(value).reshape(-1)[0]
    if isinstance(scalar, np.timedelta64):
        return float(scalar / np.timedelta64(1, "h"))
    if hasattr(scalar, "total_seconds"):
        return float(scalar.total_seconds() / 3600.0)
    return float(scalar)


def resolve_irradiance_time_offset_hours(
    irradiance_time_offset: (
        float | Path | DataArray
    ) = DEFAULT_IRRADIANCE_TIME_OFFSET_HOURS,
    *,
    longitude: float | None = None,
    latitude: float | None = None,
    variable: str | None = None,
    neighbor_lookup: str | None = "nearest",
    verbose: int = 0,
) -> float:
    """Resolve irradiance time offset in hours from a float or NetCDF path.

    A numeric value is returned as-is (hours). A path or DataArray is sampled at
    ``(longitude, latitude)``; timedelta values are converted to hours.
    """
    if isinstance(irradiance_time_offset, (int, float, np.floating)):
        return float(irradiance_time_offset)

    if isinstance(irradiance_time_offset, (str, Path)):
        path = Path(irradiance_time_offset)
        data = read_data_array_or_set(path, verbose=verbose)
        if isinstance(data, DataArray):
            offset_array = data
        else:
            if variable is not None:
                if variable not in data.data_vars:
                    raise ValueError(
                        f"Irradiance time offset variable {variable!r} not found in "
                        f"{path}. Available: {list(data.data_vars)}"
                    )
                offset_array = data[variable]
            elif len(data.data_vars) == 1:
                offset_array = data[next(iter(data.data_vars))]
            else:
                raise ValueError(
                    f"Irradiance time offset file {path} has multiple variables "
                    f"{list(data.data_vars)}; pass variable= to select one."
                )
    elif isinstance(irradiance_time_offset, DataArray):
        offset_array = irradiance_time_offset
    else:
        raise TypeError(
            "irradiance_time_offset must be a float (hours), a NetCDF path, "
            f"or a DataArray; got {type(irradiance_time_offset)!r}."
        )

    if longitude is not None and latitude is not None:
        offset_array = select_coordinates(
            offset_array,
            longitude=longitude,
            latitude=latitude,
            method=neighbor_lookup,
            verbose=verbose,
        )

    return _scalar_to_hours(offset_array.values)


def calculate_timezone_offset_from_longitude(longitude: float) -> float:
    """Approximate standard-time zone offset in hours."""
    return round(longitude / 15.0)


@lru_cache(maxsize=1024)
def timezone_name_from_location(*, longitude: float, latitude: float) -> str | None:
    """Resolve IANA timezone name for a location, if available."""
    return _TIMEZONE_FINDER.timezone_at(lat=float(latitude), lng=float(longitude))


def calculate_standard_timezone_offset_from_location(
    *,
    longitude: float,
    latitude: float,
    reference_year: int,
) -> float:
    """Return location-based standard-time offset in hours.

    The offset is evaluated at noon on 1 January to avoid daylight-saving time.
    Falls back to longitude approximation if no timezone can be resolved.
    """
    timezone_name = timezone_name_from_location(
        longitude=longitude,
        latitude=latitude,
    )
    if timezone_name is None:
        return calculate_timezone_offset_from_longitude(longitude)
    local_zone = ZoneInfo(timezone_name)
    standard_time = pd.Timestamp(reference_year, 1, 1, 12, tz=local_zone)
    offset = standard_time.utcoffset()
    if offset is None:
        return calculate_timezone_offset_from_longitude(longitude)
    return float(offset.total_seconds() / 3600.0)


def convert_timestamps_to_local_timezone(
    timestamps: pd.DatetimeIndex,
    *,
    longitude: float,
    latitude: float,
) -> pd.DatetimeIndex:
    """Convert timestamps to location local timezone.

    Naive timestamps are interpreted as UTC before conversion.
    If timezone cannot be resolved, returns the original timestamps unchanged.
    """
    timezone_name = timezone_name_from_location(
        longitude=longitude,
        latitude=latitude,
    )
    if timezone_name is None:
        return timestamps
    local_zone = ZoneInfo(timezone_name)
    if timestamps.tz is None:
        return timestamps.tz_localize("UTC").tz_convert(local_zone)
    return timestamps.tz_convert(local_zone)
