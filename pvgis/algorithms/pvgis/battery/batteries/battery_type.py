"""Battery chemistry helpers for off-grid charge matrices.

Each chemistry is a plain dict with keys:

- ``id`` (str)
- ``nominal_voltage`` (float)
- ``current`` (sequence of C-rates; negative = discharge)
- ``state_of_charge`` (sequence of fractions of battery size)
- ``voltage`` (nested sequence, shape ``(n_current, n_state_of_charge)``)
"""

from __future__ import annotations

from typing import Mapping

import numpy as np
import polars as pl

BatteryTypeSpec = Mapping[str, object]


def battery_type_table(battery_type: BatteryTypeSpec) -> pl.DataFrame:
    """Return a long-form Polars table for :func:`scale_charge_matrix`.

    Parameters
    ----------
    battery_type : Mapping
        Chemistry dict with ``current``, ``state_of_charge``, and ``voltage``.

    Returns
    -------
    polars.DataFrame
        Columns ``current``, ``charge_state``, ``voltage``.
    """
    current = np.asarray(battery_type["current"], dtype=float)
    charge_state = np.asarray(battery_type["state_of_charge"], dtype=float)
    voltage = np.asarray(battery_type["voltage"], dtype=float)
    current_grid, state_grid = np.meshgrid(current, charge_state, indexing="ij")
    return pl.DataFrame(
        {
            "current": current_grid.ravel(),
            "charge_state": state_grid.ravel(),
            "voltage": voltage.ravel(),
        }
    )


def require_battery_keys(battery_type: BatteryTypeSpec) -> None:
    """Raise ``KeyError`` if a chemistry dict is missing required keys.

    Parameters
    ----------
    battery_type : Mapping
        Chemistry dict expected to contain ``id``, ``nominal_voltage``,
        ``current``, ``state_of_charge``, and ``voltage``.

    Raises
    ------
    KeyError
        If any required key is absent.
    """
    required = (
        "id",
        "nominal_voltage",
        "current",
        "state_of_charge",
        "voltage",
    )
    missing = [key for key in required if key not in battery_type]
    if missing:
        raise KeyError(
            "Battery type is missing keys: " + ", ".join(missing)
        )
