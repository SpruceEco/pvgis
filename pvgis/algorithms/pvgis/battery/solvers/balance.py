"""Wh energy-balance battery simulation (C ``-t 0``).

The state-of-charge update is sequential (each step clamps against the previous
state). Prep and post-aggregates are NumPy vectorised.
"""

import numpy as np

from pvgis import BatteryPower
from pvgis.algorithms.pvgis.battery.days import (
    active_day_views,
    scatter_battery_power,
    truncate_to_complete_days,
)


def simulate_battery_balance(
    hourly_power_wh: np.ndarray,
    daily_consumption: float | np.ndarray,
    battery_capacity: float,
    cutoff_percent: float,
    consumption_fraction: np.ndarray,
    day_mask_series: np.ndarray | None = None,
    timestamps=None,
) -> BatteryPower:
    """Balance the battery against a per-step produced-energy series (Wh).

    Legacy C ``-t 0`` energy-balance path. Expects API-prepared inputs:
    length-24 ``consumption_fraction`` (when expanding without timestamps),
    positive usable capacity after cutoff, and a series covering whole
    calendar days (or legacy 24-step days).

    Parameters
    ----------
    hourly_power_wh : ndarray
        Produced PV energy in Wh **per timestamp** (already scaled by Δt).
    daily_consumption : float or ndarray
        Constant Wh/day, one Wh/day per day, or one Wh per step.
    battery_capacity : float
        Nominal battery capacity in Wh.
    cutoff_percent : float
        Unused fraction of capacity in percent (0–100).
    consumption_fraction : ndarray
        Length-24 fractional daily load profile (legacy path).
    day_mask_series : ndarray or None, optional
        Per-step mask; days with zero sum are skipped. Defaults to
        using ``hourly_power_wh``.
    timestamps : array_like or None, optional
        Series timestamps for calendar-day grouping.

    Returns
    -------
    BatteryPower
        Full-length balance series.
    """
    energy_capacity = battery_capacity * (1.0 - cutoff_percent / 100.0)
    produced, timestamps, day_index = truncate_to_complete_days(
        hourly_power_wh, timestamps
    )
    if day_mask_series is None:
        day_mask = None
    else:
        day_mask, _, _ = truncate_to_complete_days(day_mask_series, timestamps)
        day_mask = day_mask[: produced.size]

    consumption_flat = None
    consumption = np.asarray(daily_consumption, dtype=float).reshape(-1)
    if consumption.size == produced.size:
        consumption_flat = consumption

    (
        produced_active,
        consumption_active,
        _months,
        active_day_indices,
        consumption_full,
        day_index,
    ) = active_day_views(
        produced,
        daily_consumption,
        consumption_fraction,
        day_mask,
        timestamps,
        day_index=day_index,
        consumption_flat=consumption_flat,
    )
    if active_day_indices.size == 0:
        return scatter_battery_power(
            produced_full=produced,
            consumption_full=consumption_full,
            active_day_indices=active_day_indices,
            state_of_charge_active=np.array([]),
            energy_used_active=np.array([]),
            energy_surplus_active=np.array([]),
            energy_deficit_active=np.array([]),
            energy_capacity_wh=energy_capacity,
            day_index=day_index,
        )

    net_energy = produced_active - consumption_active
    number_of_steps = net_energy.size

    charge_state = energy_capacity
    energy_wasted = np.zeros(number_of_steps)
    energy_deficit = np.zeros(number_of_steps)
    state_of_charge = np.empty(number_of_steps)

    for step_index in range(number_of_steps):
        charge_state += net_energy[step_index]
        if charge_state < 0.0:
            energy_deficit[step_index] = -charge_state
            charge_state = 0.0
        if charge_state > energy_capacity:
            energy_wasted[step_index] = charge_state - energy_capacity
            charge_state = energy_capacity
        state_of_charge[step_index] = charge_state

    energy_kept = produced_active - energy_wasted
    return scatter_battery_power(
        produced_full=produced,
        consumption_full=consumption_full,
        active_day_indices=active_day_indices,
        state_of_charge_active=state_of_charge,
        energy_used_active=energy_kept,
        energy_surplus_active=energy_wasted,
        energy_deficit_active=energy_deficit,
        energy_capacity_wh=energy_capacity,
        day_index=day_index,
    )
