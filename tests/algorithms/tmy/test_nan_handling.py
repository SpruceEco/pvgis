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


def test_calculate_ecdf_matches_scipy_unique_sample_probabilities():
    from scipy.stats import ecdf as scipy_ecdf

    sample = np.array([1.0, 2.0, 2.0, 3.0])
    calculated = calculate_ecdf(sample)
    reference = scipy_ecdf(sample)
    np.testing.assert_array_equal(calculated["quantile"].values, reference.cdf.quantiles)
    np.testing.assert_array_equal(calculated.values, reference.cdf.probabilities)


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


def test_iso_finkelstein_schafer_statistic_matches_reference_series():
    times = pd.date_range("2018-01-01", "2020-12-31 23:00", freq="h")
    values = 10 + 5 * np.sin(np.arange(len(times)) / 100)
    series = DataArray(values, coords={"time": times}, dims=["time"])
    fs, daily, yearly, long_term = calculate_finkelstein_schafer_statistics(series)

    expected = [
        [0.591398, 0.429412, 0.709677, 0.733333, 0.860215, 0.433333, 0.516129, 0.516129, 0.711111, 0.827957, 0.755556, 0.451613],
        [0.462366, 0.472269, 0.408602, 0.255556, 0.397849, 0.477778, 0.505376, 0.483871, 0.377778, 0.397849, 0.311111, 0.516129],
        [0.978495, 0.507911, 0.354839, 0.322222, 0.387097, 0.533333, 0.709677, 0.709677, 0.333333, 0.397849, 0.333333, 0.569892],
    ]
    np.testing.assert_allclose(fs.values, expected, rtol=0, atol=1e-6)
    assert daily.sizes["time"] == 1096
    assert "year" in yearly.dims and "month" in yearly.dims
    assert "month" in long_term.dims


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
