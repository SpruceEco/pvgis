"""Legacy PVGIS ``tmy_hourly`` month selection."""

from __future__ import annotations

from typing import Mapping

import numpy as np
from xarray import DataArray

from pvgis.algorithms.tmy.pvgis_legacy.c_indexing import (
    MONTHS_PER_YEAR,
    legacy_long_term_monthly_wind,
)
from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
    get_pvgis_legacy_weight,
    normalize_pvgis_legacy_weighting_scheme,
    selection_variables_for_pvgis_legacy_scheme,
)
from pvgis.log import log_function_call

DEFAULT_WIND_TIEBREAK_TOP_N = 3


def pvgis_rank_vector(fs_values: np.ndarray) -> np.ndarray:
    """Build the legacy ``tmy_hourly`` rank-slot vector for one month.

    ``rank_slots[i]`` is the year index with the *i*-th smallest FS statistic.
    """
    remaining = fs_values.astype(float).copy()
    num_years = len(remaining)
    rank_slots = np.zeros(num_years, dtype=int)
    for slot in range(num_years):
        if not np.isfinite(remaining).any():
            rank_slots[slot] = slot
            continue
        minpos = int(np.nanargmin(remaining))
        rank_slots[slot] = minpos
        remaining[minpos] = np.inf
    return rank_slots


def pvgis_legacy_flat_monthly_wind(
    yearly_monthly_wind: DataArray,
) -> np.ndarray:
    """Flatten yearly-monthly wind speed in legacy ``tmy_hourly`` layout."""
    years = yearly_monthly_wind.year.values
    months = yearly_monthly_wind.month.values
    return np.array(
        [
            float(yearly_monthly_wind.sel(year=year, month=month).values.item())
            for year in years
            for month in months
        ],
        dtype=float,
    )


def _rank_places_by_year(rank_slots: np.ndarray, num_years: int) -> np.ndarray:
    """Return each year's place in a closest-first rank vector.

    Place 0 is the closest year. A year index that appears twice keeps its
    better place, and any year left out receives the next place.
    """
    places = np.full(num_years, np.nan)
    for place, year_index in enumerate(rank_slots):
        year_index = int(year_index)
        if not np.isfinite(places[year_index]):
            places[year_index] = place
    next_place = int(np.nanmax(places)) + 1 if np.isfinite(places).any() else 0
    for year_index in np.flatnonzero(~np.isfinite(places)):
        places[year_index] = next_place
        next_place += 1
    return places


def _legacy_top_rank_slots(rank_sums: np.ndarray, top_n: int) -> list[int]:
    """Return the ``top_n`` year indices with the lowest combined rank scores."""
    slots: list[int] = []
    remaining = rank_sums.astype(float).copy()
    for _ in range(min(top_n, len(remaining))):
        slot = int(np.nanargmin(remaining))
        slots.append(slot)
        remaining[slot] = np.inf
    return slots


def _legacy_wind_tiebreak_year(
    candidate_year_indices: list[int],
    *,
    month_index: int,
    monthly_wind: np.ndarray,
    long_term_wind: float,
) -> int:
    """Pick the candidate year whose wind is closest to the long-term month.

    ``monthly_wind`` uses the flat ``avgWindSpeedMonth`` layout
    ``year_index * 12 + month_index``.
    """
    best_year = candidate_year_indices[0]
    best_wind_diff = np.inf
    for year_index in candidate_year_indices:
        wind_index = int(year_index) * MONTHS_PER_YEAR + month_index
        wind_diff = abs(float(monthly_wind[wind_index]) - long_term_wind)
        if wind_diff < best_wind_diff:
            best_wind_diff = wind_diff
            best_year = int(year_index)
    return best_year


@log_function_call
def combine_pvgis_legacy_finkelstein_schafer_statistics(
    fs_statistics: Mapping[PvgisLegacyMeteorologicalVariable, DataArray],
    weighting_scheme: PvgisLegacyWeightingScheme | str,
) -> DataArray:
    """Sum weighted rank places onto each candidate year.

    ``pvgis_rank_vector`` lists year indices from closest to furthest. The
    place of a year is its position in that list, and the weighted places are
    added on that year.
    """
    scheme = normalize_pvgis_legacy_weighting_scheme(weighting_scheme)
    participating = selection_variables_for_pvgis_legacy_scheme(scheme)
    if not participating:
        participating = list(fs_statistics.keys())

    reference = fs_statistics[participating[0]]
    months = reference.month.values
    years = reference.year.values
    num_years = len(years)
    combined = np.zeros((num_years, len(months)), dtype=float)

    for month_index, month in enumerate(months):
        for variable in participating:
            fs_month = fs_statistics[variable].sel(month=month).values
            rank_slots = pvgis_rank_vector(fs_month)
            weight = get_pvgis_legacy_weight(scheme, variable)
            places = _rank_places_by_year(rank_slots, num_years)
            combined[:, month_index] += weight * places

    return DataArray(
        combined,
        coords={"year": years, "month": months},
        dims=["year", "month"],
        name="combined_rank_sum",
    )


@log_function_call
def select_typical_months_pvgis_legacy(
    combined_score: DataArray,
    *,
    weighting_scheme: PvgisLegacyWeightingScheme | str,
    yearly_monthly_wind: DataArray | None = None,
    long_term_monthly_wind: DataArray | None = None,
    flat_monthly_wind: np.ndarray | None = None,
    num_years: int | None = None,
    top_n: int = DEFAULT_WIND_TIEBREAK_TOP_N,
) -> DataArray:
    """Select the source year index for each calendar month."""
    scheme = normalize_pvgis_legacy_weighting_scheme(weighting_scheme)
    use_wind_tiebreak = scheme == PvgisLegacyWeightingScheme.ISO and (
        flat_monthly_wind is not None
        or (
            yearly_monthly_wind is not None
            and long_term_monthly_wind is not None
        )
    )

    selected_indices: list[int] = []
    long_term_winds = None
    if use_wind_tiebreak and flat_monthly_wind is not None:
        if num_years is None:
            num_years = len(combined_score.year.values)
        monthly_wind = flat_monthly_wind
        long_term_winds = legacy_long_term_monthly_wind(
            flat_monthly_wind,
            num_years=num_years,
        )
    elif use_wind_tiebreak:
        monthly_wind = pvgis_legacy_flat_monthly_wind(yearly_monthly_wind)

    for month in combined_score.month.values:
        month_scores = combined_score.sel(month=month)
        if not use_wind_tiebreak:
            selected_indices.append(int(month_scores.argmin(dim="year").values.item()))
            continue

        candidate_slots = _legacy_top_rank_slots(
            month_scores.values.astype(float),
            top_n=top_n,
        )
        if long_term_winds is not None:
            long_term_wind = float(long_term_winds[int(month) - 1])
        else:
            long_term_wind = float(long_term_monthly_wind.sel(month=month).values.item())
        best_year = _legacy_wind_tiebreak_year(
            candidate_slots,
            month_index=int(month) - 1,
            monthly_wind=monthly_wind,
            long_term_wind=long_term_wind,
        )
        selected_indices.append(best_year)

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
