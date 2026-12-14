"""Calendar-day grouping and active-day scatter for battery solvers.

Series may be hourly, minutely, or any other **regular** timestep. Day
boundaries come from civil calendar dates on ``timestamps`` when provided;
otherwise a legacy fixed ``HOURS_PER_DAY`` chunking is used.
"""

from __future__ import annotations

import numpy as np
from pandas import DatetimeIndex

from pvgis import BatteryPower
from pvgis.constants import HOURS_PER_DAY
from pvgis.algorithms.pvgis.battery.consumption import hourly_consumption_matrix
from pvgis.algorithms.pvgis.battery.performance import empty_battery_power

_TIMESTEP_RELATIVE_TOLERANCE = 0.01


def infer_timestep_hours(
    timestamps,
    *,
    relative_tolerance: float = _TIMESTEP_RELATIVE_TOLERANCE,
) -> float:
    """Return the median positive Δt in hours; reject irregular gaps.

    Parameters
    ----------
    timestamps : array_like
        Series timestamps (at least two points for a measured step).
    relative_tolerance : float, optional
        Allowed relative deviation from the median positive step.

    Returns
    -------
    float
        Timestep in hours (``1.0`` for a single sample).

    Raises
    ------
    ValueError
        If gaps are non-positive or irregular beyond ``relative_tolerance``.
    """
    times = DatetimeIndex(timestamps)
    if times.size < 2:
        return 1.0
    # Use timedelta seconds so resolution follows pandas (ns / us / …), not asi8 units.
    delta_seconds = np.asarray((times[1:] - times[:-1]).total_seconds(), dtype=float)
    positive = delta_seconds[delta_seconds > 0.0]
    if positive.size == 0:
        raise ValueError("Timestamps must increase to infer a timestep.")
    median_seconds = float(np.median(positive))
    if median_seconds <= 0.0:
        raise ValueError("Could not infer a positive timestep from timestamps.")
    relative_error = np.abs(positive - median_seconds) / median_seconds
    if np.any(relative_error > relative_tolerance):
        raise ValueError(
            "Battery series timestamps must use a regular timestep; "
            "irregular or gappy series are not supported."
        )
    return median_seconds / 3600.0


def calendar_day_index(timestamps) -> np.ndarray:
    """Dense day ids ``0 .. n_days-1`` from civil calendar dates.

    Parameters
    ----------
    timestamps : array_like
        Series timestamps (naive values are treated as UTC).

    Returns
    -------
    ndarray
        Integer day index per sample, contiguous from zero in time order.
    """
    times = DatetimeIndex(timestamps)
    if times.size == 0:
        return np.array([], dtype=int)
    if times.tz is None:
        times = times.tz_localize("UTC")
    dates = times.tz_convert("UTC").normalize()
    codes, _uniques = dates.factorize(sort=False)
    return np.asarray(codes, dtype=int)


def legacy_day_index(number_of_steps: int) -> np.ndarray:
    """Fixed ``HOURS_PER_DAY`` chunking when timestamps are unavailable.

    Parameters
    ----------
    number_of_steps : int
        Length of the flat series.

    Returns
    -------
    ndarray
        Day id ``i // HOURS_PER_DAY`` for each step ``i``.
    """
    return np.arange(number_of_steps, dtype=int) // HOURS_PER_DAY


def truncate_to_complete_days(
    series: np.ndarray,
    timestamps=None,
) -> tuple[np.ndarray, np.ndarray | None, np.ndarray]:
    """Drop a trailing incomplete calendar (or legacy) day.

    Parameters
    ----------
    series : ndarray
        Flat per-step values.
    timestamps : array_like or None, optional
        Aligned timestamps. If omitted, truncate to a multiple of
        ``HOURS_PER_DAY``.

    Returns
    -------
    series : ndarray
        Truncated values.
    timestamps : ndarray or None
        Truncated timestamps (or ``None``).
    day_index : ndarray
        Day id per remaining sample.
    """
    flat = np.asarray(series, dtype=float).reshape(-1)
    if timestamps is None:
        number_of_days = flat.size // HOURS_PER_DAY
        n_keep = number_of_days * HOURS_PER_DAY
        flat = flat[:n_keep]
        return flat, None, legacy_day_index(flat.size)

    times = DatetimeIndex(timestamps)
    if times.size > flat.size:
        times = times[: flat.size]
    elif times.size < flat.size:
        raise ValueError(
            "Timestamps must cover the series length "
            f"({flat.size}); got {times.size}."
        )
    day_index = calendar_day_index(times)
    if day_index.size == 0:
        return flat, times, day_index

    counts = np.bincount(day_index)
    expected = int(np.median(counts))
    if expected <= 0:
        expected = int(counts.max())
    if counts[-1] < expected:
        keep_days = counts.size - 1
        keep = day_index < keep_days
        flat = flat[keep]
        times = times[keep]
        day_index = calendar_day_index(times)
    return flat, times, day_index


def reshape_days(series: np.ndarray, number_of_days: int | None = None) -> np.ndarray:
    """Shape a flat series into whole legacy 24-hour days.

    Kept for callers that still expect a ``(days, 24)`` matrix. Prefer
    :func:`truncate_to_complete_days` with timestamps for arbitrary steps.

    Parameters
    ----------
    series : ndarray
        Flat values; a trailing partial day is truncated.
    number_of_days : int or None, optional
        Day count. If omitted, ``len(series) // HOURS_PER_DAY``.

    Returns
    -------
    ndarray
        Shape ``(number_of_days, HOURS_PER_DAY)``.
    """
    flat = np.asarray(series, dtype=float).reshape(-1)
    if number_of_days is None:
        number_of_days = flat.size // HOURS_PER_DAY
    return flat[: number_of_days * HOURS_PER_DAY].reshape(number_of_days, HOURS_PER_DAY)


def _months_for_days(timestamps, day_index: np.ndarray) -> np.ndarray:
    """Calendar month 0–11 for each unique day id.

    Parameters
    ----------
    timestamps : array_like or None
        Series timestamps; if omitted, a synthetic UTC axis is used.
    day_index : ndarray
        Day id per sample.

    Returns
    -------
    ndarray
        Month index 0–11, length equal to the number of unique days.
    """
    number_of_days = int(day_index.max()) + 1 if day_index.size else 0
    months = np.zeros(number_of_days, dtype=int)
    if number_of_days == 0:
        return months
    if timestamps is None:
        # Synthetic UTC hours from 2001-01-01 for legacy chunking.
        for day_id in range(number_of_days):
            start = np.datetime64("2001-01-01", "h") + np.timedelta64(
                day_id * HOURS_PER_DAY, "h"
            )
            months[day_id] = start.astype("datetime64[M]").astype(int) % 12
        return months
    times = DatetimeIndex(timestamps)
    if times.tz is None:
        times = times.tz_localize("UTC")
    for day_id in range(number_of_days):
        first = times[day_index == day_id][0]
        months[day_id] = int(first.month) - 1
    return months


def active_day_views(
    produced: np.ndarray,
    daily_consumption: float | np.ndarray,
    consumption_fraction: np.ndarray,
    day_mask: np.ndarray | None,
    timestamps=None,
    day_index: np.ndarray | None = None,
    consumption_flat: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Select steps for the SOC loop (legacy SHS counts every complete day).

    Accepts either a flat series (preferred) or a legacy ``(days, 24)`` matrix.
    When ``consumption_flat`` is omitted, builds load from
    ``daily_consumption`` via timestamps (if given) or the legacy 24-hour
    matrix.

    Zero-production days are still simulated (legacy C skip is commented out
    in ``rstandalone.cpp``), matching SHScalc ``d_total``.

    Parameters
    ----------
    produced : ndarray
        Flat or ``(days, 24)`` produced energy (or irradiance) series.
    daily_consumption : float or ndarray
        Scalar Wh/day, per-day totals, or ignored when ``consumption_flat``
        is set.
    consumption_fraction : ndarray
        Length-24 within-day load fractions (used when expanding daily
        totals without ``consumption_flat``).
    day_mask : ndarray or None
        Kept for API compatibility; ignored for day selection (all complete
        days are active).
    timestamps : array_like or None, optional
        Series timestamps for calendar-day grouping and load expansion.
    day_index : ndarray or None, optional
        Precomputed day id per step.
    consumption_flat : ndarray or None, optional
        Full-length per-step load in Wh; skips daily expansion when set.

    Returns
    -------
    produced_active, consumption_active : ndarray
        Flat values for active days only (chronological).
    months : ndarray
        Month index 0–11 per active day.
    active_day_ids : ndarray
        Day ids that ran in the SOC loop.
    consumption_full : ndarray
        Flat planned load for all steps.
    day_index : ndarray
        Day id per step in the full series.
    """
    produced_arr = np.asarray(produced, dtype=float)
    if produced_arr.ndim == 2:
        produced_flat = produced_arr.reshape(-1)
        if day_index is None:
            day_index = legacy_day_index(produced_flat.size)
    else:
        produced_flat = produced_arr.reshape(-1)
        if day_index is None:
            if timestamps is not None:
                produced_flat, timestamps, day_index = truncate_to_complete_days(
                    produced_flat, timestamps
                )
            else:
                produced_flat, _, day_index = truncate_to_complete_days(
                    produced_flat, None
                )

    number_of_steps = produced_flat.size
    day_index = np.asarray(day_index, dtype=int).reshape(-1)
    if day_index.size != number_of_steps:
        raise ValueError("day_index length must match the produced series.")

    if consumption_flat is not None:
        consumption_full = np.asarray(consumption_flat, dtype=float).reshape(-1)
        if consumption_full.size != number_of_steps:
            raise ValueError("consumption_flat length must match the produced series.")
    elif timestamps is not None:
        from pvgis.algorithms.pvgis.battery.consumption import (
            expand_consumption_to_hourly_wh,
        )

        consumption_full = expand_consumption_to_hourly_wh(
            daily_consumption,
            timestamps=timestamps,
        )
        if consumption_full.size != number_of_steps:
            consumption_full = consumption_full[:number_of_steps]
    else:
        number_of_days = int(day_index.max()) + 1 if number_of_steps else 0
        consumption_full = hourly_consumption_matrix(
            daily_consumption, number_of_days, consumption_fraction
        ).reshape(-1)[:number_of_steps]

    number_of_days = int(day_index.max()) + 1 if number_of_steps else 0
    # Legacy SHScalc / rstandalone: do not skip zero-production days.
    active_day_ids = np.arange(number_of_days, dtype=int)
    active_step_mask = np.ones(number_of_steps, dtype=bool)
    _ = day_mask  # API compatibility; selection no longer uses the mask.
    months_all = _months_for_days(timestamps, day_index)
    months = months_all[active_day_ids]
    return (
        produced_flat[active_step_mask],
        consumption_full[active_step_mask],
        months,
        active_day_ids,
        consumption_full,
        day_index,
    )


def scatter_battery_power(
    produced_full: np.ndarray,
    consumption_full: np.ndarray,
    active_day_indices: np.ndarray,
    state_of_charge_active: np.ndarray,
    energy_used_active: np.ndarray,
    energy_surplus_active: np.ndarray,
    energy_deficit_active: np.ndarray,
    energy_capacity_wh: float,
    produced_active: np.ndarray | None = None,
    day_index: np.ndarray | None = None,
) -> BatteryPower:
    """Expand active-day SOC loop arrays into a full-length :class:`~pvgis.BatteryPower`.

    Inactive days keep planned ``produced_full`` / ``consumption_full``, hold
    SOC at the last active value (or capacity before the first active day),
    and zero the flow series. ``value`` is state of charge in Wh.

    Parameters
    ----------
    produced_full, consumption_full : ndarray
        Flat (or ``(days, 24)``) planned series for all steps.
    active_day_indices : ndarray
        Day ids that ran in the SOC loop, in chronological order.
    state_of_charge_active, energy_used_active, energy_surplus_active,
    energy_deficit_active : ndarray
        Flat loop outputs for active steps only.
    energy_capacity_wh : float
        Usable battery capacity in Wh.
    produced_active : ndarray or None, optional
        If given, overwrites ``produced_full`` on active steps (coupled-iv).
    day_index : ndarray or None, optional
        Day id per step. If omitted, assumes legacy 24-step days.

    Returns
    -------
    BatteryPower
        Full-length series: ``value`` is state of charge in Wh; inactive
        days hold the last active SOC (or capacity before the first
        active day).
    """
    produced_arr = np.asarray(produced_full, dtype=float)
    consumption_arr = np.asarray(consumption_full, dtype=float)
    if produced_arr.ndim == 2:
        produced_out = produced_arr.reshape(-1).copy()
        consumption_out = consumption_arr.reshape(-1).copy()
        if day_index is None:
            day_index = legacy_day_index(produced_out.size)
    else:
        produced_out = produced_arr.reshape(-1).copy()
        consumption_out = consumption_arr.reshape(-1).copy()
        if day_index is None:
            day_index = legacy_day_index(produced_out.size)

    day_index = np.asarray(day_index, dtype=int).reshape(-1)
    number_of_steps = produced_out.size
    if day_index.size != number_of_steps:
        raise ValueError("day_index length must match produced_full.")

    if active_day_indices.size == 0:
        empty = empty_battery_power(number_of_steps, energy_capacity_wh)
        return BatteryPower(
            value=empty.value,
            unit="Wh",
            produced_wh=produced_out,
            consumption_wh=consumption_out,
            energy_used_wh=empty.energy_used_wh,
            energy_surplus_wh=empty.energy_surplus_wh,
            energy_deficit_wh=empty.energy_deficit_wh,
            active=empty.active,
            energy_capacity_wh=energy_capacity_wh,
        )

    state_of_charge = np.empty(number_of_steps, dtype=float)
    energy_used = np.zeros(number_of_steps, dtype=float)
    energy_surplus = np.zeros(number_of_steps, dtype=float)
    energy_deficit = np.zeros(number_of_steps, dtype=float)
    active = np.zeros(number_of_steps, dtype=bool)

    soc_active = np.asarray(state_of_charge_active, dtype=float).reshape(-1)
    used_active = np.asarray(energy_used_active, dtype=float).reshape(-1)
    lost_active = np.asarray(energy_surplus_active, dtype=float).reshape(-1)
    missing_active = np.asarray(energy_deficit_active, dtype=float).reshape(-1)
    produced_override = (
        None
        if produced_active is None
        else np.asarray(produced_active, dtype=float).reshape(-1)
    )

    active_day_set = {int(index) for index in active_day_indices}
    active_cursor = 0
    held_soc = float(energy_capacity_wh)
    number_of_days = int(day_index.max()) + 1

    for day_id in range(number_of_days):
        step_mask = day_index == day_id
        day_length = int(step_mask.sum())
        if day_length == 0:
            continue
        if day_id in active_day_set:
            active_slice = slice(active_cursor, active_cursor + day_length)
            state_of_charge[step_mask] = soc_active[active_slice]
            energy_used[step_mask] = used_active[active_slice]
            energy_surplus[step_mask] = lost_active[active_slice]
            energy_deficit[step_mask] = missing_active[active_slice]
            active[step_mask] = True
            if produced_override is not None:
                produced_out[step_mask] = produced_override[active_slice]
            held_soc = float(soc_active[active_cursor + day_length - 1])
            active_cursor += day_length
        else:
            state_of_charge[step_mask] = held_soc

    return BatteryPower(
        value=state_of_charge,
        unit="Wh",
        produced_wh=produced_out,
        consumption_wh=consumption_out,
        energy_used_wh=energy_used,
        energy_surplus_wh=energy_surplus,
        energy_deficit_wh=energy_deficit,
        active=active,
        energy_capacity_wh=float(energy_capacity_wh),
    )
