from enum import StrEnum


class PhotovoltaicModel(StrEnum):
    """How hourly photovoltaic energy for the battery is produced.

    Attributes
    ----------
    simplified
        Inclined (POA) irradiance × system efficiency × peak power (kWp).
    pvgis
        :func:`~pvgis.api.power.photovoltaic.calculate_photovoltaic_power_output_series`.
    """

    simplified = "Simplified"
    pvgis = "PVGIS"


class BatteryModel(StrEnum):
    """How the battery state of charge is updated each hour.

    Attributes
    ----------
    simple
        Wh SOC balance (legacy C ``-t 0``).
    maximum_power_point
        Battery V(I) Newton solve on a Wh series (C ``-t 1``).
    coupled_iv
        Coupled PV I(V) + battery V(I) Newton solve (C ``-t 2``).
    """

    simple = "Simple"
    maximum_power_point = "Maximum-Power-Point"
    coupled_iv = "Coupled-IV"


class BatteryType(StrEnum):
    """Built-in battery chemistry / voltage table.

    Attributes
    ----------
    li_ion_12v
        Legacy 12 V Li-ion charge matrix.
    """

    li_ion_12v = "LI-ION-12V"


class ConsumptionAlignment(StrEnum):
    """How the built-in hourly consumption profile is aligned to the series.

    Attributes
    ----------
    timezone
        Local civil hours via timestamps and timezone (or location via
        ``timezonefinder`` when timezone is UTC).
    longitude
        Legacy C-style roll by ``trunc(longitude / 15)`` hours.
    """

    timezone = "timezone"
    longitude = "longitude"
