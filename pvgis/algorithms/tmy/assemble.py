"""Assemble and smooth the Typical Meteorological Year time series."""

from __future__ import annotations

from typing import Sequence

import numpy as np
import pandas as pd
from pandas.tseries.frequencies import to_offset
from xarray import DataArray, Dataset, concat

from pvgis.api.datetime.frequency import (
    pandas_resample_frequency,
    resolve_frequency_from_data,
    resolve_timestep_hours_from_timestamps,
)
from pvgis.algorithms.tmy.weighting_scheme_model import (
    TMY_SOLAR_IRRADIANCE_VARIABLES,
    MeteorologicalVariable,
)
from pvgis.api.irradiance.limits import (
    LOWER_PHYSICALLY_POSSIBLE_LIMIT,
    UPPER_PHYSICALLY_POSSIBLE_LIMIT,
)
from pvgis.log import log_function_call, logger

BOUNDARY_HOURS = 8

# Non-negative fields where a least-squares join fit can undershoot below zero.
_NON_NEGATIVE_METEOROLOGICAL_VARIABLES: frozenset[MeteorologicalVariable] = frozenset(
    {
        MeteorologicalVariable.MEAN_WIND_SPEED,
        MeteorologicalVariable.MAX_WIND_SPEED,
        MeteorologicalVariable.SURFACE_PRESSURE,
        MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS,
    }
)


def _data_vars(dataset: DataArray | Dataset) -> list[str]:
    if isinstance(dataset, DataArray):
        return [dataset.name or "value"]
    return list(dataset.data_vars)


def _coerce_meteorological_variable(
    meteorological_variable: MeteorologicalVariable | str | None,
) -> MeteorologicalVariable | None:
    if meteorological_variable is None:
        return None
    if isinstance(meteorological_variable, MeteorologicalVariable):
        return meteorological_variable
    try:
        return MeteorologicalVariable(meteorological_variable)
    except ValueError:
        return None


def physical_limits_for_meteorological_variable(
    meteorological_variable: MeteorologicalVariable | str | None,
) -> tuple[float | None, float | None]:
    """Return inclusive ``(minimum, maximum)`` bounds for a TMY series.

    ``None`` means the bound is open. Wind direction is handled separately in
    :func:`apply_physical_limits` because it is circular on ``[0, 360)``.
    """
    variable = _coerce_meteorological_variable(meteorological_variable)
    if variable is None:
        return (None, None)
    if variable is MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY:
        return (0.0, 100.0)
    if variable in TMY_SOLAR_IRRADIANCE_VARIABLES:
        return (
            float(LOWER_PHYSICALLY_POSSIBLE_LIMIT),
            float(UPPER_PHYSICALLY_POSSIBLE_LIMIT),
        )
    if variable in _NON_NEGATIVE_METEOROLOGICAL_VARIABLES:
        return (0.0, None)
    return (None, None)


def apply_physical_limits(
    values: np.ndarray,
    meteorological_variable: MeteorologicalVariable | str | None,
) -> np.ndarray:
    """Clip or wrap smoothed values onto physically valid ranges."""
    variable = _coerce_meteorological_variable(meteorological_variable)
    array = np.asarray(values, dtype=float)
    if variable is MeteorologicalVariable.WIND_DIRECTION:
        return np.mod(array, 360.0)

    minimum, maximum = physical_limits_for_meteorological_variable(variable)
    if minimum is None and maximum is None:
        return array
    return np.clip(
        array,
        minimum if minimum is not None else -np.inf,
        maximum if maximum is not None else np.inf,
    )


def _resolve_assembly_frequency(month_slices: Sequence[DataArray | Dataset]) -> str:
    """Infer the native sample frequency from the first month slice."""
    timestamps = pd.DatetimeIndex(month_slices[0].get_index("time"))
    frequency, _ = resolve_frequency_from_data(timestamps)
    if frequency is not None and frequency != "Single":
        return pandas_resample_frequency(frequency)

    period_hours = resolve_timestep_hours_from_timestamps(timestamps)
    return to_offset(pd.Timedelta(hours=period_hours)).freqstr


def _drop_leap_day(series: DataArray | Dataset) -> DataArray | Dataset:
    """Remove 29 February so the TMY is always a 365-day year.

    A typical February may come from a leap year. ISO 15927-4, PVGIS legacy,
    and EPW all use a 28-day February.
    """
    timestamps = pd.DatetimeIndex(series.get_index("time"))
    leap_day = (timestamps.month == 2) & (timestamps.day == 29)
    if not leap_day.any():
        return series
    return series.isel(time=np.flatnonzero(~leap_day))


@log_function_call
def assemble_typical_meteorological_year(
    location_series: DataArray | Dataset,
    typical_month_indices: DataArray,
    reference_statistics: DataArray,
    *,
    reference_year: int | None = None,
    use_source_year_calendar: bool = True,
) -> DataArray | Dataset:
    """Concatenate selected calendar months into one TMY series.

    By default the time coordinate uses each month's real source (typical)
    year, so January 2015 can be followed by February 2014. The series is
    ordered January–December; the datetime index is therefore not necessarily
    monotonic. Pass ``use_source_year_calendar=False`` to remap onto a single
    synthetic ``reference_year`` instead.

    The result is always a 365-day year: 29 February is omitted if a typical
    February was taken from a leap year.
    """
    logger.debug("Assembling typical meteorological year")
    years = reference_statistics.year.values
    month_slices = []
    source_years_per_month: list[int] = []

    for month in typical_month_indices.month.values:
        year_index = int(typical_month_indices.sel(month=month).values)
        source_year = int(years[year_index])
        source_years_per_month.append(source_year)
        month_slice = _drop_leap_day(
            location_series.sel(time=f"{source_year}-{int(month):02d}")
        )
        month_slices.append(month_slice)

    tmy = concat(month_slices, dim="time")
    frequency = _resolve_assembly_frequency(month_slices)

    if use_source_year_calendar:
        new_times = _build_source_year_time_index(
            month_slices,
            typical_month_indices.month.values,
            source_years_per_month,
            frequency=frequency,
        )
    else:
        if reference_year is None:
            reference_year = int(years[0])
        new_times = _build_reference_year_time_index(
            month_slices,
            reference_year,
            frequency=frequency,
        )

    source_years = np.repeat(
        source_years_per_month,
        [slice_.sizes["time"] for slice_ in month_slices],
    )

    tmy = tmy.assign_coords(
        time=new_times,
        source_year=("time", source_years),
        tmy_month=("time", np.repeat(typical_month_indices.month.values, [slice_.sizes["time"] for slice_ in month_slices])),
    )
    return tmy


def name_tmy_series(
    tmy: DataArray | Dataset,
    variable_key: str,
) -> DataArray | Dataset:
    """Set the assembled TMY series name to the snake_case variable key."""
    if isinstance(tmy, DataArray):
        return tmy.rename(variable_key)
    return tmy


def _slice_timestamps(month_slice: DataArray | Dataset) -> pd.DatetimeIndex:
    """Time coordinate already on the selected month. Do not build another one."""
    return pd.DatetimeIndex(month_slice.get_index("time"))


def _build_source_year_time_index(
    month_slices: Sequence[DataArray | Dataset],
    months: Sequence[int],
    source_years: Sequence[int],
    *,
    frequency: str,
) -> pd.DatetimeIndex:
    """Keep each typical month on the timestamps it was selected with."""
    del months, source_years, frequency
    timestamps: list[pd.Timestamp] = []
    for month_slice in month_slices:
        timestamps.extend(_slice_timestamps(month_slice))
    return pd.DatetimeIndex(timestamps)


def _build_reference_year_time_index(
    month_slices: Sequence[DataArray | Dataset],
    reference_year: int,
    *,
    frequency: str,
) -> pd.DatetimeIndex:
    """Same timestamps, with the year replaced by ``reference_year``."""
    del frequency
    timestamps: list[pd.Timestamp] = []
    for month_slice in month_slices:
        source_times = _slice_timestamps(month_slice)
        timestamps.extend(source_times.map(lambda stamp: stamp.replace(year=reference_year)))
    return pd.DatetimeIndex(timestamps)


def _apply_linear_boundary_smoothing(
    values: np.ndarray,
    left_indices: np.ndarray,
    right_indices: np.ndarray,
) -> np.ndarray:
    if len(left_indices) == 0 or len(right_indices) == 0:
        return values

    window_indices = np.concatenate([left_indices, right_indices])
    x_values = np.arange(len(window_indices), dtype=float)
    window_values = values[window_indices]
    finite = np.isfinite(window_values)
    if finite.sum() < 2:
        return values
    slope, intercept = np.polyfit(x_values[finite], window_values[finite], deg=1)
    fitted = intercept + slope * x_values

    updated = values.copy()
    updated[window_indices] = fitted
    return updated


def _smooth_array_boundaries(
    values: np.ndarray,
    tmy_month: np.ndarray,
    *,
    boundary_hours: int,
) -> np.ndarray:
    month_values = [int(month) for month in np.unique(tmy_month)]
    month_starts = {
        month: int(np.flatnonzero(tmy_month == month)[0])
        for month in month_values
    }
    month_sizes = {
        month: int(np.sum(tmy_month == month))
        for month in month_values
    }

    updated = values.copy()

    for left_month, right_month in zip(month_values[:-1], month_values[1:]):
        left_start = month_starts[left_month]
        left_size = month_sizes[left_month]
        right_start = month_starts[right_month]
        left_indices = np.arange(left_start + left_size - boundary_hours, left_start + left_size)
        right_indices = np.arange(right_start, right_start + boundary_hours)
        updated = _apply_linear_boundary_smoothing(updated, left_indices, right_indices)

    december = month_values[-1]
    january = month_values[0]
    left_start = month_starts[december]
    left_size = month_sizes[december]
    right_start = month_starts[january]
    left_indices = np.arange(left_start + left_size - boundary_hours, left_start + left_size)
    right_indices = np.arange(right_start, right_start + boundary_hours)
    return _apply_linear_boundary_smoothing(updated, left_indices, right_indices)


def applies_month_boundary_smoothing(
    meteorological_variable: MeteorologicalVariable | str,
) -> bool:
    """Return whether ISO/PVGIS month-boundary smoothing applies to a field.

    Solar irradiance is excluded: an 8 h + 8 h interpolation across night hours
    at month joins does not make sense. That choice may need revisiting where
    UTC midnight falls during daytime.
    """
    if isinstance(meteorological_variable, MeteorologicalVariable):
        return meteorological_variable not in TMY_SOLAR_IRRADIANCE_VARIABLES
    try:
        return MeteorologicalVariable(meteorological_variable) not in (
            TMY_SOLAR_IRRADIANCE_VARIABLES
        )
    except ValueError:
        return "irradiance" not in str(meteorological_variable).lower()


@log_function_call
def smooth_month_boundaries(
    tmy: DataArray | Dataset,
    *,
    variables: Sequence[str] | None = None,
    boundary_hours: int = BOUNDARY_HOURS,
) -> DataArray | Dataset:
    """Smooth transitions between consecutive TMY months.

    Applies a linear fit across ``2 * boundary_hours`` samples centred on each
    month boundary (ISO 15927-4 / PVGIS ``tmy_hourly``), then restores
    per-variable physical limits so the fit cannot leave invalid values
    (for example relative humidity above 100 %). Callers should skip solar
    irradiance via :func:`applies_month_boundary_smoothing`.
    """
    logger.debug("Smoothing TMY month boundaries")
    if variables is None:
        variables = _data_vars(tmy)

    tmy_month = tmy.tmy_month.values

    if isinstance(tmy, Dataset):
        smoothed_variables = {}
        for variable in variables:
            if variable not in tmy:
                continue
            smoothed_variables[variable] = tmy[variable].copy(deep=True)
            if not applies_month_boundary_smoothing(variable):
                continue
            smoothed_variables[variable].values[:] = apply_physical_limits(
                _smooth_array_boundaries(
                    tmy[variable].values,
                    tmy_month,
                    boundary_hours=boundary_hours,
                ),
                variable,
            )
        return Dataset(smoothed_variables, coords=tmy.coords, attrs=tmy.attrs)

    if tmy.name is not None and not applies_month_boundary_smoothing(tmy.name):
        return tmy.copy(deep=True)

    smoothed = tmy.copy(deep=True)
    smoothed.values[:] = apply_physical_limits(
        _smooth_array_boundaries(
            tmy.values,
            tmy_month,
            boundary_hours=boundary_hours,
        ),
        tmy.name,
    )
    return smoothed


def _enforce_dew_point_not_above_dry_bulb(
    statistics_by_variable: dict,
) -> dict:
    """Keep dew-point at or below dry-bulb after independent join smoothing."""
    from pvgis.constants import TMY_COLUMN_NAME

    dry_bulb_pack = statistics_by_variable.get(
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE
    )
    dew_point_pack = statistics_by_variable.get(
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE
    )
    if dry_bulb_pack is None or dew_point_pack is None:
        return statistics_by_variable

    dry_bulb = dry_bulb_pack.get(TMY_COLUMN_NAME)
    dew_point = dew_point_pack.get(TMY_COLUMN_NAME)
    if dry_bulb is None or dew_point is None:
        return statistics_by_variable

    dry_bulb_values = np.asarray(dry_bulb.values, dtype=float).reshape(-1)
    dew_point_values = np.asarray(dew_point.values, dtype=float).reshape(-1)
    if dry_bulb_values.shape != dew_point_values.shape:
        return statistics_by_variable

    capped = dew_point.copy(deep=True)
    capped.values[:] = np.minimum(dew_point_values, dry_bulb_values).reshape(
        dew_point.shape
    )
    updated_pack = dict(dew_point_pack)
    updated_pack[TMY_COLUMN_NAME] = capped
    updated = dict(statistics_by_variable)
    updated[MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE] = updated_pack
    return updated


def smooth_tmy_statistics_by_variable(
    statistics_by_variable: dict,
    *,
    boundary_hours: int = BOUNDARY_HOURS,
) -> dict:
    """Always apply ISO 15927-4 stage (b) join smoothing.

    After typical months are selected and assembled, adjust the last
    ``boundary_hours`` of each month and the first ``boundary_hours`` of the
    next (including December→January) by interpolation. Solar irradiance is
    left unchanged (Huld et al., 2018 / PVGIS); every other series with a
    ``TMY`` column is smoothed and then clipped to that variable's physical
    limits. When both dry-bulb and dew-point series are present, dew-point is
    capped so it cannot exceed dry-bulb after the independent fits.
    """
    from pvgis.constants import TMY_COLUMN_NAME

    smoothed: dict = {}
    for variable, statistics in statistics_by_variable.items():
        packed = dict(statistics)
        series = packed.get(TMY_COLUMN_NAME)
        if series is not None and applies_month_boundary_smoothing(variable):
            packed[TMY_COLUMN_NAME] = smooth_month_boundaries(
                series,
                boundary_hours=boundary_hours,
            )
        smoothed[variable] = packed
    return _enforce_dew_point_not_above_dry_bulb(smoothed)
