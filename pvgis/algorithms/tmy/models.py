from typing import List, Sequence, Type
from enum import Enum

from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.constants import (
    DAILY_STATISTICS_COLUMN_NAME,
    FINKELSTEIN_SCHAEFER_COLUMN_NAME,
    LONG_TERM_MONTHLY_ECDFS_COLUMN_NAME,
    RANKED_COLUMN_NAME,
    TMY_COLUMN_NAME,
    WEIGHTED_COLUMN_NAME,
    YEARLY_MONTHLY_ECDFS_COLUMN_NAME,
)


class EmpiricalCumulativeDistributionFunction(str, Enum):
    all = "all"
    yearly_ecdf = YEARLY_MONTHLY_ECDFS_COLUMN_NAME
    long_term_ecdf = LONG_TERM_MONTHLY_ECDFS_COLUMN_NAME


class FinkelsteinSchaferMethod(str, Enum):
    """Method used to compute the Finkelstein-Schafer statistic."""

    ISO_15927_4_ECDF = "ISO-15927-4-ECDF"
    PVGIS_LEGACY_SORTED = "PVGIS-legacy-sorted"


FINKELSTEIN_SCHAEFER_METHOD_DEFAULT = FinkelsteinSchaferMethod.ISO_15927_4_ECDF


class FinkelsteinSchaferStatisticModel(str, Enum):
    all = "all"
    ranked = RANKED_COLUMN_NAME
    weighted = WEIGHTED_COLUMN_NAME
    finkelsteinschafer = FINKELSTEIN_SCHAEFER_COLUMN_NAME
    daily_statistics = DAILY_STATISTICS_COLUMN_NAME


def create_combined_enum(name, bases, additional_members=None):
    """
    Create a combined ``str`` Enum from multiple bases and add any additional
    members.

    Member *values* are the leaf strings from the base enums (not the base
    enum members themselves), so CLI parsers accept names like ``all`` and
    ``ranked``.
    """
    combined_members = {}
    for base in bases:
        for member_name, member in base.__members__.items():
            value = member.value
            while isinstance(value, Enum):
                value = value.value
            combined_members[member_name] = value

    if additional_members:
        combined_members.update(additional_members)

    return Enum(name, combined_members, type=str)


# Create the combined enum dynamically
TMYStatisticModel = create_combined_enum(
    "TMYStatisticModel",
    (EmpiricalCumulativeDistributionFunction, FinkelsteinSchaferStatisticModel),
    additional_members={"tmy": TMY_COLUMN_NAME},
)


def select_tmy_models(
    enum_type: Type[TMYStatisticModel],
    models: List[TMYStatisticModel],
) -> Sequence[TMYStatisticModel]:
    """Select models from an enum list."""
    if enum_type.all in models:
        return [model for model in enum_type if model != enum_type.all]
    # return list(models)
    # return models
    return [enum_type(model) for model in models]


def select_meteorological_variables(
    enum_type: Type[MeteorologicalVariable],
    meteorological_variables: List[MeteorologicalVariable],
) -> Sequence[MeteorologicalVariable]:
    """Select models from an enum list."""
    if enum_type.all in meteorological_variables:
        return [variable for variable in enum_type if variable != enum_type.all]
    return [enum_type(variable) for variable in meteorological_variables]


def tmy_statistic_result_key(statistic: TMYStatisticModel) -> str:
    """Return the results-dictionary key for a TMY statistic."""
    key = statistic.value
    while isinstance(key, Enum):
        key = key.value
    return str(key)
