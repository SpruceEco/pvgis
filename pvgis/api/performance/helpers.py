from pvgis.constants import (
    ENERGY_UNIT,
    ENERGY_UNIT_K,
    ENERGY_UNIT_K_PER_DAY,
    ENERGY_UNIT_PER_DAY,
    IRRADIANCE_UNIT,
    IRRADIANCE_UNIT_K,
    IRRADIATION_UNIT,
    IRRADIATION_UNIT_K,
    POWER_UNIT,
    POWER_UNIT_K,
)
import numpy

# Accept common textual aliases in addition to canonical constants
IRRADIANCE_UNIT_ALIASES = {IRRADIANCE_UNIT, "W/m^2"}
IRRADIATION_UNIT_ALIASES = {IRRADIATION_UNIT, "Wh/m^2"}
POWER_UNIT_ALIASES = {POWER_UNIT, "W"}
ENERGY_UNIT_ALIASES = {ENERGY_UNIT, "Wh"}
ENERGY_PER_DAY_UNIT_ALIASES = {ENERGY_UNIT_PER_DAY, "Wh/day"}


def kilofy_unit(value, unit="W", threshold=1000):
    """Converts the unit of a given scalar value to its kilo-equivalent if
    its absolute value is greater than or equal to the threshold.

    This function is kept as a public API wrapper and delegates to
    _convert_value_unit.
    """
    new_value, new_unit = _convert_value_unit(value, unit, threshold)
    return new_value, new_unit


def value_unit(value, unit, threshold=1000):
    """Build a ``{value, unit}`` pair, kilofying when the magnitude warrants it.

    Lists and array-like energy totals are converted as a whole (same rule as
    :func:`kilofy_unit`: max absolute value vs ``threshold``).
    """
    if isinstance(value, (list, tuple)):
        value = numpy.asarray(value, dtype=float)
    value, unit = kilofy_unit(value, unit, threshold)
    if isinstance(value, numpy.ndarray):
        value = value.tolist()
    elif hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            value = value.item()
        except Exception:
            pass
    return {"value": value, "unit": unit}


def _convert_value_unit(value, unit, threshold=1000):
    """Apply kilofy conversion to a scalar or numpy array based on unit.

    - Arrays are converted if their max absolute value >= threshold.
    - Scalars are converted if their absolute value >= threshold.
    """
    if value is None:
        return value, unit

    # Handle list/tuple energy totals the same way as arrays
    if isinstance(value, (list, tuple)):
        value = numpy.asarray(value, dtype=float)

    # Handle numpy arrays (and array-like sequences)
    if isinstance(value, numpy.ndarray):
        if value.size == 0:
            return value, unit
        try:
            abs_max = numpy.nanmax(numpy.abs(value.astype(float)))
        except Exception:
            return value, unit
        if abs_max >= threshold and unit in IRRADIANCE_UNIT_ALIASES:
            return value / 1000, IRRADIANCE_UNIT_K
        if abs_max >= threshold and unit in IRRADIATION_UNIT_ALIASES:
            return value / 1000, IRRADIATION_UNIT_K
        if abs_max >= threshold and unit in POWER_UNIT_ALIASES:
            return value / 1000, POWER_UNIT_K
        if abs_max >= threshold and unit in ENERGY_UNIT_ALIASES:
            return value / 1000, ENERGY_UNIT_K
        if abs_max >= threshold and unit in ENERGY_PER_DAY_UNIT_ALIASES:
            return value / 1000, ENERGY_UNIT_K_PER_DAY
        return value, unit

    # Handle numpy scalar types
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            value = value.item()
        except Exception:
            return value, unit

    # Handle Python scalars
    if isinstance(value, (int, float)):
        if abs(value) >= threshold and unit in IRRADIANCE_UNIT_ALIASES:
            return value / 1000, IRRADIANCE_UNIT_K
        if abs(value) >= threshold and unit in IRRADIATION_UNIT_ALIASES:
            return value / 1000, IRRADIATION_UNIT_K
        if abs(value) >= threshold and unit in POWER_UNIT_ALIASES:
            return value / 1000, POWER_UNIT_K
        if abs(value) >= threshold and unit in ENERGY_UNIT_ALIASES:
            return value / 1000, ENERGY_UNIT_K
        if abs(value) >= threshold and unit in ENERGY_PER_DAY_UNIT_ALIASES:
            return value / 1000, ENERGY_UNIT_K_PER_DAY
        return value, unit

    # Unsupported types: leave unchanged
    return value, unit


def kilofy_value_unit_pairs(obj, threshold=1000):
    """Recursively traverse nested dicts/lists and kilofy any {value, unit(s)} pairs.

    Entries with both ``value`` and ``unit`` or ``units`` are converted.
    Values can be scalars or numpy arrays; unit strings are updated accordingly.
    """
    if isinstance(obj, dict):
        unit_key = "unit" if "unit" in obj else ("units" if "units" in obj else None)
        if "value" in obj and unit_key is not None:
            new_value, new_unit = _convert_value_unit(
                obj.get("value"), obj.get(unit_key), threshold
            )
            obj["value"] = new_value
            obj[unit_key] = new_unit
        # Then recurse into children
        for key, val in list(obj.items()):
            obj[key] = kilofy_value_unit_pairs(val, threshold)
        return obj
    if isinstance(obj, list):
        return [kilofy_value_unit_pairs(v, threshold) for v in obj]
    if isinstance(obj, tuple):
        return tuple(kilofy_value_unit_pairs(v, threshold) for v in obj)
    return obj
