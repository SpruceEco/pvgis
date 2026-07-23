import re

from pvgis.constants import (
    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    TIMESTAMPS_COLUMN_NAME,
)
from pvgis.core.labels import (
    column_display_name,
    register_display_name_override,
)

STATISTICS_KEY_NAME = "statistics"
STATISTICS_FOR_SURFACE_KEY_PREFIX = "statistics_for_"
STATISTICS_VALUES_COLUMN_NAME = "values"

START_STAT_NAME = "start"
END_STAT_NAME = "end"
COUNT_STAT_NAME = "count"
MINIMUM_STAT_NAME = "minimum"
MEAN_STAT_NAME = "mean"
MAXIMUM_STAT_NAME = "maximum"
SUM_STAT_NAME = "sum"
PERCENTILE_25TH_STAT_NAME = "percentile_25th"
MEDIAN_STAT_NAME = "median"
MODE_STAT_NAME = "mode"
VARIANCE_STAT_NAME = "variance"
STANDARD_DEVIATION_STAT_NAME = "standard_deviation"
TIME_OF_MINIMUM_STAT_NAME = "time_of_minimum"
INDEX_OF_MINIMUM_STAT_NAME = "index_of_minimum"
TIME_OF_MAXIMUM_STAT_NAME = "time_of_maximum"
INDEX_OF_MAXIMUM_STAT_NAME = "index_of_maximum"
LONGITUDE_OF_MAXIMUM_STAT_NAME = "longitude_of_maximum"
LATITUDE_OF_MAXIMUM_STAT_NAME = "latitude_of_maximum"

YEARLY_AVERAGE_ENERGY_STAT_NAME = "yearly_average_energy"
MONTHLY_ENERGY_SUMMARY_STAT_NAME = "monthly_energy_summary"
MONTHLY_ENERGY_STANDARD_DEVIATION_STAT_NAME = (
    "monthly_energy_standard_deviation_due_to_year_to_year_variability"
)
YEAR_TO_YEAR_ENERGY_VARIABILITY_STAT_NAME = "year_to_year_energy_variability"
YEARLY_AVERAGE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_STAT_NAME = (
    "yearly_average_global_inclined_irradiance_before_reflectivity"
)
MONTHLY_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_SUMMARY_STAT_NAME = (
    "monthly_global_inclined_irradiance_before_reflectivity_summary"
)
AVERAGE_TEMPERATURE_STAT_NAME = "average_temperature"
AVERAGE_TEMPERATURE_PER_MONTH_STAT_NAME = "average_temperature_per_month"


def statistics_for_surface_key(surface_key: str) -> str:
    return f"{STATISTICS_FOR_SURFACE_KEY_PREFIX}{surface_key}"


def make_grouped_stat_key(
    frequency_label: str, quantity: str, aggregation: str, group_label: str
) -> str:
    parts = [
        frequency_label.lower(),
        quantity.lower().replace(" ", "_"),
        aggregation.lower(),
        "per",
        group_label.lower().replace(" ", "_"),
    ]
    return "_".join(part for part in parts if part)


def make_grouped_stat_display_name(
    frequency_label: str, quantity: str, aggregation: str, group_label: str
) -> str:
    quantity_label = column_display_name(quantity)
    display_name = (
        f"{frequency_label} {quantity_label} {aggregation} per {group_label}".strip()
    )
    register_display_name_override(
        make_grouped_stat_key(frequency_label, quantity, aggregation, group_label),
        display_name,
    )
    return display_name


def grouped_energy_means_key(frequency_label: str, group_label: str) -> str:
    return make_grouped_stat_key(frequency_label, "energy", "means", group_label)


def grouped_energy_summary_key(frequency_label: str, group_label: str) -> str:
    return make_grouped_stat_key(frequency_label, "energy", "summary", group_label)


def grouped_irradiance_means_key(frequency_label: str, group_label: str) -> str:
    return make_grouped_stat_key(
        frequency_label,
        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
        "means",
        group_label,
    )


def grouped_irradiance_summary_key(frequency_label: str, group_label: str) -> str:
    return make_grouped_stat_key(
        frequency_label,
        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
        "summary",
        group_label,
    )


def grouped_resample_key(frequency_label: str, groupby: str) -> str:
    key = re.sub(
        r"[^a-z0-9]+", "_", f"{frequency_label}_per_{groupby}".lower()
    ).strip("_")
    register_display_name_override(key, f"{frequency_label} per {groupby}")
    return key


def grouped_resample_energy_summary_key(frequency_label: str, groupby: str) -> str:
    key = re.sub(
        r"[^a-z0-9]+",
        "_",
        f"{frequency_label}_energy_summary_per_{groupby}".lower(),
    ).strip("_")
    register_display_name_override(
        key, f"{frequency_label} energy summary per {groupby}"
    )
    return key


def grouped_resample_irradiance_means_key(frequency_label: str, groupby: str) -> str:
    irradiance_label = column_display_name(
        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME
    )
    key = re.sub(
        r"[^a-z0-9]+",
        "_",
        f"{frequency_label}_{GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME}_means_per_{groupby}".lower(),
    ).strip("_")
    register_display_name_override(
        key, f"{frequency_label} {irradiance_label} means per {groupby}"
    )
    return key


def grouped_resample_irradiance_summary_key(frequency_label: str, groupby: str) -> str:
    irradiance_label = column_display_name(
        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME
    )
    key = re.sub(
        r"[^a-z0-9]+",
        "_",
        f"{frequency_label}_{GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME}_summary_per_{groupby}".lower(),
    ).strip("_")
    register_display_name_override(
        key, f"{frequency_label} {irradiance_label} summary per {groupby}"
    )
    return key


# Shared column names for statistics dataframe backends.
STATISTICS_TIMESTAMPS_COLUMN_NAME = TIMESTAMPS_COLUMN_NAME
