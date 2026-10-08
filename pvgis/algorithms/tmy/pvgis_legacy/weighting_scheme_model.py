"""Weighting schemes for the legacy PVGIS ``tmy_hourly`` TMY implementation."""

from __future__ import annotations

from enum import Enum
from typing import Dict

from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme
from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable


class PvgisLegacyMeteorologicalVariable(str, Enum):
    """Meteorological variables used by legacy ``tmy_hourly`` month selection."""

    MEAN_DRY_BULB_TEMPERATURE = MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE.value
    MEAN_RELATIVE_HUMIDITY = MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY.value
    MEAN_WIND_SPEED = MeteorologicalVariable.MEAN_WIND_SPEED.value
    GLOBAL_HORIZONTAL_IRRADIANCE = (
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE.value
    )
    LEGACY_BEAM_COEFFICIENT = "mean_legacy_beam_coefficient"
    DIFFUSE_HORIZONTAL_IRRADIANCE = (
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE.value
    )


PVGIS_LEGACY_TMY_REFERENCE = (
    "Huld, T., Paietta, E., Zangheri, P., & Pinedo Pascua, I. (2018). "
    "Assembling Typical Meteorological Year Data Sets for Building Energy "
    "Performance Using Reanalysis and Satellite-Based Data. "
    "Atmosphere, 9(2), 53. https://doi.org/10.3390/atmos9020053 "
    "https://www.mdpi.com/2073-4433/9/2/53"
)

PVGIS_LEGACY_WEIGHTING_SCHEME_REFERENCES: dict[PvgisLegacyWeightingScheme, str] = {
    scheme: PVGIS_LEGACY_TMY_REFERENCE for scheme in PvgisLegacyWeightingScheme
}


PVGIS_LEGACY_WEIGHTING_SCHEMES: Dict[
    PvgisLegacyWeightingScheme, Dict[PvgisLegacyMeteorologicalVariable, float]
] = {
    PvgisLegacyWeightingScheme.ISO: {
        PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 1.0,
        PvgisLegacyMeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 1.0,
        PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 1.0,
        PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: 0.0,
    },
    PvgisLegacyWeightingScheme.PV: {
        PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 0.05,
        PvgisLegacyMeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 0.0,
        PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT: 0.75,
        PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: 0.20,
    },
}


def normalize_pvgis_legacy_weighting_scheme(
    weighting_scheme: PvgisLegacyWeightingScheme | str,
) -> PvgisLegacyWeightingScheme:
    if isinstance(weighting_scheme, PvgisLegacyWeightingScheme):
        return weighting_scheme
    return PvgisLegacyWeightingScheme(weighting_scheme)


def selection_variables_for_pvgis_legacy_scheme(
    weighting_scheme: PvgisLegacyWeightingScheme,
) -> list[PvgisLegacyMeteorologicalVariable]:
    scheme_weights = PVGIS_LEGACY_WEIGHTING_SCHEMES[weighting_scheme]
    return [
        variable
        for variable, weight in scheme_weights.items()
        if weight is not None and weight > 0
    ]


def get_pvgis_legacy_weight(
    weighting_scheme: PvgisLegacyWeightingScheme,
    meteorological_variable: PvgisLegacyMeteorologicalVariable,
) -> float:
    scheme_weights = PVGIS_LEGACY_WEIGHTING_SCHEMES[weighting_scheme]
    weight = scheme_weights.get(meteorological_variable)
    if weight is None:
        raise ValueError(
            f"No legacy weight defined for {meteorological_variable.value} "
            f"in scheme {weighting_scheme.value}."
        )
    return weight


def coerce_pvgis_legacy_weighting_scheme(
    weighting_scheme: PvgisLegacyWeightingScheme | str,
) -> PvgisLegacyWeightingScheme:
    """Accept legacy scheme names and legacy-compatible ISO scheme aliases."""
    if isinstance(weighting_scheme, PvgisLegacyWeightingScheme):
        return weighting_scheme
    normalized = str(getattr(weighting_scheme, "value", weighting_scheme))
    if normalized == PvgisLegacyWeightingScheme.ISO.value:
        return PvgisLegacyWeightingScheme.ISO
    if normalized == PvgisLegacyWeightingScheme.PV.value:
        return PvgisLegacyWeightingScheme.PV
    raise ValueError(
        f"Weighting scheme {weighting_scheme!r} is not a PVGIS legacy scheme. "
        f"Use {PvgisLegacyWeightingScheme.ISO.value!r} or "
        f"{PvgisLegacyWeightingScheme.PV.value!r} with "
        f"--finkelstein-schafer-method PVGIS-legacy-sorted."
    )
