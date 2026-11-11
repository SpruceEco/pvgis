"""Tests for the hourly series published with every TMY scheme."""

import numpy as np
import pandas as pd
from xarray import DataArray

from pvgis.algorithms.tmy.assemble import smooth_tmy_statistics_by_variable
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
    timestamps = pd.date_range("2010-01-01", periods=8760, freq="h")
    temperature = DataArray(
        np.full(8760, 7.5),
        coords={
            "time": timestamps,
            "tmy_month": ("time", timestamps.month.to_numpy()),
            "source_year": ("time", np.full(8760, 2010)),
        },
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
    published, conversion, solar_altitude = attach_fixed_tmy_output(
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
        longitude=8.6,
        latitude=45.8,
        elevation=100.0,
    )

    assert list(published) == list(FIXED_TMY_OUTPUT_VARIABLES)
    assert MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE in published
    assert conversion == {}
    horizontal = published[MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE][
        TMY_COLUMN_NAME
    ]
    assert np.allclose(horizontal.values, 40.0)
    assert list(published)[:4] == [
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
    ]
    assert solar_altitude.sizes["time"] == 8760
    assert float(np.nanmax(solar_altitude.values)) <= np.pi / 2 + 0.1
    temperature = published[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE][
        TMY_COLUMN_NAME
    ]
    assert float(temperature.values[0]) == 7.5
    diffuse = published[MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE][
        TMY_COLUMN_NAME
    ]
    assert np.allclose(diffuse.values, 60.0)
    direct_normal = published[MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE][
        TMY_COLUMN_NAME
    ]
    assert direct_normal.sizes["time"] == 8760
    assert float(np.nanmax(direct_normal.values)) >= 40.0
    direction = published[MeteorologicalVariable.WIND_DIRECTION][TMY_COLUMN_NAME]
    assert float(direction.values[0]) == 10.0
    pressure = published[MeteorologicalVariable.SURFACE_PRESSURE][TMY_COLUMN_NAME]
    assert float(pressure.values[0]) > 90_000.0


def test_post_selection_smoothing_skips_only_solar():
    """ISO stage (b): smooth after months are assembled; skip solar."""
    timestamps = pd.date_range("2010-01-01", "2011-12-31 23:00", freq="h")
    wind = DataArray(
        np.where(timestamps.month == 1, 0.0, 10.0),
        coords={"time": timestamps},
        dims="time",
        name="wind",
    )
    ghi = _year_series(100.0, "ghi")
    # Step change at every month join in the multi-year GHI source.
    ghi = ghi.copy(data=np.where(timestamps.month == 1, 0.0, 500.0))

    published, _, _ = attach_fixed_tmy_output(
        _selection_results(),
        {
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: ghi,
            MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE: _year_series(
                40.0, "bhi"
            ),
            MeteorologicalVariable.MEAN_WIND_SPEED: wind,
            MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: _year_series(50.0, "rh"),
        },
        longitude=8.6,
        latitude=45.8,
        elevation=100.0,
    )
    published = smooth_tmy_statistics_by_variable(published)

    wind_tmy = published[MeteorologicalVariable.MEAN_WIND_SPEED][TMY_COLUMN_NAME]
    ghi_tmy = published[MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE][
        TMY_COLUMN_NAME
    ]
    # January→February join: wind should be interpolated; GHI kept stepped.
    jan_end = int(np.flatnonzero(wind_tmy.tmy_month.values == 1)[-1])
    assert abs(float(wind_tmy.values[jan_end]) - float(wind_tmy.values[jan_end + 1])) < 10.0
    assert float(ghi_tmy.values[jan_end]) == 0.0
    assert float(ghi_tmy.values[jan_end + 1]) == 500.0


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
