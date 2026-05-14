from __future__ import annotations
from devtools import debug

import numpy as np
import polars as pl
from pandas import DatetimeIndex

from pvgis.algorithms.degree_days import (
    cooling_degree_days,
    heating_degree_days,
)
from pvgis.algorithms.degree_days.models import (
    DegreeDaysMode,
    PeriodForDegreeDays,
)
from pvgis.constants import (
    COOLING_CUTOFF_DEFAULT,
    COOLING_THRESHOLD_DEFAULT,
    HEATING_CUTOFF_DEFAULT,
    HEATING_THRESHOLD_DEFAULT,
    LOG_LEVEL_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
    HASH_AFTER_THIS_VERBOSITY_LEVEL,
    ROUNDING_PLACES_DEFAULT,
)
from pvgis.log import log_function_call, log_data_fingerprint
from pvgis.utilities.degree_days_keys import build_sorted_keyed_dict


@log_function_call
def calculate_degree_days(
    temperature_series: np.ndarray,
    timestamps: DatetimeIndex,
    *,
    mode: DegreeDaysMode = DegreeDaysMode.ALL,
    period: PeriodForDegreeDays = PeriodForDegreeDays.MONTHLY,
    heating_threshold: float = HEATING_THRESHOLD_DEFAULT,
    cooling_threshold: float = COOLING_THRESHOLD_DEFAULT,
    heating_cutoff: float = HEATING_CUTOFF_DEFAULT,
    cooling_cutoff: float = COOLING_CUTOFF_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    rounding_places: int = ROUNDING_PLACES_DEFAULT,
):
    """Compute heating and/or cooling degree days using Polars.

    Frequency and time bounds are inferred from `timestamps`.

    Parameters
    ----------
    mode : DegreeDaysMode
        Which degree days to compute. Default ``DegreeDaysMode.ALL``.
    period : Period
        Aggregation period: daily, weekly, monthly, or yearly.
        Default ``PeriodForDegreeDays.MONTHLY``.
    """
    df = pl.DataFrame(
        {
            "timestamp": pl.Series(timestamps),
            "temperature": pl.Series(temperature_series),
        }
    )

    daily = (
        df.with_columns(pl.col("timestamp").dt.date().alias("date"))
        .group_by("date")
        .agg(pl.col("temperature").mean().alias("daily_average"))
    )

    daily = daily.with_columns(
        [
            pl.col("date").dt.year().alias("year"),
            pl.col("date").dt.month().alias("month"),
            pl.col("date").dt.day().alias("day"),
            pl.col("date").dt.iso_year().alias("iso_year"),
            pl.col("date").dt.week().alias("week"),
        ]
    )

    daily_average = pl.col("daily_average")
    agg_exprs: list[pl.Expr] = [
        pl.col("daily_average").mean().alias("average_temperature")
    ]
    if mode in (DegreeDaysMode.HEATING, DegreeDaysMode.ALL):
        agg_exprs = (
            heating_degree_days.heating_degree_days_aggregation(
                daily_average, heating_threshold, heating_cutoff
            )
            + agg_exprs
        )
    if mode in (DegreeDaysMode.COOLING, DegreeDaysMode.ALL):
        agg_exprs = (
            cooling_degree_days.cooling_degree_days_aggregation(
                daily_average, cooling_threshold, cooling_cutoff
            )
            + agg_exprs
        )

    if period == PeriodForDegreeDays.DAILY:
        group_cols = ["date", "year", "month", "day"]
    elif period == PeriodForDegreeDays.WEEKLY:
        group_cols = ["iso_year", "week"]
    elif period == PeriodForDegreeDays.MONTHLY:
        group_cols = ["year", "month"]
    else:  # PeriodForDegreeDays.YEARLY
        group_cols = ["year"]

    aggregated = daily.group_by(group_cols).agg(agg_exprs)

    if period == PeriodForDegreeDays.DAILY:
        keys = list(
            zip(
                aggregated["year"].to_list(),
                aggregated["month"].to_list(),
                aggregated["day"].to_list(),
            )
        )
    elif period == PeriodForDegreeDays.WEEKLY:
        keys = list(zip(aggregated["iso_year"].to_list(), aggregated["week"].to_list()))
    elif period == PeriodForDegreeDays.MONTHLY:
        keys = list(zip(aggregated["year"].to_list(), aggregated["month"].to_list()))
    else:  # PeriodForDegreeDays.YEARLY
        keys = [(y,) for y in aggregated["year"].to_list()]

    heating_degrees_values = (
        aggregated["heating_days"].round(rounding_places).to_list()
        if "heating_days" in aggregated.columns
        else None
    )
    cooling_degrees_values = (
        aggregated["cooling_days"].round(rounding_places).to_list()
        if "cooling_days" in aggregated.columns
        else None
    )
    average_temperature_values = (
        aggregated["average_temperature"].round(rounding_places).to_list()
    )

    heating_days = (
        build_sorted_keyed_dict(keys, heating_degrees_values, period)
        if mode in (DegreeDaysMode.HEATING, DegreeDaysMode.ALL)
        and heating_degrees_values is not None
        else None
    )
    cooling_days = (
        build_sorted_keyed_dict(keys, cooling_degrees_values, period)
        if mode in (DegreeDaysMode.COOLING, DegreeDaysMode.ALL)
        and cooling_degrees_values is not None
        else None
    )
    average_temperature_per_period = build_sorted_keyed_dict(
        keys, average_temperature_values, period
    )

    # Averages over periods (for summary row / API)
    values_heating_days = list(heating_days.values()) if heating_days else []
    values_cooling_days = list(cooling_days.values()) if cooling_days else []
    values_average_temperature = (
        list(average_temperature_per_period.values())
        if average_temperature_per_period
        else []
    )
    averages_over_periods = {
        "average_heating_days": (
            round(
                float(sum(values_heating_days) / len(values_heating_days)),
                rounding_places,
            )
            if values_heating_days
            else None
        ),
        "average_cooling_days": (
            round(
                float(sum(values_cooling_days) / len(values_cooling_days)),
                rounding_places,
            )
            if values_cooling_days
            else None
        ),
        "average_temperature": (
            round(
                float(
                    sum(values_average_temperature) / len(values_average_temperature)
                ),
                rounding_places,
            )
            if values_average_temperature
            else None
        ),
    }

    degree_days = {
        "heating_days": heating_days,
        "cooling_days": cooling_days,
        "average_temperature_per_period": average_temperature_per_period,
        "averages_over_periods": averages_over_periods,
    }

    log_data_fingerprint(
        data=degree_days,
        log_level=log,
        hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
    )

    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    return degree_days
