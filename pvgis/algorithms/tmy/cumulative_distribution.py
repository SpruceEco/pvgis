from __future__ import annotations

from functools import reduce

import numpy as np
import polars
from scipy.stats import ecdf
from xarray import DataArray, Dataset

from pvgis.log import log_function_call, logger


def valid_sample_values(sample) -> np.ndarray:
    """Return finite sample values, dropping NaN and infinite entries."""
    values = np.asarray(sample, dtype=float).ravel()
    return values[np.isfinite(values)]


def calculate_ecdf(sample) -> DataArray:
    """Calculate the empirical cumulative distribution function (CDF) of the data.

    Uses ``scipy.stats.ecdf``. The original xarray wrapper was::

        ecdfs = ecdf(values)
        return DataArray(
            ecdfs.cdf.probabilities,
            coords=[ecdfs.cdf.quantiles],
            dims=["quantile"],
        )
    """
    values = valid_sample_values(sample)
    if values.size == 0:
        raise ValueError(
            "Cannot calculate an ECDF from an empty sample after removing NaN values."
        )

    ecdfs = ecdf(values)
    return DataArray(
        ecdfs.cdf.probabilities, coords=[ecdfs.cdf.quantiles], dims=["quantile"]
    )


def _time_value_frame(dataset: Dataset, variable: str) -> polars.DataFrame:
    series = dataset[variable]
    times = np.asarray(series.get_index("time").values, dtype="datetime64[ns]")
    values = np.asarray(series.values, dtype=float).reshape(times.size)
    return polars.DataFrame({"time": times, "value": values})


def _grouped_empirical_cdf(
    frame: polars.DataFrame,
    group_columns: tuple[str, ...],
) -> polars.DataFrame:
    """Per-group ECDF matching ``scipy.stats.ecdf`` (unique values, P(X <= x)).

    Original xarray method applied ``calculate_ecdf`` to each group::

        groupby("time.year").map(
            lambda x: x.groupby("time.month").map(lambda y: calculate_ecdf(y))
        )
        groupby("time.month").map(lambda x: calculate_ecdf(x))
    """
    counts = (
        frame.filter(polars.col("value").is_finite())
        .group_by([*group_columns, "value"])
        .agg(polars.len().alias("count"))
        .sort([*group_columns, "value"])
    )
    return counts.with_columns(
        (
            polars.col("count").cum_sum().over(group_columns)
            / polars.col("count").sum().over(group_columns)
        )
        .cast(polars.Float64)
        .alias("probability"),
        polars.col("value").alias("quantile"),
    ).select([*group_columns, "quantile", "probability"])


def _assemble_aligned_ecdfs(
    ecdf_frame: polars.DataFrame,
    dim_columns: tuple[str, ...],
) -> DataArray:
    """Place per-group ECDFs on one quantile axis.

    Replaces the xarray ``groupby.map`` concatenation that aligned mismatched
    quantile coordinates on every group::

        dataset[variable].groupby("time.year").map(...)
        dataset[variable].groupby("time.month").map(...)
    """
    if ecdf_frame.is_empty():
        raise ValueError(
            "Cannot calculate an ECDF from an empty sample after removing NaN values."
        )

    dim_frames = [
        ecdf_frame.select(polars.col(column).unique().sort()) for column in dim_columns
    ]
    quantile_frame = ecdf_frame.select(polars.col("quantile").unique().sort())
    grid = reduce(
        lambda left, right: left.join(right, how="cross"),
        [*dim_frames, quantile_frame],
    )

    filled = grid.join(ecdf_frame, on=[*dim_columns, "quantile"], how="left").sort(
        [*dim_columns, "quantile"]
    )
    coords = {
        column: filled.get_column(column).unique(maintain_order=True).to_numpy()
        for column in dim_columns
    }
    coords["quantile"] = (
        filled.get_column("quantile").unique(maintain_order=True).to_numpy()
    )
    shape = tuple(coord.size for coord in coords.values())
    data = filled.get_column("probability").to_numpy().reshape(shape)
    return DataArray(data, coords=coords, dims=[*dim_columns, "quantile"])


@log_function_call
def calculate_yearly_monthly_ecdfs(
    dataset,
    variable,
):
    """Calculate monthly CDFs for each variable for each month and year.

    Original xarray method::

        return (
            dataset[variable]
            .groupby("time.year")
            .map(lambda x: x.groupby("time.month").map(lambda y: calculate_ecdf(y)))
        )

    The same per-(year, month) ECDFs are now computed with Polars ``group_by``
    and aligned onto a shared quantile coordinate.
    """
    logger.debug(f"Calculating yearly-monthly ECDFs for '{variable}'")
    frame = _time_value_frame(dataset, variable).with_columns(
        polars.col("time").dt.year().alias("year"),
        polars.col("time").dt.month().alias("month"),
    )
    ecdf_frame = _grouped_empirical_cdf(frame, ("year", "month"))
    return _assemble_aligned_ecdfs(ecdf_frame, ("year", "month"))


@log_function_call
def calculate_long_term_monthly_ecdfs(
    dataset,
    variable,
):
    """Calculate the long-term CDF for each month.

    Original xarray method::

        return dataset[variable].groupby("time.month").map(
            lambda x: calculate_ecdf(x)
        )

    The same monthly ECDFs are now computed with Polars ``group_by``.
    """
    logger.debug(f"Calculating long-term monthly ECDFs for '{variable}'")
    frame = _time_value_frame(dataset, variable).with_columns(
        polars.col("time").dt.month().alias("month"),
    )
    ecdf_frame = _grouped_empirical_cdf(frame, ("month",))
    return _assemble_aligned_ecdfs(ecdf_frame, ("month",))
