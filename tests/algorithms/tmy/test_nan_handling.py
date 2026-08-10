from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from xarray import DataArray

from pvgis.algorithms.tmy.cumulative_distribution import calculate_ecdf, valid_sample_values
from pvgis.algorithms.tmy.finkelstein_schafer import (
    calculate_daily_univariate_statistics,
    calculate_finkelstein_schafer_statistics,
)
from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.api.tmy.tmy import calculate_tmy
from pvgis.constants import TMY_COLUMN_NAME


def test_valid_sample_values_drops_nan():
    sample = np.array([1.0, np.nan, 2.0, np.inf, 3.0])
    assert np.array_equal(valid_sample_values(sample), np.array([1.0, 2.0, 3.0]))


def test_calculate_ecdf_ignores_nan():
    ecdf = calculate_ecdf(np.array([1.0, np.nan, 2.0, 3.0]))
    assert ecdf.sizes["quantile"] > 0


def test_calculate_daily_univariate_statistics_ignores_nan_hours():
    times = pd.date_range("2020-01-01", periods=48, freq="h")
    values = np.linspace(0.0, 10.0, 48)
    values[5:10] = np.nan
    series = DataArray(values, coords={"time": times}, dims=["time"])
    daily = calculate_daily_univariate_statistics(series)
    assert daily.sizes["time"] == 2
    assert np.isfinite(daily["mean"].values).all()


def test_calculate_finkelstein_schafer_statistics_with_sparse_nan():
    times = pd.date_range("2018-01-01", "2020-12-31 23:00", freq="h")
    values = 10 + 5 * np.sin(np.arange(len(times)) / 100)
    values[::500] = np.nan
    series = DataArray(values, coords={"time": times}, dims=["time"])
    fs, *_ = calculate_finkelstein_schafer_statistics(series)
    assert np.isfinite(fs.values).all()


DATA = Path(__file__).resolve().parents[3] / "data"


@pytest.mark.skipif(not (DATA / "sample_era5_sis_over_esti.nc").exists(), reason="sample data missing")
def test_calculate_tmy_with_nan_containing_ghi_through_2024():
    results = calculate_tmy(
        time_series=DATA / "sample_era5landplus_t2m_over_esti.nc",
        meteorological_variables=[
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        ],
        longitude=8.75,
        latitude=45.75,
        start_time=datetime(2014, 1, 1),
        end_time=datetime(2024, 12, 31),
        variable="t2m",
        meteorological_time_series={
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: DATA / "sample_era5landplus_t2m_over_esti.nc",
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: DATA / "sample_era5_sis_over_esti.nc",
        },
        data_variables={
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: "t2m",
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: "sis",
        },
        tolerance=0.2,
    )
    assert MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE in results
    assert results[MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE][TMY_COLUMN_NAME].sizes["time"] > 0
