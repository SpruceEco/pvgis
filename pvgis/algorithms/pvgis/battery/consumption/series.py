"""Turn a consumption input into Wh per time step of the simulation series.

Accepted inputs (see :func:`consumption_per_step`):

- **values without timestamps**, interpreted by their count:

  - ``1`` — Wh per day
  - ``24`` — Wh per local hour of a typical day, repeated every day
  - ``365`` / ``366`` — Wh per day of a typical year, repeated every year
  - ``8760`` / ``8784`` — Wh per local hour of a typical year, repeated every year
  - one value per requested time step — already hourly (or sub-hourly) Wh
  - one value per requested day (any other length) — Wh per day of the period

- **values with timestamps** (a :class:`pandas.Series` on a
  :class:`~pandas.DatetimeIndex`): daily (all timestamps at midnight) or
  hourly Wh. Naive timestamps are UTC unless the file sets ``timezone``.
  24 hourly stamps of one day are a typical day (hours in that timezone),
  repeated every day. Otherwise they either cover every requested day /
  hour, or span at most one year and are reused as a typical year by
  month, day (and hour).

Daily totals are spread over the hours of each day with a within-day load
shape in local time. In leap years 29 February reuses 28 February when the
input has no 29 February; inputs with a 29 February entry drop it in other
years. Timestamps without a time zone are read as UTC.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
from pandas import DatetimeIndex, Series, Timedelta

from pvgis.algorithms.pvgis.battery.days import (
    calendar_day_index,
    infer_timestep_hours,
)
from pvgis.constants import HOURS_PER_DAY

Consumption = float | Sequence[float] | np.ndarray | Series

DAYS_PER_YEAR = 365
DAYS_PER_LEAP_YEAR = 366
HOURS_PER_YEAR = DAYS_PER_YEAR * HOURS_PER_DAY
HOURS_PER_LEAP_YEAR = DAYS_PER_LEAP_YEAR * HOURS_PER_DAY
ACCEPTED_NUMBER_OF_VALUES = (
    1,
    HOURS_PER_DAY,
    DAYS_PER_YEAR,
    DAYS_PER_LEAP_YEAR,
    HOURS_PER_YEAR,
    HOURS_PER_LEAP_YEAR,
)
_DAYS_BEFORE_MONTH = np.cumsum([0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30])
_DAYS_BEFORE_MONTH_LEAP = np.cumsum([0, 31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30])
_FEBRUARY_29 = 229
_FEBRUARY_28 = 228
_MISSING_KEYS_SHOWN = 10


def _utc_naive(timestamps) -> DatetimeIndex:
    times = DatetimeIndex(timestamps)
    if times.tz is not None:
        times = times.tz_convert("UTC").tz_localize(None)
    return times


def _day_of_typical_year(times: DatetimeIndex, leap: bool) -> np.ndarray:
    """Zero-based day of a typical leap or common year for each timestamp."""
    month = np.asarray(times.month, dtype=int)
    day = np.asarray(times.day, dtype=int)
    if leap:
        return _DAYS_BEFORE_MONTH_LEAP[month - 1] + day - 1
    day = np.where((month == 2) & (day == 29), 28, day)
    return _DAYS_BEFORE_MONTH[month - 1] + day - 1


def _month_day_key(times: DatetimeIndex) -> np.ndarray:
    return np.asarray(times.month, dtype=int) * 100 + np.asarray(times.day, dtype=int)


def spread_daily_totals(
    day_totals: np.ndarray,
    series_day: np.ndarray,
    local_hours: np.ndarray,
    fraction_by_local_hour: np.ndarray,
) -> np.ndarray:
    """Spread one Wh total per series day over its steps with a local-hour load shape.

    Parameters
    ----------
    day_totals : ndarray
        Wh per series day, indexed by ``series_day``.
    series_day : ndarray
        Day index of each step (see :func:`calendar_day_index`).
    local_hours : ndarray
        Local civil hour (0–23) of each step.
    fraction_by_local_hour : ndarray
        Length-24 load shape indexed by local hour.

    Returns
    -------
    ndarray
        Wh per step; each day sums to its total (spread evenly when the
        shape is zero on all of the day's steps).
    """
    weights = np.asarray(fraction_by_local_hour, dtype=float)[local_hours]
    weight_per_day = np.bincount(series_day, weights=weights)
    zero_weight_day = weight_per_day <= 0.0
    weights = np.where(zero_weight_day[series_day], 1.0, weights)
    weight_per_day = np.where(zero_weight_day, np.bincount(series_day), weight_per_day)
    totals = np.asarray(day_totals, dtype=float)[series_day]
    return totals * weights / weight_per_day[series_day]


def _lookup_typical_year(
    by_key: Series,
    step_keys: np.ndarray,
    february_29: np.ndarray,
    to_february_28: int,
    unit: str,
    label,
) -> np.ndarray:
    """Values for ``step_keys``; 29 February falls back to 28 February."""
    known_keys = by_key.index.to_numpy()
    fall_back = ~np.isin(step_keys, known_keys) & np.isin(step_keys, february_29)
    step_keys = np.where(fall_back, step_keys - to_february_28, step_keys)
    present = np.isin(step_keys, known_keys)
    if not present.all():
        missing = [label(key) for key in np.unique(step_keys[~present])]
        shown = ", ".join(missing[:_MISSING_KEYS_SHOWN])
        hidden = len(missing) - _MISSING_KEYS_SHOWN
        more = f" and {hidden} more" if hidden > 0 else ""
        raise ValueError(
            f"Consumption values are missing for the {unit} {shown}{more}."
        )
    return by_key.reindex(step_keys).to_numpy(dtype=float)


def _require_at_most_one_year(index: DatetimeIndex, unit: str) -> None:
    if index.max() - index.min() >= Timedelta(days=DAYS_PER_LEAP_YEAR):
        raise ValueError(
            f"Consumption {unit} do not cover the requested period and span more "
            "than one year, so they cannot be reused as a typical year."
        )


def _daily_values_by_date(values: Series, series_dates: DatetimeIndex) -> np.ndarray:
    """Wh per series day from a daily timestamped input."""
    if values.index.has_duplicates:
        raise ValueError("Consumption timestamps must not repeat a day.")
    if series_dates.isin(values.index).all():
        return values.reindex(series_dates).to_numpy(dtype=float)
    _require_at_most_one_year(values.index, "days")
    by_month_day = Series(values.to_numpy(), index=_month_day_key(values.index))
    return _lookup_typical_year(
        by_month_day,
        _month_day_key(series_dates),
        february_29=np.array([_FEBRUARY_29]),
        to_february_28=_FEBRUARY_29 - _FEBRUARY_28,
        unit="days (month-day)",
        label=lambda key: f"{key // 100:02d}-{key % 100:02d}",
    )


def _hourly_values_by_time(values: Series, times: DatetimeIndex) -> np.ndarray:
    """Wh per hour for each step from an hourly timestamped input."""
    by_hour = Series(values.to_numpy(), index=values.index.floor("h"))
    if by_hour.index.has_duplicates:
        raise ValueError("Consumption timestamps must not repeat an hour.")
    step_hours = times.floor("h")
    if step_hours.isin(by_hour.index).all():
        return by_hour.reindex(step_hours).to_numpy(dtype=float)
    _require_at_most_one_year(by_hour.index, "hours")

    def month_day_hour(index: DatetimeIndex) -> np.ndarray:
        return _month_day_key(index) * 100 + np.asarray(index.hour, dtype=int)

    hours = np.arange(HOURS_PER_DAY)
    return _lookup_typical_year(
        Series(by_hour.to_numpy(), index=month_day_hour(by_hour.index)),
        month_day_hour(step_hours),
        february_29=_FEBRUARY_29 * 100 + hours,
        to_february_28=(_FEBRUARY_29 - _FEBRUARY_28) * 100,
        unit="hours (month-day hour)",
        label=lambda key: f"{key // 10000:02d}-{key // 100 % 100:02d} {key % 100:02d}:00",
    )


def _is_daily(index: DatetimeIndex) -> bool:
    """True when every stamp is midnight — daily totals, not hourly Wh."""
    return bool((index == index.normalize()).all())


def _is_typical_day_hourly(index: DatetimeIndex) -> bool:
    """True for 24 hourly stamps of one day — a typical day, not a year slice."""
    if len(index) != HOURS_PER_DAY:
        return False
    if index.max() - index.min() >= Timedelta(hours=HOURS_PER_DAY):
        return False
    hours = np.asarray(index.hour, dtype=int)
    return len(np.unique(hours)) == HOURS_PER_DAY


def _typical_day_hourly_wh(
    values: Series,
    local_hours: np.ndarray,
    timestep_hours: float,
) -> np.ndarray:
    by_hour = np.empty(HOURS_PER_DAY, dtype=float)
    by_hour[np.asarray(values.index.hour, dtype=int)] = values.to_numpy(dtype=float)
    return by_hour[local_hours] * timestep_hours


def _require_valid(values: np.ndarray) -> None:
    if values.size == 0:
        raise ValueError("The consumption input contains no values.")
    if np.isnan(values).any():
        raise ValueError("Consumption values must be numbers.")
    if (values < 0).any():
        raise ValueError("Consumption values must not be negative.")


def consumption_per_step(
    consumption: Consumption,
    timestamps: DatetimeIndex,
    local_timestamps: DatetimeIndex,
    fraction_by_local_hour: np.ndarray,
) -> np.ndarray:
    """Convert a consumption input into Wh per step of ``timestamps``.

    Parameters
    ----------
    consumption : float, sequence, ndarray or pandas.Series
        Values without timestamps (counted as described in the module
        docstring) or a ``Series`` with a ``DatetimeIndex``.
    timestamps : DatetimeIndex
        Simulation timestamps (naive values are UTC).
    local_timestamps : DatetimeIndex
        The same instants in local civil time (naive), used for local hours
        and typical-year positions of values without timestamps.
    fraction_by_local_hour : ndarray
        Length-24 within-day load shape for daily totals.

    Returns
    -------
    ndarray
        Wh consumed during each step.

    Raises
    ------
    ValueError
        If the number of values is not accepted, values are negative or
        missing, or timestamped values do not cover the requested period.
    """
    times = _utc_naive(timestamps)
    local = DatetimeIndex(local_timestamps)
    local_hours = np.asarray(local.hour, dtype=int)
    timestep_hours = infer_timestep_hours(times)
    series_day = calendar_day_index(times)
    first_step_of_day = np.unique(series_day, return_index=True)[1]
    series_dates = times.normalize()[first_step_of_day]

    if isinstance(consumption, Series):
        original = Series(
            np.asarray(consumption.to_numpy(), dtype=float),
            index=DatetimeIndex(consumption.index),
        ).sort_index()
        _require_valid(original.to_numpy())
        values = Series(original.to_numpy(), index=_utc_naive(original.index))
        if _is_daily(values.index):
            totals = _daily_values_by_date(values, series_dates)
            return spread_daily_totals(
                totals, series_day, local_hours, fraction_by_local_hour
            )
        if _is_typical_day_hourly(original.index):
            return _typical_day_hourly_wh(original, local_hours, timestep_hours)
        return _hourly_values_by_time(values, times) * timestep_hours

    values = np.asarray(consumption, dtype=float).reshape(-1)
    _require_valid(values)
    if values.size == times.size:
        return values.copy()
    if values.size == 1:
        totals = np.full(series_dates.size, values[0])
        return spread_daily_totals(totals, series_day, local_hours, fraction_by_local_hour)
    if values.size == HOURS_PER_DAY:
        return values[local_hours] * timestep_hours
    if values.size in (DAYS_PER_YEAR, DAYS_PER_LEAP_YEAR):
        leap = values.size == DAYS_PER_LEAP_YEAR
        totals = values[_day_of_typical_year(series_dates, leap=leap)]
        return spread_daily_totals(totals, series_day, local_hours, fraction_by_local_hour)
    if values.size in (HOURS_PER_YEAR, HOURS_PER_LEAP_YEAR):
        leap = values.size == HOURS_PER_LEAP_YEAR
        day_of_year = _day_of_typical_year(local, leap=leap)
        return values[day_of_year * HOURS_PER_DAY + local_hours] * timestep_hours
    if values.size == series_dates.size:
        return spread_daily_totals(
            values, series_day, local_hours, fraction_by_local_hour
        )
    raise ValueError(
        "Consumption must have 1 (Wh per day), 24 (Wh per hour of a day), "
        "365 or 366 (Wh per day of a year), 8760 or 8784 (Wh per hour of "
        f"a year), one value per requested day ({series_dates.size}), "
        f"one value per time step ({times.size}), or timestamps; "
        f"got {values.size} values."
    )
