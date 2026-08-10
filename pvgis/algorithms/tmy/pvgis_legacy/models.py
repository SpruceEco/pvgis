"""Models and constants for the legacy PVGIS ``tmy_hourly`` TMY implementation."""

from enum import Enum

# Legacy ``tmy_hourly`` uses a fixed 28-day February in month-wise comparisons.
PVGIS_LEGACY_MONTH_LENGTHS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)

# Cumulative day-of-year starts used by ``averageWindSpeedMonths`` / ``sortOneMonth``.
PVGIS_LEGACY_MONTH_START = (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)


class PvgisLegacyWeightingScheme(str, Enum):
    """Weighting schemes implemented by legacy ``tmy_hourly``."""

    ISO = "PVGIS-legacy-ISO"
    PV = "PVGIS-legacy-PV"


PVGIS_LEGACY_WEIGHTING_SCHEME_DEFAULT = PvgisLegacyWeightingScheme.ISO
