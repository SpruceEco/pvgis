"""Registered PV power surfaces for off-grid coupled-iv."""

from pvgis.algorithms.pvgis.battery.photovoltaic.csi import (
    CSI_IRRADIANCE,
    CSI_POWER,
    CSI_POWER_MATRIX,
    CSI_POWER_TYPE,
    CSI_TEMPERATURE,
    CSI_VOLTAGE,
)
from pvgis.algorithms.pvgis.battery.photovoltaic.power_type import (
    PowerType,
    power_type_matrix,
    require_power_type_keys,
)

POWER_TYPES: dict[str, PowerType] = {
    CSI_POWER_TYPE["id"]: CSI_POWER_TYPE,
}


def get_power_type(power_type_id: str) -> PowerType:
    """Look up a registered PV power surface by id.

    Parameters
    ----------
    power_type_id : str
        Identifier such as ``\"csi\"``.

    Returns
    -------
    dict
        Power-type mapping with ``id``, ``irradiances``, ``temperatures``,
        ``voltages``, and ``powers``.

    Raises
    ------
    KeyError
        If ``power_type_id`` is not registered.
    """
    try:
        power_type = POWER_TYPES[power_type_id]
    except KeyError as error:
        known = ", ".join(sorted(POWER_TYPES))
        raise KeyError(
            f"Unknown power type {power_type_id!r}. Known types: {known}."
        ) from error
    require_power_type_keys(power_type)
    return power_type


__all__ = [
    "CSI_IRRADIANCE",
    "CSI_POWER",
    "CSI_POWER_MATRIX",
    "CSI_POWER_TYPE",
    "CSI_TEMPERATURE",
    "CSI_VOLTAGE",
    "POWER_TYPES",
    "PowerType",
    "get_power_type",
    "power_type_matrix",
    "require_power_type_keys",
]
