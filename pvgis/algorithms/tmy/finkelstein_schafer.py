from pvgis.constants import (
    DAILY_STATISTICS_COLUMN_NAME,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    FINKELSTEIN_SCHAEFER_COLUMN_NAME,
    FINKELSTEIN_SCHAEFER_METHOD_COLUMN_NAME,
    RANKED_COLUMN_NAME,
    VERBOSE_LEVEL_DEFAULT,
    WEIGHTED_COLUMN_NAME,
    WEIGHTING_SCHEME_COLUMN_NAME,
    WEIGHTING_VARIABLE_COLUMN_NAME,
    WEIGHTS_COLUMN_NAME,
    LONG_TERM_MONTHLY_ECDFS_COLUMN_NAME,
    YEARLY_MONTHLY_ECDFS_COLUMN_NAME,
)
from pvgis.log import log_function_call, logger
from xarray import Dataset, DataArray
from pvgis.algorithms.tmy.weighting_scheme_model import (
    MeteorologicalVariable,
    TypicalMeteorologicalMonthWeightingScheme,
    TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT,
    get_typical_meteorological_month_weighting_scheme,
)
from pvgis.algorithms.tmy.cumulative_distribution import (
    calculate_yearly_monthly_ecdfs,
    calculate_long_term_monthly_ecdfs,
)
from devtools import debug
import numpy as np
import polars


def drop_invalid_hourly_values(data_array: DataArray) -> DataArray:
    """Drop hourly timesteps that are missing or non-finite."""
    values = np.asarray(data_array.values, dtype=float)
    finite = np.isfinite(values)
    if finite.all():
        return data_array
    return data_array.isel(time=np.flatnonzero(finite.reshape(-1)))


@log_function_call
def calculate_daily_univariate_statistics(
    data_array: DataArray,
) -> Dataset:
    """Calculate daily maximum, minimum, and mean.

    Originally this converted the DataArray with ``to_dataframe`` and used
    pandas ``resample("1D").agg(["max", "min", "mean"], skipna=True)``. The
    same calendar-day aggregation is done with Polars
    ``dt.truncate("1d")`` and ``group_by``.

    Preserves latitude (lat) and longitude (lon) coordinates of the original data.
    """
    logger.debug("Calculating daily max/min/mean statistics")
    if data_array.ndim > 1:
        data_array = data_array.squeeze(drop=True)

    times = np.asarray(data_array.get_index("time").values, dtype="datetime64[ns]")
    values = np.asarray(data_array.values, dtype=float).reshape(times.size)
    daily_statistics = (
        polars.DataFrame({"time": times, "value": values})
        .filter(polars.col("value").is_finite())
        .with_columns(polars.col("time").dt.truncate("1d").alias("day"))
        .group_by("day")
        .agg(
            polars.col("value").max().alias("max"),
            polars.col("value").min().alias("min"),
            polars.col("value").mean().alias("mean"),
        )
        .filter(polars.col("mean").is_finite())
        .sort("day")
    )

    coords: dict = {"time": daily_statistics.get_column("day").to_numpy()}
    if "lat" in data_array.coords:
        coords["lat"] = data_array.coords["lat"]
    if "lon" in data_array.coords:
        coords["lon"] = data_array.coords["lon"]

    return Dataset(
        {
            "max": (["time"], daily_statistics.get_column("max").to_numpy()),
            "min": (["time"], daily_statistics.get_column("min").to_numpy()),
            "mean": (["time"], daily_statistics.get_column("mean").to_numpy()),
        },
        coords=coords,
    )


@log_function_call
def align_and_broadcast(data_array, reference_array):
    """Expand dimensions and broadcast a data array to match the structure of a template array.

    Parameters
    ----------
    data_array: xarray.DataArray
        The data array that needs to be aligned and broadcasted.
    template_array: xarray.DataArray
        The array providing the structure to which data_array should be aligned.

    Returns
    -------
    xarray.DataArray: The broadcasted data array with the same structure as the template_array.

    """
    return data_array.expand_dims(year=reference_array.year).broadcast_like(
        reference_array
    )


@log_function_call
def calculate_finkelstein_schafer_statistics(
    location_series_data_array: DataArray | Dataset,
):
    """Calculate the Finkelstein-Schafer statistic for a meteorological
    variable.

    Calculate the Finkelstein-Schafer statistic for a meteorological variable
    via the following algorithm :

        1. Calculate the daily means from the hourly values.

        2. For each month 𝑚 of the quantity 𝑞, calculate the cumulative
        distribution function 𝜙(𝑞,𝑚) using the daily values for all years.

        3. For each year 𝑦 and each month 𝑚 of the quantity 𝑞, calculate the
        cumulative distribution function 𝐹(𝑞,𝑚,𝑦) using the daily values
        for that year.

        4. For each month 𝑚 and each year 𝑦 of the quantity 𝑞, calculate the
        Finkelstein–Schafer statistic, summing over the range of the
        distribution values:

            𝐹𝑆(𝑞,𝑚,𝑦) = ∑|𝐹(𝑞,𝑚,𝑦) − 𝜙(𝑞,𝑚,𝑦)|.  Equation (1) in [1]_

        5. For each month 𝑚 of the quantity 𝑞, rank the the individual months
        in the multi-year period in order of increasing 𝐹𝑆(𝑞,𝑚,𝑦).

    Parameters
    ----------
    location_series_data_array : DataArray | Dataset
        Time series data as a xarray read object
    """
    logger.debug("Calculating Finkelstein-Schafer statistics")
    # 1
    daily_statistics = calculate_daily_univariate_statistics(
        data_array=location_series_data_array,
    )

    # 2
    yearly_monthly_ecdfs = calculate_yearly_monthly_ecdfs(
        dataset=daily_statistics,
        variable="mean",
    )

    # 3
    long_term_monthly_ecdfs = calculate_long_term_monthly_ecdfs(
        dataset=daily_statistics,
        variable="mean",
    )

    # align to yearly_monthly_ecdfs to enable subtraction
    logger.debug("Aligning long-term monthly ECDFs to yearly-monthly ECDFs")
    aligned_long_term_monthly_ecdfs = align_and_broadcast(
        long_term_monthly_ecdfs, yearly_monthly_ecdfs
    )

    # 5
    finkelstein_schafer_statistic = abs(
        yearly_monthly_ecdfs - aligned_long_term_monthly_ecdfs
    ).sum(dim="quantile")
    logger.debug("Calculated Finkelstein-Schafer statistic")

    return (
        finkelstein_schafer_statistic,
        daily_statistics,
        yearly_monthly_ecdfs,
        long_term_monthly_ecdfs,
    )


@log_function_call
def calculate_weighted_finkelstein_schafer_statistics(
    location_series_data_array: DataArray | Dataset,
    meteorological_variable: MeteorologicalVariable,
    weighting_scheme: TypicalMeteorologicalMonthWeightingScheme = TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
):
    """Calculate the weighted Finkelstein-Schafer statistic for a meteorological
    variable using a weighting scheme.

    Parameters
    ----------
    location_series_data_array : DataArray | Dataset
        Time series data as a xarray read object
    meteorological_variable : MeteorologicalVariable
        Meteorological variable to calculate TMY
    weighting_scheme : TypicalMeteorologicalMonthWeightingScheme, optional
        Weighting scheme for the calculation of weights, by default TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT

    Returns
    -------
    dict
        Results in a dictionary including metadata, Finkelstein-Schafer statistic, CDFs and daily statistics
    """
    logger.debug(
        f"Weighting Finkelstein-Schafer statistic for {meteorological_variable.value} "
        f"({weighting_scheme.value})"
    )

    (
        finkelstein_schafer_statistic,
        daily_statistics,
        yearly_monthly_ecdfs,
        long_term_monthly_ecdfs,
    ) = calculate_finkelstein_schafer_statistics(location_series_data_array)

    typical_meteorological_month_weights = (
        get_typical_meteorological_month_weighting_scheme(
            weighting_scheme=weighting_scheme,
            meteorological_variable=meteorological_variable,
        )
    )
    weighted_finkelstein_schafer_statistic = (
        finkelstein_schafer_statistic * typical_meteorological_month_weights
    )
    ranked_finkelstein_schafer_statistic = weighted_finkelstein_schafer_statistic.rank(
        dim="year",
        keep_attrs=True,
    )

    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    return {
        FINKELSTEIN_SCHAEFER_METHOD_COLUMN_NAME: "ISO-15927-4-ECDF",
        RANKED_COLUMN_NAME: ranked_finkelstein_schafer_statistic,
        WEIGHTED_COLUMN_NAME: weighted_finkelstein_schafer_statistic,
        WEIGHTS_COLUMN_NAME: typical_meteorological_month_weights,
        WEIGHTING_SCHEME_COLUMN_NAME: weighting_scheme,
        WEIGHTING_VARIABLE_COLUMN_NAME: meteorological_variable,
        FINKELSTEIN_SCHAEFER_COLUMN_NAME: finkelstein_schafer_statistic,
        DAILY_STATISTICS_COLUMN_NAME: daily_statistics,
        LONG_TERM_MONTHLY_ECDFS_COLUMN_NAME: long_term_monthly_ecdfs,
        YEARLY_MONTHLY_ECDFS_COLUMN_NAME: yearly_monthly_ecdfs,
    }
