"""Select typical months for TMY construction (ISO 15927-4 and related schemes)."""

from __future__ import annotations

from calendar import monthrange
from typing import Mapping, Sequence

import numpy as np
from pandas import DatetimeIndex
from xarray import DataArray

from pvgis.algorithms.tmy.weighting_scheme_model import (
    MeteorologicalVariable,
    TypicalMeteorologicalMonthWeightingScheme,
    WEIGHTING_SCHEMES,
    coerce_typical_meteorological_month_weighting_scheme,
    get_typical_meteorological_month_weighting_scheme,
)
from pvgis.log import log_function_call, logger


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
    logger.debug("Combining ranked Finkelstein-Schafer statistics")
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
def reject_incompletely_covered_months(
    combined_score: DataArray,
    timestamps: DatetimeIndex | Sequence[DatetimeIndex],
) -> DataArray:
    """Score year-month cells the input does not fully cover as unusable.

    A typical month is copied wholesale out of its source year, so a month the
    input covers only partially cannot be used. Such a month otherwise scores
    well precisely because it has few samples to disagree with the long-term
    distribution, and an entirely absent month scores zero and always wins.

    February is scored as a 28-day meteorological month. The leap day is not
    required: ISO 15927-4 / TMY years are 365 days, and PVGIS legacy compared
    a fixed 28-day February. Assembly omits 29 February if it is present. A
    leap February that already omits the 29th is therefore still complete.

    When several series are given, a cell is usable only if every series fully
    covers that year-month. Month selection is shared across variables.

    Parameters
    ----------
    combined_score : DataArray
        Combined Finkelstein-Schafer score with ``year`` and ``month`` dims.
    timestamps : DatetimeIndex or sequence of DatetimeIndex
        Time index of each input series the score was derived from.

    Returns
    -------
    DataArray
        The score with incompletely covered cells set to infinity.

    Raises
    ------
    ValueError
        If some calendar month is not fully covered in any year.
    """
    usable = np.ones(combined_score.shape, dtype=bool)
    for index in _as_timestamp_indexes(timestamps):
        usable &= _year_month_coverage_mask(combined_score, index)

    if not usable.any(axis=0).all():
        uncovered = [
            int(month)
            for position, month in enumerate(combined_score.month.values)
            if not usable[:, position].any()
        ]
        raise ValueError(
            "The requested period does not contain a complete calendar month "
            f"for month(s) {uncovered}. Extend the date range so each month is "
            "fully covered in at least one year."
        )

    dropped = int((~usable).sum())
    if dropped:
        logger.debug(f"Excluding {dropped} incompletely covered year-month pair(s)")

    return combined_score.where(
        DataArray(usable, coords=combined_score.coords, dims=combined_score.dims),
        np.inf,
    )


def _as_timestamp_indexes(
    timestamps: DatetimeIndex | Sequence[DatetimeIndex],
) -> list[DatetimeIndex]:
    if isinstance(timestamps, DatetimeIndex):
        indexes = [timestamps]
    else:
        indexes = [DatetimeIndex(index) for index in timestamps]
    if not indexes:
        raise ValueError("At least one timestamp index is required.")
    return indexes


def _year_month_coverage_mask(
    combined_score: DataArray,
    timestamps: DatetimeIndex,
) -> np.ndarray:
    samples_per_day = _resolve_samples_per_day(timestamps)
    observed = _count_samples_per_year_and_month(timestamps)
    usable = np.ones(combined_score.shape, dtype=bool)
    for year_position, year in enumerate(combined_score.year.values):
        for month_position, month in enumerate(combined_score.month.values):
            expected = (
                _required_days_in_month(int(year), int(month)) * samples_per_day
            )
            counted = observed.get((int(year), int(month)), 0)
            usable[year_position, month_position] = counted >= expected
    return usable


def _required_days_in_month(year: int, month: int) -> int:
    """Days a typical month must cover to be selectable.

    February is always 28 days. Requiring ``monthrange``'s 29 in a leap year
    would reject every 365-day / noleap February, which is the usual TMY input.
    """
    if month == 2:
        return 28
    return monthrange(year, month)[1]


def _resolve_samples_per_day(timestamps: DatetimeIndex) -> int:
    if len(timestamps) < 2:
        raise ValueError("At least two timestamps are required to infer the timestep.")
    step = np.median(np.diff(timestamps.values).astype("timedelta64[s]").astype(float))
    if step <= 0:
        raise ValueError("Input timestamps must be strictly increasing.")
    return max(int(round(86400.0 / step)), 1)


def _count_samples_per_year_and_month(
    timestamps: DatetimeIndex,
) -> dict[tuple[int, int], int]:
    pairs, counts = np.unique(
        np.stack([timestamps.year.values, timestamps.month.values], axis=1),
        axis=0,
        return_counts=True,
    )
    return {
        (int(year), int(month)): int(count)
        for (year, month), count in zip(pairs, counts)
    }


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
    logger.debug("Selecting typical months")
    scheme = normalize_weighting_scheme(weighting_scheme)
    use_wind_tiebreak = (
        scheme == TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4
        and yearly_monthly_wind is not None
        and long_term_monthly_wind is not None
    )

    if not use_wind_tiebreak:
        year_indices = combined_score.argmin(dim="year")
        return year_indices.rename("typical_month")

    logger.debug("Applying wind-speed tie-break to typical month selection")

    years = combined_score.year.values
    selected_indices = []

    for month in combined_score.month.values:
        month_scores = combined_score.sel(month=month)
        if scheme == TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4:
            ranked = np.argsort(month_scores.values)
            # Months excluded by the coverage check score infinity.
            usable = ranked[np.isfinite(month_scores.values[ranked])]
            candidate_indices = (usable if usable.size else ranked)[:top_n]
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
