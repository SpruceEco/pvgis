"""Weighting schemes for Finkelstein-Schafer TMY month selection.

Variables weight for the FS statistics under each methodology

| Index of daily values         | ISO 15927-4_2005 | Sandia Method | NSRDB TMY |
|-------------------------------+------------------+---------------+-----------|
| Maximum Dry Bulb Temperature  | 0                | 1/24          | 1/20      |
| Minimum Dry Bulb Temperature  | 0                | 1/24          | 1/20      |
| Mean Dry Bulb Temperature     | 1                | 2/24          | 2/20      |
| Maximum Dew Point Temperature | 0                | 1/24          | 1/20      |
| Minimum Dew Point Temperature | 0                | 1/24          | 1/20      |
| Mean Dew Point Temperature    | 0                | 2/24          | 2/20      |
| Maximum Wind Velocity         | 0                | 2/24          | 1/20      |
| Mean Wind Velocity            | 0*               | 2/24          | 1/20      |
| Mean Relative Humidity        | 1                | 0             | 0         |
| Global horizontal irradiance  | 1                | 12/24         | 5/20      |
| Direct normal irradiance      | 0                | 0             | 5/20      |

iso_15927_4 = "ISO 15927-4_2005"
sandia = "Sandia Method"
nsrdb_tmy = "NSRDB TMY"

Literature-based schemes labeled ``[n]`` (for example ``[24,32]``, ``[18]``)
follow the reference numbering in Sun et al. (2020), Table 1.

References
----------
International Organization for Standardization. (2005). ISO 15927-4:2005.
Hygrothermal performance of buildings — Calculation and presentation of
climatic data — Part 4: Hourly data for assessing the annual energy use
for heating and cooling. https://www.iso.org/standard/41371.html

Hall, I. J., Prairie, R. R., Anderson, H. E., & Boes, E. C. (1978).
Generation of Typical Meteorological Years for 26 SOLMET Stations.
SAND78-1601. Albuquerque, NM: Sandia National Laboratories.

Marion, W., & Urban, K. (1995). User's Manual for TMY2s (Typical
Meteorological Years). NREL/SP-463-7668. Golden, CO: National Renewable
Energy Laboratory.

Wilcox, S., & Marion, W. (2008). Users Manual for TMY3 Data Sets.
Technical Report NREL/TP-581-43156, Revised May 2008. Golden, CO:
National Renewable Energy Laboratory. https://doi.org/10.2172/928611
Table 2-1 labels one weight column "NSRDB TMY". The scheme name is
``NSRDB-TMY``. Those weights are used for both the TMY2 and TMY3 data sets.

Sun, J., Li, Z., Xiao, F., & Xiao, J. (2020). Generation of typical
meteorological year for integrated climate based daylight modeling and
building energy simulation. Renewable Energy, 160, 721-729.
https://doi.org/10.1016/j.renene.2020.07.024
https://www.sciencedirect.com/science/article/pii/S0960148120311009
"""

from enum import Enum
from typing import Dict

from pvgis.core.labels import column_display_name


class MeteorologicalVariable(str, Enum):
    all = "all"
    MAX_DRY_BULB_TEMPERATURE = "maximum_dry_bulb_temperature"
    MIN_DRY_BULB_TEMPERATURE = "minimum_dry_bulb_temperature"
    MEAN_DRY_BULB_TEMPERATURE = "mean_dry_bulb_temperature"
    MAX_DEW_POINT_TEMPERATURE = "maximum_dew_point_temperature"
    MIN_DEW_POINT_TEMPERATURE = "minimum_dew_point_temperature"
    MEAN_DEW_POINT_TEMPERATURE = "mean_dew_point_temperature"
    MAX_WIND_SPEED = "maximum_wind_velocity"
    MEAN_WIND_SPEED = "mean_wind_velocity"
    MEAN_RELATIVE_HUMIDITY = "mean_relative_humidity"
    GLOBAL_HORIZONTAL_IRRADIANCE = "mean_global_horizontal_irradiance"
    DIRECT_NORMAL_IRRADIANCE = "mean_direct_normal_irradiance"
    DIRECT_HORIZONTAL_IRRADIANCE = "mean_direct_horizontal_irradiance"
    DIFFUSE_HORIZONTAL_IRRADIANCE = "mean_diffuse_horizontal_irradiance"
    SURFACE_THERMAL_RADIATION_DOWNWARDS = "mean_surface_thermal_radiation_downwards"
    SURFACE_PRESSURE = "mean_surface_pressure"
    WIND_DIRECTION = "mean_wind_direction"


# Hourly series copied onto the selected months for every weighting scheme.
# Irradiance order: GHI, BHI, DHI, BNI (direct normal).
FIXED_TMY_OUTPUT_VARIABLES: tuple[MeteorologicalVariable, ...] = (
    MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
    MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE,
    MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE,
    MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
    MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
    MeteorologicalVariable.MEAN_WIND_SPEED,
    MeteorologicalVariable.WIND_DIRECTION,
    MeteorologicalVariable.SURFACE_PRESSURE,
    MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS,
)

# ISO 15927-4 asks for 8 h + 8 h boundary smoothing. Solar irradiance is left
# unsmoothed: interpolating across night hours at month joins does not make
# sense (Huld et al. 2018 / PVGIS ``tmy_hourly``). Revisit if UTC midnight
# falls in daytime for the site.
TMY_SOLAR_IRRADIANCE_VARIABLES: frozenset[MeteorologicalVariable] = frozenset(
    {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
        MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE,
    }
)

# Formerly used to append BHI on ``-vv`` only; BHI is now in the fixed set.
TMY_DNI_CONVERSION_DETAIL_VARIABLES: tuple[MeteorologicalVariable, ...] = ()


def tmy_hourly_series_key(meteorological_variable: MeteorologicalVariable) -> str:
    """Key of the assembled hourly series.

    ``mean_`` names the monthly aggregate and the statistic used for month
    selection. The hourly series is the value at each hour, so that prefix
    is omitted. ``maximum_`` and ``minimum_`` stay.
    """
    key = meteorological_variable.value
    prefix = "mean_"
    if key.startswith(prefix):
        return key[len(prefix) :]
    return key


def tmy_weighting_variable_display_name(
    meteorological_variable: MeteorologicalVariable,
) -> str:
    """Return the daily statistic label shown in TMY weight panels."""
    return f"Daily {column_display_name(meteorological_variable.value)}"


class TypicalMeteorologicalMonthWeightingScheme(Enum):
    """TMY month-selection weighting schemes.

    ``REF_*`` members use citation numbers from Sun et al. (2020); see the
    module docstring for the full reference. ``ISO_15927_4``, ``SANDIA``, and
    ``NSRDB`` cite the sources in ``WEIGHTING_SCHEME_REFERENCES``.
    ``NSRDB`` is Wilcox and Marion's Table 2-1 column ``NSRDB TMY``, the
    weights used for both TMY2 and TMY3.
    """

    all = "All"
    ISO_15927_4 = "ISO-TMY"
    SANDIA = "Sandia"
    NSRDB = "NSRDB-TMY"
    REF_24_32 = "[24,32]"
    REF_18 = "[18]"
    REF_33 = "[33]"
    REF_34 = "[34]"
    REF_35 = "[35]"
    REF_36 = "[36]"
    REF_37e39 = "[37e39]"
    REF_40 = "[40]"
    REF_41 = "[41]"
    REF_42 = "[42]"
    REF_43 = "[43]"
    REF_44_45 = "[44,45]"
    REF_46 = "[46]"
    REF_47 = "[47]"
    REF_48 = "[48]"
    REF_49 = "[49]"
    REF_50 = "[50]"


WEIGHTING_SCHEME_REFERENCES: dict[TypicalMeteorologicalMonthWeightingScheme, str] = {
    TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4: (
        "International Organization for Standardization. (2005). "
        "ISO 15927-4:2005. Hygrothermal performance of buildings — "
        "Calculation and presentation of climatic data — Part 4: Hourly data "
        "for assessing the annual energy use for heating and cooling. "
        "https://www.iso.org/standard/41371.html"
    ),
    TypicalMeteorologicalMonthWeightingScheme.SANDIA: (
        "Hall, I. J., Prairie, R. R., Anderson, H. E., & Boes, E. C. (1978). "
        "Generation of Typical Meteorological Years for 26 SOLMET Stations. "
        "SAND78-1601. Albuquerque, NM: Sandia National Laboratories."
    ),
    TypicalMeteorologicalMonthWeightingScheme.NSRDB: (
        "NSRDB TMY weights (Wilcox & Marion 2008, Table 2-1), used for both "
        "TMY2 and TMY3. "
        "Marion, W., & Urban, K. (1995). User's Manual for TMY2s "
        "(Typical Meteorological Years). NREL/SP-463-7668. "
        "Wilcox, S., & Marion, W. (2008). Users Manual for TMY3 Data Sets. "
        "Technical Report NREL/TP-581-43156, Revised May 2008. "
        "https://doi.org/10.2172/928611"
    ),
}


def _normalize_weighting_scheme_key(value: str) -> str:
    """Normalize weighting-scheme identifiers for robust alias matching."""
    return "".join(ch for ch in str(value).lower() if ch.isalnum())


WEIGHTING_SCHEME_REFERENCE_ALIAS_LABELS: dict[
    str, TypicalMeteorologicalMonthWeightingScheme
] = {
    "AshraeIwec2001": TypicalMeteorologicalMonthWeightingScheme.REF_18,
    "Lund1995Pissimanis1988": TypicalMeteorologicalMonthWeightingScheme.REF_24_32,
    "Petrakis1996": TypicalMeteorologicalMonthWeightingScheme.REF_33,
    "AlAzri2016": TypicalMeteorologicalMonthWeightingScheme.REF_34,
    "Kalogirou2003": TypicalMeteorologicalMonthWeightingScheme.REF_35,
    "Zang2016": TypicalMeteorologicalMonthWeightingScheme.REF_36,
    "Skeiker20042009": TypicalMeteorologicalMonthWeightingScheme.REF_37e39,
    "Sawaqed2005": TypicalMeteorologicalMonthWeightingScheme.REF_40,
    "Jiang2010": TypicalMeteorologicalMonthWeightingScheme.REF_41,
    "Lu2004": TypicalMeteorologicalMonthWeightingScheme.REF_42,
    "Siurna1984": TypicalMeteorologicalMonthWeightingScheme.REF_43,
    "Yang2011Yang2007": TypicalMeteorologicalMonthWeightingScheme.REF_44_45,
    "Meyer2009": TypicalMeteorologicalMonthWeightingScheme.REF_46,
    "Xu2012": TypicalMeteorologicalMonthWeightingScheme.REF_47,
    "Cma2005": TypicalMeteorologicalMonthWeightingScheme.REF_48,
    "Petrakis1998": TypicalMeteorologicalMonthWeightingScheme.REF_49,
    "Pusat2015": TypicalMeteorologicalMonthWeightingScheme.REF_50,
}

WEIGHTING_SCHEME_REFERENCE_ALIASES: dict[
    str, TypicalMeteorologicalMonthWeightingScheme
] = {
    _normalize_weighting_scheme_key(alias): scheme
    for alias, scheme in WEIGHTING_SCHEME_REFERENCE_ALIAS_LABELS.items()
}


WEIGHTING_SCHEME_NAME_ALIASES: dict[str, TypicalMeteorologicalMonthWeightingScheme] = {
    _normalize_weighting_scheme_key(alias): scheme
    for alias, scheme in {
        "TMY2": TypicalMeteorologicalMonthWeightingScheme.NSRDB,
        "TMY3": TypicalMeteorologicalMonthWeightingScheme.NSRDB,
    }.items()
}


def weighting_scheme_reference_aliases_display() -> str:
    """Return a deterministic help-text string for literature aliases."""
    ordered = sorted(
        WEIGHTING_SCHEME_REFERENCE_ALIAS_LABELS.items(),
        key=lambda item: item[1].value,
    )
    return "; ".join(f"{alias} ({scheme.value})" for alias, scheme in ordered)


def coerce_typical_meteorological_month_weighting_scheme(
    weighting_scheme: TypicalMeteorologicalMonthWeightingScheme | str,
) -> TypicalMeteorologicalMonthWeightingScheme:
    """Accept canonical scheme values and readable literature aliases."""
    if isinstance(weighting_scheme, TypicalMeteorologicalMonthWeightingScheme):
        return weighting_scheme

    if any(character.isspace() for character in str(weighting_scheme)):
        raise ValueError(
            f"Unknown TMY weighting scheme {weighting_scheme!r}. "
            "Scheme names cannot contain spaces. "
            "Use a canonical value (e.g. 'NSRDB-TMY', '[50]') or a supported alias "
            "(e.g. 'TMY2', 'Pusat2015')."
        )

    normalized = _normalize_weighting_scheme_key(weighting_scheme)

    # Canonical enum values (e.g. "ISO-TMY", "[50]")
    for scheme in TypicalMeteorologicalMonthWeightingScheme:
        if _normalize_weighting_scheme_key(scheme.value) == normalized:
            return scheme

    # TMY2 and TMY3 are the data sets that use the NSRDB TMY weights.
    product_alias = WEIGHTING_SCHEME_NAME_ALIASES.get(normalized)
    if product_alias is not None:
        return product_alias

    # Human-readable literature aliases (e.g. "Pusat2015")
    alias_match = WEIGHTING_SCHEME_REFERENCE_ALIASES.get(normalized)
    if alias_match is not None:
        return alias_match

    raise ValueError(
        f"Unknown TMY weighting scheme {weighting_scheme!r}. "
        "Use a canonical value (e.g. 'Sandia', '[50]') or a supported alias "
        "(e.g. 'Pusat2015')."
    )


WEIGHTING_SCHEMES: Dict[
    TypicalMeteorologicalMonthWeightingScheme, Dict[MeteorologicalVariable, float]
] = {
    TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 0,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 0,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 1,
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: 0,
        MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: 0,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: 0,
        MeteorologicalVariable.MAX_WIND_SPEED: 0,
        MeteorologicalVariable.MEAN_WIND_SPEED: 0,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 1,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 1,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 0,
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: 0,
    },
    TypicalMeteorologicalMonthWeightingScheme.SANDIA: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 2 / 24,
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: 2 / 24,
        MeteorologicalVariable.MAX_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.MEAN_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 0,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 12 / 24,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 0,
    },
    TypicalMeteorologicalMonthWeightingScheme.NSRDB: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 20,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 20,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 2 / 20,
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: 1 / 20,
        MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: 1 / 20,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: 2 / 20,
        MeteorologicalVariable.MAX_WIND_SPEED: 1 / 20,
        MeteorologicalVariable.MEAN_WIND_SPEED: 1 / 20,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 0,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 5 / 20,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 5 / 20,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_24_32: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 2 / 24,
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: 2 / 24,
        MeteorologicalVariable.MAX_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.MEAN_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 12 / 24,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_18: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 5 / 100,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 5 / 100,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 30 / 100,
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: 2.5 / 100,
        MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: 2.5 / 100,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: 5 / 100,
        MeteorologicalVariable.MAX_WIND_SPEED: 5 / 100,
        MeteorologicalVariable.MEAN_WIND_SPEED: 5 / 100,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 40 / 100,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_33: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MAX_WIND_SPEED: 1 / 24,
        MeteorologicalVariable.MEAN_WIND_SPEED: 1 / 24,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 12 / 24,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 5 / 20,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_34: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 10,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 10,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 2 / 10,
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: 1 / 10,
        MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: 1 / 10,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: 2 / 10,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: None,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 8 / 32,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_35: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 32,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 32,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 2 / 32,
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: 1 / 32,
        MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE: 1 / 32,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: 2 / 32,
        MeteorologicalVariable.MAX_WIND_SPEED: 1 / 32,
        MeteorologicalVariable.MEAN_WIND_SPEED: 2 / 32,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 8 / 32,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 8 / 32,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_36: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 3 / 24,
        MeteorologicalVariable.MAX_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.MEAN_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 12 / 24,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_37e39: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 2 / 24,
        MeteorologicalVariable.MAX_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.MEAN_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: None,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_40: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 22,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 22,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 1 / 22,
        MeteorologicalVariable.MAX_WIND_SPEED: 1 / 22,
        MeteorologicalVariable.MEAN_WIND_SPEED: 1 / 22,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 11 / 22,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 12 / 24,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_41: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 20,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 20,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 3 / 20,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 2 / 20,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 5 / 20,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 5 / 20,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_42: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 1 / 24,
        MeteorologicalVariable.MAX_WIND_SPEED: 11 / 24,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 11 / 24,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_43: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 20,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 20,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 6 / 20,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: 4 / 24,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 1 / 20,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 8 / 20,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_44_45: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 2 / 24,
        MeteorologicalVariable.MAX_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.MEAN_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 12 / 24,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_46: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 100,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 2 / 100,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 1 / 100,
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE: 2 / 100,
        MeteorologicalVariable.MAX_WIND_SPEED: 4 / 100,
        MeteorologicalVariable.MEAN_WIND_SPEED: 2 / 100,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 85 / 100,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_47: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 24,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 3 / 24,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 2 / 24,
        MeteorologicalVariable.MAX_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.MEAN_WIND_SPEED: 2 / 24,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 12 / 24,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 8 / 32,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_48: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 2 / 16,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 16,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 1 / 16,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: None,
        MeteorologicalVariable.MEAN_WIND_SPEED: 1 / 16,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 8 / 16,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_49: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 1 / 32,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 1 / 32,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 2 / 32,
        MeteorologicalVariable.MAX_WIND_SPEED: 1 / 32,
        MeteorologicalVariable.MEAN_WIND_SPEED: 2 / 32,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 8 / 32,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: 8 / 32,
    },
    TypicalMeteorologicalMonthWeightingScheme.REF_50: {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE: 5 / 100,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE: 5 / 100,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: 30 / 100,
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: 10 / 100,
        MeteorologicalVariable.MAX_WIND_SPEED: 5 / 100,
        MeteorologicalVariable.MEAN_WIND_SPEED: 5 / 100,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: 40 / 100,
    },
}


def get_typical_meteorological_month_weighting_scheme(
    weighting_scheme: TypicalMeteorologicalMonthWeightingScheme,
    meteorological_variable: MeteorologicalVariable | None = None,
) -> float | str:
    """Retrieve the specific weight or full scheme for a variable under a meteorological month weighting scheme."""
    if weighting_scheme == TypicalMeteorologicalMonthWeightingScheme.all:
        output = []
        for scheme_name, scheme_weights in WEIGHTING_SCHEMES.items():
            if meteorological_variable:
                weight = scheme_weights.get(meteorological_variable)
                output.append(
                    f"{scheme_name.value}: {weight if weight is not None else f'No weight for {meteorological_variable.value}'}"
                )
            else:
                output.append(f"{scheme_name}: {scheme_weights}")
        return "\n".join(output)

    scheme_weights = WEIGHTING_SCHEMES.get(weighting_scheme)

    if not scheme_weights:
        raise ValueError(f"No weighting scheme available for {weighting_scheme.name}")

    if meteorological_variable:
        weight = scheme_weights.get(meteorological_variable)
        if weight is None:
            raise ValueError(
                f"No weight defined for '{meteorological_variable.value}' in scheme {weighting_scheme.name}."
            )
        return weight

    return scheme_weights  # Return the full scheme if no specific variable is requested


TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT = (
    TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4
)
