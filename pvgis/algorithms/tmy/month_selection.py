"""Select typical months for TMY construction (ISO 15927-4 and related schemes)."""

from __future__ import annotations

from typing import Mapping

import numpy as np
from xarray import DataArray

from pvgis.algorithms.tmy.weighting_scheme_model import (
    MeteorologicalVariable,
    TypicalMeteorologicalMonthWeightingScheme,
    WEIGHTING_SCHEMES,
    coerce_typical_meteorological_month_weighting_scheme,
    get_typical_meteorological_month_weighting_scheme,
)
from pvgis.log import log_function_call


def normalize_weighting_scheme(
    weighting_scheme: TypicalMeteorologicalMonthWeightingScheme | str,
) -> TypicalMeteorologicalMonthWeightingScheme:
    return coerce_typical_meteorological_month_weighting_scheme(weighting_scheme)


def selection_variables_for_scheme(
    weighting_scheme: TypicalMeteorologicalMonthWeightingScheme,
) -> list[MeteorologicalVariable]:
    scheme_weights = WEIGHTING_SCHEMES[weighting_scheme]
    return [
        variable
        for variable, weight in scheme_weights.items()
        if weight is not None and weight > 0
    ]


@log_function_call
def combine_ranked_finkelstein_schafer_statistics(
    ranked_statistics: Mapping[MeteorologicalVariable, DataArray],
    weighting_scheme: TypicalMeteorologicalMonthWeightingScheme | str,
    *,
    weighted_statistics: Mapping[MeteorologicalVariable, DataArray] | None = None,
) -> DataArray:
    """Combine per-variable FS results into a single score per year and month.

    ISO 15927-4 sums the ranks of the participating variables. Other schemes
    sum weighted FS values and select the lowest combined score per month.
    """
    scheme = normalize_weighting_scheme(weighting_scheme)
    participating = [
        variable
        for variable in ranked_statistics
        if get_typical_meteorological_month_weighting_scheme(scheme, variable) > 0
    ]
    if not participating:
        participating = list(ranked_statistics.keys())

    if scheme == TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4:
        combined = sum(ranked_statistics[variable] for variable in participating)
        return combined.rename("combined_rank_sum")

    if weighted_statistics is None:
        raise ValueError(
            "Weighted Finkelstein-Schafer statistics are required for non-ISO schemes."
        )

    combined = sum(
        weighted_statistics[variable]
        for variable in participating
    )
    return combined.rename("combined_weighted_score")


@log_function_call
def calculate_monthly_mean_wind_speed(
    daily_wind_means: DataArray,
) -> tuple[DataArray, DataArray]:
    """Return yearly-monthly and long-term monthly mean wind speed."""
    yearly_monthly = daily_wind_means.groupby(["time.year", "time.month"]).mean()
    long_term_monthly = daily_wind_means.groupby("time.month").mean()
    return yearly_monthly, long_term_monthly


@log_function_call
def select_typical_months(
    combined_score: DataArray,
    *,
    weighting_scheme: TypicalMeteorologicalMonthWeightingScheme | str,
    yearly_monthly_wind: DataArray | None = None,
    long_term_monthly_wind: DataArray | None = None,
    top_n: int = 3,
) -> DataArray:
    """Select the source year index for each calendar month.

    For ISO 15927-4 the lowest combined rank sum is refined by choosing, among
    the ``top_n`` best years, the one whose monthly mean wind speed is closest
    to the long-term mean for that month.
    """
    scheme = normalize_weighting_scheme(weighting_scheme)
    use_wind_tiebreak = (
        scheme == TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4
        and yearly_monthly_wind is not None
        and long_term_monthly_wind is not None
    )

    if not use_wind_tiebreak:
        year_indices = combined_score.argmin(dim="year")
        return year_indices.rename("typical_month")

    years = combined_score.year.values
    selected_indices = []

    for month in combined_score.month.values:
        month_scores = combined_score.sel(month=month)
        if scheme == TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4:
            candidate_indices = np.argsort(month_scores.values)[:top_n]
        else:
            candidate_indices = [int(month_scores.argmin(dim="year").values.item())]

        long_term_wind = float(long_term_monthly_wind.sel(month=month).values.item())
        best_index = candidate_indices[0]
        best_wind_diff = np.inf

        for year_index in candidate_indices:
            year = years[year_index]
            candidate_wind = float(
                yearly_monthly_wind.sel(month=month, year=year).values.item()
            )
            wind_diff = abs(candidate_wind - long_term_wind)
            if wind_diff < best_wind_diff:
                best_wind_diff = wind_diff
                best_index = year_index

        selected_indices.append(best_index)

    return DataArray(
        selected_indices,
        coords={"month": combined_score.month.values},
        dims=["month"],
        name="typical_month",
    )


@log_function_call
def typical_month_source_years(
    typical_month_indices: DataArray,
    reference_statistics: DataArray,
) -> DataArray:
    """Map typical month indices to calendar years."""
    years = reference_statistics.year.values
    source_years = [int(years[index]) for index in typical_month_indices.values]
    return DataArray(
        source_years,
        coords={"month": typical_month_indices.month.values},
        dims=["month"],
        name="source_year",
    )
