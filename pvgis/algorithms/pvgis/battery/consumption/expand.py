"""Expand consumption totals onto a per-step load series (no input validation)."""

from __future__ import annotations

from zoneinfo import ZoneInfo

import numpy as np
from pandas import DatetimeIndex

from pvgis.constants import HOURS_PER_DAY
from pvgis.algorithms.pvgis.battery.consumption.hourly import (
    HOURLY_CONSUMPTION,
    HOURLY_CONSUMPTION_PROFILE,
)
from pvgis.algorithms.pvgis.battery.consumption.consumption_profile import (
    ConsumptionProfile,
    hourly_fraction_by_local_hour,
)


def shift_consumption_profile(longitude: float) -> np.ndarray:
    """Legacy longitude roll of the built-in hourly profile.

    Rolls the profile by ``trunc(longitude / 15)`` hours so a UTC-indexed
    series approximately matches local solar time. Prefer
    :func:`fractions_at_timestamps` / :func:`expand_consumption_to_hourly_wh`
    with a civil timezone when possible.

    Parameters
    ----------
    longitude : float
        Site longitude in degrees.

    Returns
    -------
    ndarray
        Length-``HOURS_PER_DAY`` fractional daily load profile.
    """
    profile = HOURLY_CONSUMPTION.get_column("fraction").to_numpy().copy()
    return np.roll(profile, -int(np.trunc(longitude / 15.0)))


def fractions_at_timestamps(
    timestamps: DatetimeIndex | np.ndarray,
    timezone: ZoneInfo | str | None = None,
    profile: ConsumptionProfile = HOURLY_CONSUMPTION_PROFILE,
) -> np.ndarray:
    """Map each timestamp to the profile fraction for its local civil hour.

    The built-in profile is defined in local clock hours. Series timestamps
    are converted to ``timezone`` (default UTC) and looked up by ``.hour``.
    Callers that assign daily totals to series days should renormalise
    fractions within each calendar day (see
    :func:`expand_consumption_to_hourly_wh`).

    Parameters
    ----------
    timestamps : DatetimeIndex or array_like
        Series timestamps (timezone-aware or naive treated as UTC).
    timezone : ZoneInfo or str or None, optional
        Civil timezone of the load profile. Defaults to UTC.
    profile : Mapping, optional
        Hourly consumption profile (``hour`` + ``fraction``).

    Returns
    -------
    ndarray
        Length-``len(timestamps)`` raw profile fractions (not renormalised).
    """
    times = DatetimeIndex(timestamps)
    if times.tz is None:
        times = times.tz_localize("UTC")
    zone = ZoneInfo("UTC") if timezone is None else ZoneInfo(str(timezone))
    local = times.tz_convert(zone)
    fraction_by_hour = hourly_fraction_by_local_hour(profile)
    return fraction_by_hour[local.hour.to_numpy()].astype(float, copy=True)


def expand_consumption_to_hourly_wh(
    daily_consumption: float | np.ndarray,
    timestamps: DatetimeIndex | np.ndarray,
    timezone: ZoneInfo | str | None = None,
    profile: ConsumptionProfile = HOURLY_CONSUMPTION_PROFILE,
) -> np.ndarray:
    """Expand daily (or scalar) Wh totals to per-step Wh using local-hour fractions.

    Daily totals are assigned to **calendar days** of ``timestamps``. Within
    each day, fractions come from the profile hour of each timestamp in
    ``timezone``, then renormalised to sum to one. Works for hourly, minutely,
    or any other regular series that maps onto the 24-hour civil profile.

    Parameters
    ----------
    daily_consumption : float or ndarray
        Scalar Wh/day, one Wh/day per calendar day, or one Wh per timestamp
        (returned unchanged when length matches ``timestamps``;
        profile and timezone are then unused).
    timestamps : DatetimeIndex or array_like
        Timestamps aligned with the simulation series.
    timezone : ZoneInfo or str or None, optional
        Civil timezone for the profile hours.
    profile : Mapping, optional
        Hourly consumption profile in local civil time.

    Returns
    -------
    ndarray
        Per-step consumption in Wh, length ``len(timestamps)``.
    """
    from pvgis.algorithms.pvgis.battery.days import calendar_day_index

    times = DatetimeIndex(timestamps)
    number_of_steps = times.size
    consumption = np.asarray(daily_consumption, dtype=float).reshape(-1)
    if consumption.size == number_of_steps:
        return consumption.copy()

    fractions = fractions_at_timestamps(times, timezone=timezone, profile=profile)
    series_day = calendar_day_index(times)
    number_of_series_days = int(series_day.max()) + 1 if number_of_steps else 0

    for day_id in range(number_of_series_days):
        day_mask = series_day == day_id
        day_total = float(fractions[day_mask].sum())
        if day_total > 0.0:
            fractions[day_mask] /= day_total

    if consumption.size == 1:
        day_totals = np.full(number_of_series_days, consumption[0])
    elif consumption.size == number_of_series_days:
        day_totals = consumption
    else:
        raise ValueError(
            "daily_consumption must be a scalar, one value per calendar day "
            f"({number_of_series_days}), or one value per step ({number_of_steps})."
        )
    return day_totals[series_day] * fractions


def hourly_consumption_matrix(
    daily_consumption: float | np.ndarray,
    number_of_days: int,
    consumption_fraction: np.ndarray,
) -> np.ndarray:
    """Expand daily totals to an hourly Wh matrix with a fixed 24-hour profile.

    Legacy helper when timestamps are unavailable. Prefer
    :func:`expand_consumption_to_hourly_wh` for arbitrary timesteps.

    Parameters
    ----------
    daily_consumption : float or ndarray
        Scalar Wh/day (repeated), length ``number_of_days`` (one total per
        day), or length ``number_of_days * HOURS_PER_DAY`` (already hourly;
        reshaped and returned, ``consumption_fraction`` ignored).
    number_of_days : int
        Number of days in the simulation window.
    consumption_fraction : ndarray
        Length-``HOURS_PER_DAY`` fractions that sum to one over a day.

    Returns
    -------
    ndarray
        Shape ``(number_of_days, HOURS_PER_DAY)`` hourly consumption in Wh.
    """
    consumption = np.asarray(daily_consumption, dtype=float).reshape(-1)
    if consumption.size == 1:
        return np.outer(
            np.full(number_of_days, consumption[0]), consumption_fraction
        )
    if consumption.size == number_of_days:
        return np.outer(consumption, consumption_fraction)
    expected_hours = number_of_days * HOURS_PER_DAY
    if consumption.size >= expected_hours:
        return consumption[:expected_hours].reshape(number_of_days, HOURS_PER_DAY)
    raise ValueError(
        "daily_consumption must be a scalar, one value per day "
        f"({number_of_days}), or at least {expected_hours} hourly values; "
        f"got length {consumption.size}."
    )
