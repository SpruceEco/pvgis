"""Resolve and validate per-variable meteorological inputs for TMY."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

from xarray import DataArray, Dataset

from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable

TimeSeriesSource = Path | DataArray | Dataset


def resolve_meteorological_time_series(
    meteorological_variable: MeteorologicalVariable,
    *,
    time_series: TimeSeriesSource,
    meteorological_time_series: Mapping[MeteorologicalVariable, TimeSeriesSource] | None = None,
) -> TimeSeriesSource:
    """Resolve the input series for one meteorological variable.

    Parameters
    ----------
    meteorological_variable : MeteorologicalVariable
        Variable whose series should be resolved.
    time_series : Path or DataArray or Dataset
        Fallback series used when no per-variable mapping is provided.
    meteorological_time_series : mapping of MeteorologicalVariable to Path or DataArray or Dataset, optional
        Per-variable series override map.

    Returns
    -------
    Path or DataArray or Dataset
        Series selected for ``meteorological_variable``.
    """
    if meteorological_time_series and meteorological_variable in meteorological_time_series:
        return meteorological_time_series[meteorological_variable]
    return time_series


def resolve_meteorological_data_variable(
    meteorological_variable: MeteorologicalVariable,
    *,
    variable: str | None,
    data_variables: Mapping[MeteorologicalVariable, str] | None = None,
) -> str | None:
    """Resolve the NetCDF data-variable name for one meteorological variable.

    Parameters
    ----------
    meteorological_variable : MeteorologicalVariable
        Variable whose data-variable name should be resolved.
    variable : str or None
        Fallback data-variable name.
    data_variables : mapping of MeteorologicalVariable to str, optional
        Per-variable data-variable override map.

    Returns
    -------
    str or None
        Selected data-variable name, or ``None`` when none is available.
    """
    if data_variables and meteorological_variable in data_variables:
        return data_variables[meteorological_variable]
    return variable


def validate_meteorological_time_series(
    meteorological_variables: list[MeteorologicalVariable],
    *,
    time_series: TimeSeriesSource,
    meteorological_time_series: Mapping[MeteorologicalVariable, TimeSeriesSource] | None,
) -> None:
    """Raise if any requested meteorological variable lacks an input series.

    Parameters
    ----------
    meteorological_variables : list of MeteorologicalVariable
        Variables that must each resolve to a series.
    time_series : Path or DataArray or Dataset
        Fallback series used when no per-variable mapping is provided.
    meteorological_time_series : mapping of MeteorologicalVariable to Path or DataArray or Dataset or None
        Per-variable series override map.

    Raises
    ------
    ValueError
        If one or more variables cannot be resolved to an input series.
    """
    missing = [
        meteorological_variable.value
        for meteorological_variable in meteorological_variables
        if resolve_meteorological_time_series(
            meteorological_variable,
            time_series=time_series,
            meteorological_time_series=meteorological_time_series,
        )
        is None
    ]
    if missing:
        raise ValueError(
            "Each meteorological variable needs its own time series file. "
            f"Missing inputs for: {', '.join(missing)}"
        )
