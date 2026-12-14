"""Maximum-power-point battery electrical solver (C ``-t 1``)."""

import numpy as np

from pvgis import BatteryPower
from pvgis.constants import (
    INVERTER_EFFICIENCY,
    MAXIMUM_CURRENT_FRACTION_OF_BATTERY_SIZE,
    NEWTON_MAX_ITERATIONS,
    NEWTON_THRESHOLD,
    VOLTAGE_POLYNOMIAL_DEGREE,
)
from pvgis.algorithms.pvgis.battery.days import (
    active_day_views,
    scatter_battery_power,
    truncate_to_complete_days,
)
from pvgis.algorithms.pvgis.battery.matrices import ChargeMatrix
from pvgis.algorithms.pvgis.battery.polynomials import (
    evaluate_polynomial,
    polynomial_derivative,
    voltage_poly_fit,
)


def _energy_contribution_maximum_power_point(
    hourly_consumption: float,
    energy_produced_at_maximum_power_point: float,
    charge_matrix: ChargeMatrix,
    battery_size_ampere_hours: float,
    energy_capacity: float,
    charge_state: float,
) -> tuple[int, float, float, float, float]:
    """Advance SOC for one step with the maximum-power-point electrical model.

    Parameters
    ----------
    hourly_consumption : float
        Load in Wh for this step.
    energy_produced_at_maximum_power_point : float
        PV energy available at MPP for this step, Wh (already scaled by
        inverter efficiency when charging).
    charge_matrix : ChargeMatrix
        Scaled battery V(I, SOC) grid.
    battery_size_ampere_hours : float
        Usable battery size in ampere-hours.
    energy_capacity : float
        Usable energy capacity in Wh.
    charge_state : float
        SOC at the start of the step, Wh.

    Returns
    -------
    status : int
        ``1`` if empty, ``-1`` if Newton failed, otherwise ``0``.
    charge_state : float
        SOC at the end of the step, Wh.
    energy_used : float
        Energy delivered to the load this step, Wh.
    energy_wasted : float
        Surplus when the battery is full, Wh.
    energy_deficit : float
        Deficit when the battery is empty, Wh.
    """
    previous_charge_state = charge_state
    battery_power = energy_produced_at_maximum_power_point - hourly_consumption
    if battery_power > 0.0:
        battery_power *= INVERTER_EFFICIENCY
    else:
        battery_power /= INVERTER_EFFICIENCY

    nominal_voltage = float(charge_matrix["nominal_voltage"])
    voltage_polynomial = np.empty(VOLTAGE_POLYNOMIAL_DEGREE + 2)
    voltage_polynomial[: VOLTAGE_POLYNOMIAL_DEGREE + 1] = voltage_poly_fit(
        charge_state / nominal_voltage, charge_matrix
    )
    voltage_polynomial[VOLTAGE_POLYNOMIAL_DEGREE + 1] = -battery_power
    current = battery_power / nominal_voltage

    residual = np.inf
    for _ in range(NEWTON_MAX_ITERATIONS):
        derivative = polynomial_derivative(voltage_polynomial, current)
        if derivative == 0.0:
            break
        current -= evaluate_polynomial(voltage_polynomial, current) / derivative
        residual = abs(evaluate_polynomial(voltage_polynomial, current))
        if residual < NEWTON_THRESHOLD:
            break

    if residual > NEWTON_THRESHOLD or abs(current) > (
        MAXIMUM_CURRENT_FRACTION_OF_BATTERY_SIZE * battery_size_ampere_hours
    ):
        return -1, charge_state, 0.0, 0.0, 0.0

    charge_state = charge_state + nominal_voltage * current
    if charge_state < 0.0:
        return (
            1,
            0.0,
            previous_charge_state,
            0.0,
            previous_charge_state - hourly_consumption,
        )
    if charge_state > energy_capacity:
        # Same as the simple / coupled-iv solvers: surplus is the Wh that
        # could not be stored. Do not scale by voltage (battery_power/current);
        # that multiplies a Wh overshoot by volts and inflates the dump.
        energy_wasted = charge_state - energy_capacity
        return 0, energy_capacity, hourly_consumption, energy_wasted, 0.0
    return 0, charge_state, hourly_consumption, 0.0, 0.0


def simulate_battery_maximum_power_point(
    hourly_power_wh: np.ndarray,
    daily_consumption: float | np.ndarray,
    battery_capacity: float,
    cutoff_percent: float,
    consumption_fraction: np.ndarray,
    charge_matrix: ChargeMatrix,
    day_mask_series: np.ndarray | None = None,
    timestamps=None,
) -> BatteryPower:
    """Battery balance using the maximum-power-point electrical solver.

    Legacy C ``-t 1``. Takes a precomputed per-step PV energy series and
    updates SOC with a battery V(I) Newton solve each step.

    Parameters
    ----------
    hourly_power_wh : ndarray
        Produced PV energy in Wh per timestamp (MPP estimate).
    daily_consumption : float or ndarray
        Constant Wh/day, one Wh/day per day, or one Wh per step.
    battery_capacity : float
        Nominal battery capacity in Wh.
    cutoff_percent : float
        Unused fraction of capacity in percent (0–100).
    consumption_fraction : ndarray
        Length-24 fractional daily load profile (legacy path).
    charge_matrix : ChargeMatrix
        Scaled battery V(I, SOC) grid.
    day_mask_series : ndarray or None, optional
        Per-step mask; days with zero sum are skipped.
    timestamps : array_like or None, optional
        Series timestamps for calendar-day grouping.

    Returns
    -------
    BatteryPower
        Full-length balance series.
    """
    energy_capacity = battery_capacity * (1.0 - cutoff_percent / 100.0)
    battery_size_ampere_hours = energy_capacity / float(
        charge_matrix["nominal_voltage"]
    )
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

    number_of_steps = produced_active.size
    energy_contribution = np.zeros(number_of_steps)
    energy_wasted = np.zeros(number_of_steps)
    energy_deficit = np.zeros(number_of_steps)
    state_of_charge = np.empty(number_of_steps)
    charge_state = energy_capacity

    for step_index in range(number_of_steps):
        _status, charge_state, energy_used, surplus, missing = (
            _energy_contribution_maximum_power_point(
                hourly_consumption=float(consumption_active[step_index]),
                energy_produced_at_maximum_power_point=INVERTER_EFFICIENCY
                * float(produced_active[step_index]),
                charge_matrix=charge_matrix,
                battery_size_ampere_hours=battery_size_ampere_hours,
                energy_capacity=energy_capacity,
                charge_state=charge_state,
            )
        )
        energy_contribution[step_index] = energy_used
        energy_wasted[step_index] = surplus
        energy_deficit[step_index] = missing
        state_of_charge[step_index] = charge_state

    return scatter_battery_power(
        produced_full=produced,
        consumption_full=consumption_full,
        active_day_indices=active_day_indices,
        state_of_charge_active=state_of_charge,
        energy_used_active=energy_contribution,
        energy_surplus_active=energy_wasted,
        energy_deficit_active=energy_deficit,
        energy_capacity_wh=energy_capacity,
        day_index=day_index,
    )
