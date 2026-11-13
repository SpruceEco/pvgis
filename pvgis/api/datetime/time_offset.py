"""Time offset applied once when a timestamp index is generated."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from xarray import DataArray

from pvgis.api.series.open import read_data_array_or_set, select_coordinates

DEFAULT_TIME_OFFSET_HOURS = 0.0
# The offset only moves the clock inside an hour: ±59:59 (mm:ss).
MAXIMUM_TIME_OFFSET = pd.Timedelta(minutes=59, seconds=59.99)


def _format_offset_mmss(offset: pd.Timedelta) -> str:
    total_seconds = int(round(offset.total_seconds()))
    sign = "-" if total_seconds < 0 else ""
    minutes, seconds = divmod(abs(total_seconds), 60)
    return f"{sign}{minutes:02d}:{seconds:02d}"


def format_time_offset_mmss(hours: float) -> str:
    """Format an offset as ``MM:SS.z``, with a sign only when it is negative.

    Examples: ``00:00.0``, ``-30:00.0``, ``10:37.6``.
    """
    total_tenths = int(round(abs(float(hours)) * 36000))
    minutes, remainder = divmod(total_tenths, 600)
    seconds = remainder / 10
    sign = "-" if hours < 0 and total_tenths else ""
    return f"{sign}{minutes:02d}:{seconds:04.1f}"


def require_time_offset_within_limit(hours: float) -> float:
    """Reject a time offset outside ±59:59 (mm:ss)."""
    offset = pd.Timedelta(hours=float(hours))
    if abs(offset) > MAXIMUM_TIME_OFFSET:
        raise ValueError(
            "Time offset must be within ±59:59 (mm:ss); "
            f"got {_format_offset_mmss(offset)}."
        )
    return float(hours)


def _scalar_to_hours(value) -> float:
    """Convert a scalar timedelta or numeric value to hours."""
    scalar = np.asarray(value).reshape(-1)[0]
    if isinstance(scalar, np.timedelta64):
        return float(scalar / np.timedelta64(1, "h"))
    if hasattr(scalar, "total_seconds"):
        return float(scalar.total_seconds() / 3600.0)
    return float(scalar)


def resolve_time_offset_hours(
    time_offset: (
        float | Path | DataArray | pd.Timedelta | None
    ) = DEFAULT_TIME_OFFSET_HOURS,
    *,
    longitude: float | None = None,
    latitude: float | None = None,
    variable: str | None = None,
    neighbor_lookup: str | None = "nearest",
    verbose: int = 0,
) -> float:
    """Resolve a time offset in hours from a number, timedelta, or NetCDF path.

    A numeric value is hours. A path or DataArray is sampled at
    ``(longitude, latitude)``. The result stays within ±59:59 (mm:ss).
    """
    if time_offset is None:
        return DEFAULT_TIME_OFFSET_HOURS

    if isinstance(time_offset, pd.Timedelta):
        return require_time_offset_within_limit(time_offset.total_seconds() / 3600.0)

    if isinstance(time_offset, (int, float, np.floating)):
        return require_time_offset_within_limit(float(time_offset))

    if isinstance(time_offset, (str, Path)):
        path = Path(time_offset)
        data = read_data_array_or_set(path, verbose=verbose)
        if isinstance(data, DataArray):
            offset_array = data
        else:
            if variable is not None:
                if variable not in data.data_vars:
                    raise ValueError(
                        f"Time offset variable {variable!r} not found in {path}. "
                        f"Available: {list(data.data_vars)}"
                    )
                offset_array = data[variable]
            elif len(data.data_vars) == 1:
                offset_array = data[next(iter(data.data_vars))]
            else:
                raise ValueError(
                    f"Time offset file {path} has multiple variables "
                    f"{list(data.data_vars)}; pass variable= to select one."
                )
    elif isinstance(time_offset, DataArray):
        offset_array = time_offset
    else:
        raise TypeError(
            "time_offset must be a float (hours), a timedelta, a NetCDF path, "
            f"or a DataArray; got {type(time_offset)!r}."
        )

    if longitude is not None and latitude is not None:
        offset_array = select_coordinates(
            offset_array,
            longitude=longitude,
            latitude=latitude,
            method=neighbor_lookup,
            verbose=verbose,
        )

    return require_time_offset_within_limit(_scalar_to_hours(offset_array.values))
