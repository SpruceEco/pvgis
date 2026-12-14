"""Coupled PV I(V) and battery V(I) solver (C ``-t 2``)."""

import numpy as np

from pvgis import BatteryPower
from pvgis.constants import (
    INITIAL_CURRENT_FRACTION_OF_MAX_CHARGE,
    MODULE_TEMPERATURE_COEFFICIENT,
    NEWTON_MAX_ITERATIONS,
    NEWTON_THRESHOLD,
    RADIATION_CUTOFF,
    START_VOLTAGE,
    WATTS_PER_KILOWATT,
)
from pvgis.algorithms.pvgis.battery.days import (
    active_day_views,
    infer_timestep_hours,
    scatter_battery_power,
    truncate_to_complete_days,
)
from pvgis.algorithms.pvgis.battery.matrices import ChargeMatrix, PowerMatrix
from pvgis.algorithms.pvgis.battery.polynomials import (
    current_poly_fit,
    evaluate_polynomial,
    polynomial_derivative,
    voltage_poly_fit,
)


def simulate_battery_coupled_iv(
    hourly_irradiance: np.ndarray,
    hourly_temperature: np.ndarray,
    daily_consumption: float | np.ndarray,
    peak_power: float,
    battery_capacity: float,
    cutoff_percent: float,
    consumption_fraction: np.ndarray,
    charge_matrix: ChargeMatrix,
    power_matrix: PowerMatrix,
    timestamps=None,
    timestep_hours: float | None = None,
) -> BatteryPower:
    """Coupled PV I(V) and battery V(I) Newton–Raphson solve.

    Legacy C ``-t 2``. Each step fits PV current vs voltage and battery
    voltage vs current, then solves for a common operating point with
    the load. Instantaneous power (W) is converted to Wh with
    ``timestep_hours``.

    Parameters
    ----------
    hourly_irradiance : ndarray
        Plane-of-array irradiance in W/m² per timestamp.
    hourly_temperature : ndarray
        Ambient (or module) temperature in °C; a scalar is repeated.
        A series must match ``hourly_irradiance`` length and is truncated
        to complete calendar days with the same timestamps.
    daily_consumption : float or ndarray
        Constant Wh/day, one Wh/day per day, or one Wh per step.
    peak_power : float
        Array peak power in kWp.
    battery_capacity : float
        Nominal battery capacity in Wh.
    cutoff_percent : float
        Unused fraction of capacity in percent (0–100).
    consumption_fraction : ndarray
        Length-24 fractional daily load profile (legacy path).
    charge_matrix : ChargeMatrix
        Scaled battery V(I, SOC) grid.
    power_matrix : PowerMatrix
        PV relative power vs irradiance, temperature, and voltage.
    timestamps : array_like or None, optional
        Series timestamps for calendar-day grouping and Δt inference.
    timestep_hours : float or None, optional
        Hours per step for W→Wh. Inferred from ``timestamps`` when omitted.

    Returns
    -------
    BatteryPower
        Full-length balance series.
    """
    energy_capacity = battery_capacity * (1.0 - cutoff_percent / 100.0)
    irradiance = np.asarray(hourly_irradiance, dtype=float).reshape(-1)
    temperature = np.asarray(hourly_temperature, dtype=float).reshape(-1)
    if temperature.size <= 1:
        fill = float(temperature[0]) if temperature.size == 1 else 0.0
        temperature = np.full(irradiance.size, fill)
    elif temperature.size != irradiance.size:
        raise ValueError(
            "Temperature series length "
            f"({temperature.size}) must match irradiance "
            f"({irradiance.size}) before day truncation."
        )
    pre_timestamps = timestamps
    irradiance, timestamps, day_index = truncate_to_complete_days(
        irradiance, pre_timestamps
    )
    temperature, _, _ = truncate_to_complete_days(temperature, pre_timestamps)
    if timestep_hours is None:
        timestep_hours = (
            infer_timestep_hours(timestamps) if timestamps is not None else 1.0
        )

    consumption_flat = None
    consumption = np.asarray(daily_consumption, dtype=float).reshape(-1)
    if consumption.size == irradiance.size:
        consumption_flat = consumption

    (
        irradiance_active,
        consumption_active,
        _months,
        active_day_indices,
        consumption_full,
        day_index,
    ) = active_day_views(
        irradiance,
        daily_consumption,
        consumption_fraction,
        irradiance,
        timestamps,
        day_index=day_index,
        consumption_flat=consumption_flat,
    )
    active_step_mask = np.isin(day_index, active_day_indices)
    temperature_active = temperature[active_step_mask]
    produced_placeholder = np.zeros_like(irradiance)

    if active_day_indices.size == 0:
        return scatter_battery_power(
            produced_full=produced_placeholder,
            consumption_full=consumption_full,
            active_day_indices=active_day_indices,
            state_of_charge_active=np.array([]),
            energy_used_active=np.array([]),
            energy_surplus_active=np.array([]),
            energy_deficit_active=np.array([]),
            energy_capacity_wh=energy_capacity,
            day_index=day_index,
        )

    number_of_steps = irradiance_active.size
    energy_produced = np.zeros(number_of_steps)
    energy_wasted = np.zeros(number_of_steps)
    energy_deficit = np.zeros(number_of_steps)
    state_of_charge = np.empty(number_of_steps)
    charge_state = energy_capacity
    peak_power_watts = peak_power * WATTS_PER_KILOWATT

    for step_index in range(number_of_steps):
        load = float(consumption_active[step_index])
        local_irradiance = float(irradiance_active[step_index])
        if local_irradiance < RADIATION_CUTOFF:
            power_watts = 0.0
        else:
            local_temperature = (
                float(temperature_active[step_index])
                + MODULE_TEMPERATURE_COEFFICIENT * local_irradiance
            )
            voltage = START_VOLTAGE
            currents = np.asarray(charge_matrix["currents"], dtype=float)
            nominal_voltage = float(charge_matrix["nominal_voltage"])
            current = INITIAL_CURRENT_FRACTION_OF_MAX_CHARGE * float(currents[-1])
            current_polynomial = current_poly_fit(
                peak_power_watts, local_irradiance, local_temperature, power_matrix
            )
            voltage_polynomial = voltage_poly_fit(
                charge_state / nominal_voltage, charge_matrix
            )
            # Load as average watts over the step for the electrical solve.
            load_watts = load / timestep_hours if timestep_hours else load
            load_current = load_watts / nominal_voltage
            for _ in range(NEWTON_MAX_ITERATIONS):
                current_function_value = evaluate_polynomial(
                    current_polynomial, voltage
                )
                voltage_function_value = evaluate_polynomial(
                    voltage_polynomial, current
                )
                current_derivative = polynomial_derivative(current_polynomial, voltage)
                voltage_derivative = polynomial_derivative(voltage_polynomial, current)
                denominator = 1.0 - current_derivative * voltage_derivative
                if denominator == 0.0:
                    break
                new_current = (
                    -(current + load_current - current_function_value)
                    + (1.0 - current_derivative * voltage_derivative) * current
                    - current_derivative * (voltage - voltage_function_value)
                ) / denominator
                new_voltage = (
                    voltage
                    + voltage_derivative * (new_current - current)
                    - (voltage - voltage_function_value)
                )
                residual = (
                    new_voltage - evaluate_polynomial(voltage_polynomial, new_current)
                ) ** 2 + (
                    new_current
                    + load_current
                    - evaluate_polynomial(current_polynomial, new_voltage)
                ) ** 2
                voltage = new_voltage
                current = new_current
                if residual < NEWTON_THRESHOLD:
                    break
            power_watts = voltage * (current + load_current)

        energy_step = power_watts * timestep_hours
        charge_state += energy_step - load
        surplus_energy = 0.0
        missing = 0.0
        if charge_state < 0.0:
            missing = -charge_state
            charge_state = 0.0
        if charge_state > energy_capacity:
            surplus_energy = charge_state - energy_capacity
            charge_state = energy_capacity
        energy_produced[step_index] = energy_step
        energy_wasted[step_index] = surplus_energy
        energy_deficit[step_index] = missing
        state_of_charge[step_index] = charge_state

    energy_kept = energy_produced - energy_wasted
    return scatter_battery_power(
        produced_full=produced_placeholder,
        consumption_full=consumption_full,
        active_day_indices=active_day_indices,
        state_of_charge_active=state_of_charge,
        energy_used_active=energy_kept,
        energy_surplus_active=energy_wasted,
        energy_deficit_active=energy_deficit,
        energy_capacity_wh=energy_capacity,
        produced_active=energy_produced,
        day_index=day_index,
    )
