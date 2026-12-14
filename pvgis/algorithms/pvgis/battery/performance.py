"""Battery performance aggregates and summary tables from BatteryPower."""

import numpy as np
import polars as pl
from pandas import DatetimeIndex

from pvgis import BatteryPerformance, BatteryPower
from pvgis.constants import CHARGE_HISTOGRAM_BINS, HOURS_PER_DAY


def day_months_from_timestamps(
    timestamps: np.ndarray | None, number_of_days: int
) -> np.ndarray:
    """Calendar month index for each day from the first sample of that day.

    Legacy helper assuming ``HOURS_PER_DAY`` samples per day when timestamps
    are missing or too short. Prefer calendar-day grouping via
    :func:`~pvgis.algorithms.pvgis.battery.days.calendar_day_index` for
    arbitrary timesteps.

    Parameters
    ----------
    timestamps : ndarray or None
        Series timestamps. If omitted or too short, a synthetic axis
        starting at 2001-01-01 is used.
    number_of_days : int
        Number of days to label.

    Returns
    -------
    ndarray
        Integer month indices 0–11, length ``number_of_days``.
    """
    number_of_hours = number_of_days * HOURS_PER_DAY
    if timestamps is None:
        times = np.datetime64("2001-01-01", "h") + np.arange(number_of_hours)
    else:
        times = np.asarray(timestamps, dtype="datetime64[h]").reshape(-1)
        if times.size < number_of_hours:
            start = times[0] if times.size else np.datetime64("2001-01-01", "h")
            times = start + np.arange(number_of_hours)
        else:
            times = times[:number_of_hours]
    day_start_times = times.reshape(number_of_days, HOURS_PER_DAY)[:, 0]
    return day_start_times.astype("datetime64[M]").astype(int) % 12


def empty_battery_power(
    number_of_hours: int, energy_capacity_wh: float
) -> BatteryPower:
    """Return a zero-flow :class:`~pvgis.BatteryPower` of length ``number_of_hours``.

    Parameters
    ----------
    number_of_hours : int
        Series length (time steps).
    energy_capacity_wh : float
        Usable capacity; fills ``value`` (state of charge).

    Returns
    -------
    BatteryPower
        All flows zero, SOC held at capacity, ``active`` false.
    """
    zeros = np.zeros(number_of_hours, dtype=float)
    return BatteryPower(
        value=np.full(number_of_hours, energy_capacity_wh, dtype=float),
        unit="Wh",
        produced_wh=zeros.copy(),
        consumption_wh=zeros.copy(),
        energy_used_wh=zeros.copy(),
        energy_surplus_wh=zeros.copy(),
        energy_deficit_wh=zeros.copy(),
        active=np.zeros(number_of_hours, dtype=bool),
        energy_capacity_wh=float(energy_capacity_wh),
    )


def empty_battery_performance() -> BatteryPerformance:
    """Return a zero-filled :class:`~pvgis.BatteryPerformance`.

    Returns
    -------
    BatteryPerformance
        Zero day counts, zero energy totals, and a zero charge histogram.
    """
    charge_histogram = np.zeros(CHARGE_HISTOGRAM_BINS, dtype=float)
    return BatteryPerformance(
        value=charge_histogram,
        unit="h",
        days=0,
        days_full=0,
        days_empty=0,
        energy_produced_wh=0.0,
        energy_used_wh=0.0,
        energy_surplus_wh=0.0,
        energy_deficit_wh=0.0,
        month_days=np.zeros(12, dtype=int),
        month_days_full=np.zeros(12, dtype=int),
        month_days_empty=np.zeros(12, dtype=int),
        month_energy_produced_wh=np.zeros(12),
        month_energy_used_wh=np.zeros(12),
        month_energy_surplus_wh=np.zeros(12),
        charge_histogram=charge_histogram,
    )


def battery_performance_from_power(
    power: BatteryPower,
    timestamps: np.ndarray | None = None,
) -> BatteryPerformance:
    """Aggregate annual and monthly statistics from :class:`~pvgis.BatteryPower`.

    Only ``active`` steps (non-zero production days) contribute to counts,
    energy totals, and the SOC histogram — matching legacy day-skipping.

    Parameters
    ----------
    power : BatteryPower
        Full-length balance series.
    timestamps : ndarray or None, optional
        Series timestamps for calendar-day / month tagging.

    Returns
    -------
    BatteryPerformance
        Custom annual and monthly SOC statistics (``value`` mirrors
        ``charge_histogram`` hours).
    """
    from pvgis.algorithms.pvgis.battery.days import (
        calendar_day_index,
        infer_timestep_hours,
        legacy_day_index,
    )

    active = np.asarray(power.active, dtype=bool).reshape(-1)
    if not np.any(active):
        return empty_battery_performance()

    number_of_steps = active.size
    times_for_day: DatetimeIndex | None = None
    if timestamps is not None and len(DatetimeIndex(timestamps)) >= number_of_steps:
        times_for_day = DatetimeIndex(timestamps)[:number_of_steps]
        day_index = calendar_day_index(times_for_day)
        timestep_hours = infer_timestep_hours(times_for_day)
    elif number_of_steps % HOURS_PER_DAY == 0:
        day_index = legacy_day_index(number_of_steps)
        timestep_hours = 1.0
    else:
        # Fall back to contiguous active blocks as synthetic days.
        day_index = legacy_day_index(number_of_steps)
        timestep_hours = 1.0

    number_of_days = int(day_index.max()) + 1
    day_active = np.zeros(number_of_days, dtype=bool)
    for day_id in range(number_of_days):
        day_active[day_id] = bool(np.any(active[day_index == day_id]))
    active_day_indices = np.flatnonzero(day_active)
    number_of_counted_days = active_day_indices.size

    months_all = np.zeros(number_of_days, dtype=int)
    if times_for_day is not None:
        times = times_for_day
        if times.tz is None:
            times = times.tz_localize("UTC")
        for day_id in range(number_of_days):
            months_all[day_id] = int(times[day_index == day_id][0].month) - 1
    else:
        months_all = day_months_from_timestamps(timestamps, number_of_days)
    months = months_all[active_day_indices]

    lost_flat = np.asarray(power.energy_surplus_wh, dtype=float).reshape(-1)
    missing_flat = np.asarray(power.energy_deficit_wh, dtype=float).reshape(-1)
    used = np.asarray(power.energy_used_wh, dtype=float).reshape(-1)
    produced = np.asarray(power.produced_wh, dtype=float).reshape(-1)
    soc = np.asarray(power.value, dtype=float).reshape(-1)

    day_full = np.zeros(number_of_counted_days, dtype=bool)
    day_empty = np.zeros(number_of_counted_days, dtype=bool)
    for counted_index, day_id in enumerate(active_day_indices):
        day_mask = day_index == day_id
        day_full[counted_index] = float(lost_flat[day_mask].sum()) > 0.0
        day_empty[counted_index] = float(missing_flat[day_mask].sum()) > 0.0

    used_active = used[active]
    lost_active = lost_flat[active]
    produced_active = produced[active]
    soc_active = soc[active]
    month_per_active_step = np.repeat(
        months,
        [int(np.sum(active[day_index == day_id])) for day_id in active_day_indices],
    )

    capacity = float(power.energy_capacity_wh)
    if capacity <= 0.0:
        histogram_bins = np.zeros(soc_active.size, dtype=int)
    else:
        histogram_bins = np.minimum(
            (CHARGE_HISTOGRAM_BINS * soc_active / capacity).astype(int),
            CHARGE_HISTOGRAM_BINS - 1,
        )

    charge_histogram = np.bincount(
        histogram_bins,
        weights=np.full(histogram_bins.size, timestep_hours, dtype=float),
        minlength=CHARGE_HISTOGRAM_BINS,
    )[:CHARGE_HISTOGRAM_BINS].astype(float)
    if month_per_active_step.size:
        month_energy_produced_wh = np.bincount(
            month_per_active_step, weights=produced_active, minlength=12
        )[:12]
        month_energy_used_wh = np.bincount(
            month_per_active_step, weights=used_active, minlength=12
        )[:12]
        month_energy_surplus_wh = np.bincount(
            month_per_active_step, weights=lost_active, minlength=12
        )[:12]
    else:
        month_energy_produced_wh = np.zeros(12)
        month_energy_used_wh = np.zeros(12)
        month_energy_surplus_wh = np.zeros(12)
    return BatteryPerformance(
        value=charge_histogram,
        unit="h",
        days=number_of_counted_days,
        days_full=int(day_full.sum()),
        days_empty=int(day_empty.sum()),
        energy_produced_wh=float(produced_active.sum()),
        energy_used_wh=float(used_active.sum()),
        energy_surplus_wh=float(lost_active.sum()),
        energy_deficit_wh=float(missing_flat[active].sum()),
        month_days=np.bincount(months, minlength=12)[:12].astype(int),
        month_days_full=np.bincount(months[day_full], minlength=12)[:12].astype(int),
        month_days_empty=np.bincount(months[day_empty], minlength=12)[:12].astype(int),
        month_energy_produced_wh=month_energy_produced_wh,
        month_energy_used_wh=month_energy_used_wh,
        month_energy_surplus_wh=month_energy_surplus_wh,
        charge_histogram=charge_histogram,
    )


def divide_or_zero(numerator, denominator) -> np.ndarray:
    """Element-wise ``numerator / denominator``, ``0`` where the denominator is ``0``.

    Parameters
    ----------
    numerator, denominator : float or array_like
        Totals and counts (e.g. Wh and days).

    Returns
    -------
    ndarray
        Ratios with the broadcast shape of the inputs.
    """
    numerator, denominator = np.broadcast_arrays(
        np.asarray(numerator, dtype=float), np.asarray(denominator, dtype=float)
    )
    return np.divide(
        numerator, denominator, out=np.zeros(numerator.shape), where=denominator != 0
    )


def battery_monthly_summary(performance: BatteryPerformance) -> pl.DataFrame:
    """Build a Polars table of calendar-month aggregates.

    Parameters
    ----------
    performance : BatteryPerformance
        Aggregates from :func:`battery_performance_from_power`.

    Returns
    -------
    polars.DataFrame
        Twelve rows (months 1–12) with day counts, energy totals, the share
        of full / empty days and per-day energy averages. Months without
        counted days report ``0`` for the shares and averages.
    """
    days = performance.month_days
    return pl.DataFrame(
        {
            "month": np.arange(1, 13),
            "days": days,
            "days_full": performance.month_days_full,
            "days_empty": performance.month_days_empty,
            "energy_produced_wh": performance.month_energy_produced_wh,
            "energy_used_wh": performance.month_energy_used_wh,
            "energy_surplus_wh": performance.month_energy_surplus_wh,
            "days_full_percentage": 100.0
            * divide_or_zero(performance.month_days_full, days),
            "days_empty_percentage": 100.0
            * divide_or_zero(performance.month_days_empty, days),
            "energy_produced_wh_per_day": divide_or_zero(
                performance.month_energy_produced_wh, days
            ),
            "energy_used_wh_per_day": divide_or_zero(
                performance.month_energy_used_wh, days
            ),
            "energy_surplus_wh_per_day": divide_or_zero(
                performance.month_energy_surplus_wh, days
            ),
        }
    )


def battery_annual_summary(performance: BatteryPerformance) -> pl.DataFrame:
    """Build a one-row Polars table of annual battery totals.

    Parameters
    ----------
    performance : BatteryPerformance
        Aggregates from :func:`battery_performance_from_power`.

    Returns
    -------
    polars.DataFrame
        Single row with day counts, energy used / lost / missing / produced,
        the share of full / empty days, per-day energy averages and the share
        of the production dumped. Undefined ratios report ``0``.
    """
    days = performance.days
    produced = performance.energy_produced_wh
    return pl.DataFrame(
        {
            "days": [days],
            "days_full": [performance.days_full],
            "days_empty": [performance.days_empty],
            "energy_produced_wh": [produced],
            "energy_used_wh": [performance.energy_used_wh],
            "energy_surplus_wh": [performance.energy_surplus_wh],
            "energy_deficit_wh": [performance.energy_deficit_wh],
            "days_full_percentage": [
                100.0 * float(divide_or_zero(performance.days_full, days))
            ],
            "days_empty_percentage": [
                100.0 * float(divide_or_zero(performance.days_empty, days))
            ],
            "energy_surplus_wh_per_full_day": [
                float(divide_or_zero(performance.energy_surplus_wh, performance.days_full))
            ],
            "energy_deficit_wh_per_empty_day": [
                float(
                    divide_or_zero(performance.energy_deficit_wh, performance.days_empty)
                )
            ],
            "energy_used_wh_per_day": [
                float(divide_or_zero(performance.energy_used_wh, days))
            ],
            "energy_produced_wh_per_day": [float(divide_or_zero(produced, days))],
            "energy_surplus_percentage_of_production": [
                100.0 * float(divide_or_zero(performance.energy_surplus_wh, produced))
            ],
        }
    )


def battery_charge_histogram_summary(performance: BatteryPerformance) -> pl.DataFrame:
    """Build a Polars table of the hours spent in each state-of-charge band.

    Parameters
    ----------
    performance : BatteryPerformance
        Aggregates from :func:`battery_performance_from_power`.

    Returns
    -------
    polars.DataFrame
        ``CHARGE_HISTOGRAM_BINS`` rows with the lower and upper band edges
        in percent of the battery capacity and the hours spent in the band.
    """
    edges = np.linspace(0.0, 100.0, CHARGE_HISTOGRAM_BINS + 1)
    return pl.DataFrame(
        {
            "state_of_charge_lower_percentage": edges[:-1],
            "state_of_charge_upper_percentage": edges[1:],
            "hours": np.asarray(performance.charge_histogram, dtype=float),
        }
    )
