from __future__ import annotations

import numpy as np
from scipy.stats import ecdf
from pvgis.log import log_function_call
from xarray import DataArray


def valid_sample_values(sample) -> np.ndarray:
    """Return finite sample values, dropping NaN and infinite entries."""
    values = np.asarray(sample, dtype=float).ravel()
    return values[np.isfinite(values)]


@log_function_call
def calculate_ecdf(sample):
    """Calculate the empirical cumulative distribution function (CDF) of the data."""
    values = valid_sample_values(sample)
    if values.size == 0:
        raise ValueError(
            "Cannot calculate an ECDF from an empty sample after removing NaN values."
        )

    ecdfs = ecdf(values)
    return DataArray(
        ecdfs.cdf.probabilities, coords=[ecdfs.cdf.quantiles], dims=["quantile"]
    )


@log_function_call
def calculate_yearly_monthly_ecdfs(
    dataset,
    variable,
):
    """Calculate monthly CDFs for each variable for each month and year."""
    return (
        dataset[variable]
        .groupby("time.year")
        .map(lambda x: x.groupby("time.month").map(lambda y: calculate_ecdf(y)))
    )


@log_function_call
def calculate_long_term_monthly_ecdfs(
    dataset,
    variable,
):
    """Calculate the long-term CDF for each month."""
    return dataset[variable].groupby("time.month").map(lambda x: calculate_ecdf(x))
