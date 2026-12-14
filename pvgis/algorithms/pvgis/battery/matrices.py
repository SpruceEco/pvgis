"""Charge and power lookup matrices with legacy axis interpolation.

Each matrix is a plain dict:

``ChargeMatrix`` keys
    - ``currents`` (ndarray): current axis in amperes (negative = discharge)
    - ``charge_states`` (ndarray): state-of-charge axis in ampere-hours
    - ``voltages`` (ndarray): shape ``(n_currents, n_charge_states)`` volts
    - ``n_discharge_currents`` (int): count of leading negative currents
    - ``nominal_voltage`` (float): pack nominal voltage (Wh ↔ Ah)

``PowerMatrix`` keys
    - ``irradiances`` (ndarray): irradiance axis in W/m²
    - ``temperatures`` (ndarray): temperature axis in °C
    - ``voltages`` (ndarray): voltage axis in volts
    - ``powers`` (ndarray): shape
      ``(n_temperatures, n_irradiances, n_voltages)`` relative power
"""

from __future__ import annotations

from typing import Mapping

import numpy as np
import polars as pl

from pvgis.constants import NOMINAL_BATTERY_VOLTAGE

ChargeMatrix = Mapping[str, object]
PowerMatrix = Mapping[str, object]


def require_charge_matrix_keys(charge_matrix: ChargeMatrix) -> None:
    """Raise ``KeyError`` if a charge matrix dict is missing required keys.

    Parameters
    ----------
    charge_matrix : Mapping
        Charge matrix expected to contain ``currents``, ``charge_states``,
        ``voltages``, ``n_discharge_currents``, and ``nominal_voltage``.

    Raises
    ------
    KeyError
        If any required key is absent.
    """
    required = (
        "currents",
        "charge_states",
        "voltages",
        "n_discharge_currents",
        "nominal_voltage",
    )
    missing = [key for key in required if key not in charge_matrix]
    if missing:
        raise KeyError("Charge matrix is missing keys: " + ", ".join(missing))


def require_power_matrix_keys(power_matrix: PowerMatrix) -> None:
    """Raise ``KeyError`` if a power matrix dict is missing required keys.

    Parameters
    ----------
    power_matrix : Mapping
        Power matrix expected to contain ``irradiances``, ``temperatures``,
        ``voltages``, and ``powers``.

    Raises
    ------
    KeyError
        If any required key is absent.
    """
    required = ("irradiances", "temperatures", "voltages", "powers")
    missing = [key for key in required if key not in power_matrix]
    if missing:
        raise KeyError("Power matrix is missing keys: " + ", ".join(missing))


def scale_charge_matrix(
    table: pl.DataFrame,
    battery_size: float,
    battery_cutoff: float,
    nominal_voltage: float = NOMINAL_BATTERY_VOLTAGE,
) -> dict[str, object]:
    """Scale a current × charge-state voltage table to a battery size.

    Parameters
    ----------
    table : polars.DataFrame
        Columns ``current``, ``charge_state``, ``voltage`` (normalised
        C-rate and SOC fractions before scaling).
    battery_size : float
        Usable battery size in ampere-hours.
    battery_cutoff : float
        Fractional SOC cutoff subtracted before scaling charge states.
    nominal_voltage : float, optional
        Pack nominal voltage stored on the returned matrix for solvers.

    Returns
    -------
    dict
        Charge matrix with axes scaled by ``battery_size``; voltages
        unchanged.
    """
    ordered = table.select(["current", "charge_state", "voltage"]).sort(
        ["current", "charge_state"]
    )
    currents = ordered.get_column("current").unique().sort().to_numpy()
    charge_states = ordered.get_column("charge_state").unique().sort().to_numpy()
    voltages = (
        ordered.get_column("voltage")
        .to_numpy()
        .reshape(currents.size, charge_states.size)
    )
    return {
        "currents": np.asarray(currents * battery_size, dtype=float),
        "charge_states": np.asarray(
            (charge_states - battery_cutoff) * battery_size, dtype=float
        ),
        "voltages": np.asarray(voltages, dtype=float),
        "n_discharge_currents": int(np.searchsorted(currents, 0.0)),
        "nominal_voltage": float(nominal_voltage),
    }


def _bracket(value: float, axis: np.ndarray, *, clamp: bool) -> tuple[float, int]:
    """Locate the lower index of the axis interval containing ``value``.

    Parameters
    ----------
    value : float
        Query coordinate.
    axis : ndarray
        Sorted 1-D axis.
    clamp : bool
        If ``True``, clamp ``value`` to the axis ends; otherwise allow
        extrapolation beyond the ends while still returning an end
        interval index.

    Returns
    -------
    value : float
        Possibly clamped query.
    lower : int
        Lower index of the bracketing interval.
    """
    if value < axis[0]:
        return (float(axis[0]) if clamp else float(value)), 0
    if value >= axis[-1]:
        return (float(axis[-1]) if clamp else float(value)), int(axis.size - 2)
    return float(value), int(np.searchsorted(axis, value, side="right") - 1)


def _fraction(value: float, axis: np.ndarray, lower: int) -> float:
    """Linear weight of ``value`` within ``axis[lower:lower+2]``.

    Parameters
    ----------
    value : float
        Query coordinate on the axis.
    axis : ndarray
        Sorted 1-D axis.
    lower : int
        Lower index of the bracketing interval.

    Returns
    -------
    float
        Fraction in ``[0, 1]`` when ``value`` lies inside the interval.
    """
    return (value - float(axis[lower])) / float(axis[lower + 1] - axis[lower])


def voltage_from_charge_matrix(
    current: float,
    battery_state: float,
    charge_matrix: ChargeMatrix,
) -> float:
    """Interpolate battery voltage at a current and charge state.

    Parameters
    ----------
    current : float
        Battery current in amperes (negative = discharge).
    battery_state : float
        State of charge in ampere-hours on the charge-matrix axis.
    charge_matrix : ChargeMatrix
        Scaled voltage grid dict.

    Returns
    -------
    float
        Interpolated voltage in volts.

    Notes
    -----
    Uses independent linear increments along each axis added to the
    lower corner (legacy formula; not full bilinear cross terms).
    """
    require_charge_matrix_keys(charge_matrix)
    currents = np.asarray(charge_matrix["currents"], dtype=float)
    charge_states = np.asarray(charge_matrix["charge_states"], dtype=float)
    voltages = np.asarray(charge_matrix["voltages"], dtype=float)
    current, current_index = _bracket(current, currents, clamp=True)
    battery_state, state_of_charge_index = _bracket(
        battery_state, charge_states, clamp=True
    )
    base = float(voltages[current_index, state_of_charge_index])
    return (
        base
        + _fraction(current, currents, current_index)
        * (float(voltages[current_index + 1, state_of_charge_index]) - base)
        + _fraction(battery_state, charge_states, state_of_charge_index)
        * (float(voltages[current_index, state_of_charge_index + 1]) - base)
    )


def power_from_matrix(
    irradiance: float,
    temperature: float,
    voltage: float,
    power_matrix: PowerMatrix,
) -> float:
    """Interpolate PV power from the temperature × irradiance × voltage grid.

    Parameters
    ----------
    irradiance : float
        Irradiance in W/m² (may extrapolate beyond the axis).
    temperature : float
        Temperature in °C (clamped to the axis).
    voltage : float
        Operating voltage in volts (clamped to the axis).
    power_matrix : PowerMatrix
        Relative power samples dict.

    Returns
    -------
    float
        Interpolated relative power.

    Notes
    -----
    Uses independent linear increments along each axis added to the
    lower corner (legacy formula).
    """
    require_power_matrix_keys(power_matrix)
    temperatures = np.asarray(power_matrix["temperatures"], dtype=float)
    irradiances = np.asarray(power_matrix["irradiances"], dtype=float)
    voltages = np.asarray(power_matrix["voltages"], dtype=float)
    powers = np.asarray(power_matrix["powers"], dtype=float)
    temperature, temperature_index = _bracket(temperature, temperatures, clamp=True)
    irradiance, irradiance_index = _bracket(irradiance, irradiances, clamp=False)
    voltage, voltage_index = _bracket(voltage, voltages, clamp=True)
    base = float(powers[temperature_index, irradiance_index, voltage_index])
    return (
        base
        + _fraction(temperature, temperatures, temperature_index)
        * (float(powers[temperature_index + 1, irradiance_index, voltage_index]) - base)
        + _fraction(irradiance, irradiances, irradiance_index)
        * (float(powers[temperature_index, irradiance_index + 1, voltage_index]) - base)
        + _fraction(voltage, voltages, voltage_index)
        * (float(powers[temperature_index, irradiance_index, voltage_index + 1]) - base)
    )
