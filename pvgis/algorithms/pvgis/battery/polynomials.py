"""Legacy polynomial fits for battery voltage and PV current curves.

Coefficients are ascending powers: ``c0 + c1·x + c2·x² + …``.
"""

import numpy as np
from numpy.polynomial.polynomial import polyfit, polyval

from pvgis.constants import (
    CURRENT_POLYNOMIAL_DEGREE,
    DISCHARGE_VOLTAGE_POLYNOMIAL_DEGREE,
    VOLTAGE_POLYNOMIAL_DEGREE,
)
from pvgis.algorithms.pvgis.battery.matrices import (
    ChargeMatrix,
    PowerMatrix,
    power_from_matrix,
    voltage_from_charge_matrix,
)


def evaluate_polynomial(coefficients: np.ndarray, x_value: float) -> float:
    """Evaluate a polynomial at one ``x`` value.

    Parameters
    ----------
    coefficients : ndarray
        Ascending-power coefficients ``c0, c1, …``.
    x_value : float
        Point at which to evaluate.

    Returns
    -------
    float
        ``polyval(x_value, coefficients)``.
    """
    return float(polyval(x_value, coefficients))


def polynomial_derivative(coefficients: np.ndarray, x_value: float) -> float:
    """Evaluate the first derivative of a polynomial at one ``x`` value.

    Parameters
    ----------
    coefficients : ndarray
        Ascending-power coefficients ``c0, c1, …``.
    x_value : float
        Point at which to evaluate the derivative.

    Returns
    -------
    float
        Derivative value; ``0.0`` if the polynomial has degree less than 1.

    Notes
    -----
    For ``p(x) = Σ cₖ xᵏ`` (ascending coeffs), the derivative is
    ``p'(x) = Σₖ₌₁ k·cₖ·xᵏ⁻¹``. Newton steps in the electrical solvers
    need this slope of the fitted ``I(V)`` / ``V(I)`` curves.
    """
    coeffs = np.asarray(coefficients, dtype=float).reshape(-1)
    if coeffs.size < 2:
        return 0.0
    degrees = np.arange(1, coeffs.size)
    return float(np.sum(degrees * coeffs[1:] * np.power(x_value, degrees - 1)))


def current_poly_fit(
    peak_power: float,
    irradiance: float,
    temperature: float,
    power_matrix: PowerMatrix,
) -> np.ndarray:
    """Fit PV current versus voltage at one irradiance and temperature.

    Parameters
    ----------
    peak_power : float
        Array peak power in watts (caller scales kWp if needed).
    irradiance : float
        Plane-of-array irradiance in W/m².
    temperature : float
        Module (or cell) temperature in °C.
    power_matrix : PowerMatrix
        PV power samples on temperature × irradiance × voltage.

    Returns
    -------
    ndarray
        Ascending-power coefficients of degree
        ``CURRENT_POLYNOMIAL_DEGREE``.
    """
    voltages = np.asarray(power_matrix["voltages"], dtype=float)
    currents = np.array(
        [
            power_from_matrix(irradiance, temperature, float(voltage), power_matrix)
            * peak_power
            / float(voltage)
            for voltage in voltages
        ]
    )
    return polyfit(voltages, currents, CURRENT_POLYNOMIAL_DEGREE)


def voltage_poly_fit(charge_state: float, charge_matrix: ChargeMatrix) -> np.ndarray:
    """Fit battery voltage versus current at one charge state.

    Parameters
    ----------
    charge_state : float
        Battery state of charge on the charge-matrix axis (ampere-hours).
    charge_matrix : ChargeMatrix
        Scaled battery voltage grid.

    Returns
    -------
    ndarray
        Ascending-power coefficients of degree
        ``VOLTAGE_POLYNOMIAL_DEGREE``.
    """
    currents = np.asarray(charge_matrix["currents"], dtype=float)
    voltages = np.array(
        [
            voltage_from_charge_matrix(float(current), charge_state, charge_matrix)
            for current in currents
        ]
    )
    return polyfit(currents, voltages, VOLTAGE_POLYNOMIAL_DEGREE)


def discharge_voltage_poly_fit(
    charge_state: float,
    charge_matrix: ChargeMatrix,
) -> np.ndarray:
    """Fit battery voltage versus leading discharge currents.

    Parameters
    ----------
    charge_state : float
        Battery state of charge on the charge-matrix axis (ampere-hours).
    charge_matrix : ChargeMatrix
        Scaled battery voltage grid; only the first
        ``n_discharge_currents`` currents are used.

    Returns
    -------
    ndarray
        Ascending-power coefficients of degree
        ``DISCHARGE_VOLTAGE_POLYNOMIAL_DEGREE``.
    """
    currents = np.asarray(charge_matrix["currents"], dtype=float)
    n_discharge = int(charge_matrix["n_discharge_currents"])
    currents = currents[:n_discharge]
    voltages = np.array(
        [
            voltage_from_charge_matrix(float(current), charge_state, charge_matrix)
            for current in currents
        ]
    )
    return polyfit(currents, voltages, DISCHARGE_VOLTAGE_POLYNOMIAL_DEGREE)
