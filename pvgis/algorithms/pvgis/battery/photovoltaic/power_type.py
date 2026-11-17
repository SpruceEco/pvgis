"""PV power-surface helpers for off-grid coupled-iv.

Each power type is a plain dict with keys:

- ``id`` (str)
- ``irradiances`` (sequence of W/m²)
- ``temperatures`` (sequence of °C)
- ``voltages`` (sequence of V)
- ``powers`` (nested sequence, shape
  ``(n_temperatures, n_irradiances, n_voltages)`` relative power)
"""

from __future__ import annotations

from typing import Mapping

import numpy as np

from pvgis.algorithms.pvgis.battery.matrices import PowerMatrix

PowerType = Mapping[str, object]


def require_power_type_keys(power_type: PowerType) -> None:
    """Raise ``KeyError`` if a power-type dict is missing required keys.

    Parameters
    ----------
    power_type : Mapping
        Power-type dict expected to contain ``id``, ``irradiances``,
        ``temperatures``, ``voltages``, and ``powers``.

    Raises
    ------
    KeyError
        If any required key is absent.
    """
    required = (
        "id",
        "irradiances",
        "temperatures",
        "voltages",
        "powers",
    )
    missing = [key for key in required if key not in power_type]
    if missing:
        raise KeyError(
            "Power type is missing keys: " + ", ".join(missing)
        )


def power_type_matrix(power_type: PowerType) -> PowerMatrix:
    """Return a solver ``PowerMatrix`` dict from a registered power type.

    Parameters
    ----------
    power_type : Mapping
        Power-type dict with axis sequences and a nested ``powers`` grid.

    Returns
    -------
    dict
        Keys ``irradiances``, ``temperatures``, ``voltages``, ``powers``.
    """
    require_power_type_keys(power_type)
    return {
        "irradiances": np.asarray(power_type["irradiances"], dtype=float),
        "temperatures": np.asarray(power_type["temperatures"], dtype=float),
        "voltages": np.asarray(power_type["voltages"], dtype=float),
        "powers": np.asarray(power_type["powers"], dtype=float),
    }
