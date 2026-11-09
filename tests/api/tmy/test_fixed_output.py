"""Tests for the hourly series published with every TMY scheme."""

import numpy as np
import pandas as pd
from xarray import DataArray

from pvgis.algorithms.tmy.weighting_scheme_model import (
    FIXED_TMY_OUTPUT_VARIABLES,
    MeteorologicalVariable,
)
from pvgis.api.tmy.fixed_output import attach_fixed_tmy_output
from pvgis.cli.meteo.tmy.helpers.output import _monthly_summary_series
from pvgis.constants import (
    FINKELSTEIN_SCHAEFER_COLUMN_NAME,
    RANKED_COLUMN_NAME,
    SOURCE_YEARS_COLUMN_NAME,
    TMY_COLUMN_NAME,
    TYPICAL_MONTHS_COLUMN_NAME,
)


def _year_series(value: float, name: str) -> DataArray:
    timestamps = pd.date_range("2010-01-01", "2011-12-31 23:00", freq="h")
    return DataArray(
        np.full(len(timestamps), value, dtype=float),
        coords={"time": timestamps},
        dims="time",
        name=name,
    )


def _selection_results() -> dict:
    months = np.arange(1, 13)
    typical_months = DataArray(
        np.zeros(12, dtype=int),
        coords={"month": months},
        dims="month",
    )
    ranked = DataArray(
        np.ones((2, 12)),
        coords={"year": [2010, 2011], "month": months},
        dims=["year", "month"],
    )
    temperature = DataArray(
        np.full(8760, 7.5),
        coords={"time": pd.date_range("2010-01-01", periods=8760, freq="h")},
        dims="time",
        name="mean_dry_bulb_temperature",
    )
    shared = {
        TYPICAL_MONTHS_COLUMN_NAME: typical_months,
        SOURCE_YEARS_COLUMN_NAME: DataArray(
            np.full(12, 2010),
            coords={"month": months},
            dims="month",
        ),
        RANKED_COLUMN_NAME: ranked,
        FINKELSTEIN_SCHAEFER_COLUMN_NAME: ranked,
    }
    return {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: temperature,
            **shared,
        }
    }


def test_attach_fixed_tmy_output_reuses_temperature_and_derives_diffuse():
    published = attach_fixed_tmy_output(
        _selection_results(),
        {
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: _year_series(
                100.0, "ghi"
            ),
            MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE: _year_series(
                40.0, "bhi"
            ),
            MeteorologicalVariable.MEAN_WIND_SPEED: _year_series(3.0, "wind"),
            MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: _year_series(50.0, "rh"),
            MeteorologicalVariable.WIND_DIRECTION: _year_series(10.0, "direction"),
        },
        elevation=100.0,
    )

    assert list(published) == list(FIXED_TMY_OUTPUT_VARIABLES)
    temperature = published[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE][
        TMY_COLUMN_NAME
    ]
    assert float(temperature.values[0]) == 7.5
    diffuse = published[MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE][
        TMY_COLUMN_NAME
    ]
    assert np.allclose(diffuse.values, 60.0)
    direction = published[MeteorologicalVariable.WIND_DIRECTION][TMY_COLUMN_NAME]
    assert float(direction.values[0]) == 10.0
    pressure = published[MeteorologicalVariable.SURFACE_PRESSURE][TMY_COLUMN_NAME]
    assert float(pressure.values[0]) > 90_000.0


def test_monthly_summary_uses_circular_mean_for_wind_direction():
    timestamps = pd.date_range("2010-01-01", periods=2, freq="h")
    series = DataArray(
        [0.0, 359.0],
        coords={"time": timestamps},
        dims="time",
    )
    monthly = _monthly_summary_series(
        series,
        MeteorologicalVariable.WIND_DIRECTION,
    )
    assert float(monthly.sel(month=1).values) > 359.0
