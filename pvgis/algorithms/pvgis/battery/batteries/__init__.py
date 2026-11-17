"""Registered battery chemistries for off-grid charge matrices."""

from pvgis.algorithms.pvgis.battery.batteries.battery_type import (
    BatteryTypeSpec,
    battery_type_table,
    require_battery_keys,
)
from pvgis.algorithms.pvgis.battery.batteries.li_ion_12v import (
    LI_ION_12V,
    LI_ION_12V_BATTERY_TYPE,
    LI_ION_12V_CURRENT,
    LI_ION_12V_STATE_OF_CHARGE,
    LI_ION_12V_VOLTAGE,
)

BATTERY_TYPES: dict[str, BatteryTypeSpec] = {
    LI_ION_12V_BATTERY_TYPE["id"]: LI_ION_12V_BATTERY_TYPE,
}


def get_battery_type(battery_type_id: str) -> BatteryTypeSpec:
    """Look up a registered battery chemistry by id.

    Parameters
    ----------
    battery_type_id : str
        Identifier such as ``\"LI-ION-12V\"``.

    Returns
    -------
    dict
        Chemistry mapping with ``id``, ``nominal_voltage``, ``current``,
        ``state_of_charge``, and ``voltage``.

    Raises
    ------
    KeyError
        If ``battery_type_id`` is not registered.
    """
    try:
        battery_type = BATTERY_TYPES[battery_type_id]
    except KeyError as error:
        known = ", ".join(sorted(BATTERY_TYPES))
        raise KeyError(
            f"Unknown battery type {battery_type_id!r}. Known types: {known}."
        ) from error
    require_battery_keys(battery_type)
    return battery_type


__all__ = [
    "BATTERY_TYPES",
    "BatteryTypeSpec",
    "LI_ION_12V",
    "LI_ION_12V_BATTERY_TYPE",
    "LI_ION_12V_CURRENT",
    "LI_ION_12V_STATE_OF_CHARGE",
    "LI_ION_12V_VOLTAGE",
    "battery_type_table",
    "get_battery_type",
    "require_battery_keys",
]
