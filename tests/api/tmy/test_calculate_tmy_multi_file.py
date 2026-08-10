from datetime import datetime
from pathlib import Path

import pytest

from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.api.tmy.tmy import calculate_tmy
from pvgis.constants import TMY_COLUMN_NAME


DATA = Path(__file__).resolve().parents[3] / "data"


@pytest.mark.skipif(not (DATA / "sample_era5landplus_t2m_over_esti.nc").exists(), reason="sample data missing")
def test_calculate_tmy_with_separate_netcdf_files():
    results = calculate_tmy(
        time_series=DATA / "sample_era5landplus_t2m_over_esti.nc",
        meteorological_variables=[
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
            MeteorologicalVariable.MEAN_WIND_SPEED,
        ],
        longitude=8.6,
        latitude=45.8,
        start_time=datetime(2014, 1, 1),
        end_time=datetime(2016, 12, 31),
        variable="t2m",
        meteorological_time_series={
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: DATA / "sample_era5landplus_t2m_over_esti.nc",
            MeteorologicalVariable.MEAN_WIND_SPEED: DATA / "sample_era5landplus_wind_speed_2m_over_esti.nc",
        },
        data_variables={
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: "t2m",
            MeteorologicalVariable.MEAN_WIND_SPEED: "wind_speed",
        },
    )

    assert MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE in results
    assert MeteorologicalVariable.MEAN_WIND_SPEED in results
    assert results[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE][TMY_COLUMN_NAME].sizes["time"] > 0
    assert results[MeteorologicalVariable.MEAN_WIND_SPEED][TMY_COLUMN_NAME].sizes["time"] > 0
