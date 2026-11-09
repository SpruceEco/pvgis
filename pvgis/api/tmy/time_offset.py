"""Location timezone and irradiance time-offset helpers for TMY/EPW."""

from __future__ import annotations

from functools import lru_cache
from zoneinfo import ZoneInfo

import pandas as pd
from timezonefinder import TimezoneFinder

_TIMEZONE_FINDER = TimezoneFinder()

from pvgis.api.datetime.time_offset import (
    DEFAULT_TIME_OFFSET_HOURS as DEFAULT_IRRADIANCE_TIME_OFFSET_HOURS,
    resolve_time_offset_hours as resolve_irradiance_time_offset_hours,
)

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
