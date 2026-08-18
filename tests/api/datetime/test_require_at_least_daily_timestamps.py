import numpy
import pytest
from pandas import date_range
from xarray import DataArray

from pvgis.algorithms.tmy.models import FinkelsteinSchaferStatisticModel
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
)
from pvgis.algorithms.tmy.weighting_scheme_model import (
    MeteorologicalVariable,
    tmy_weighting_variable_display_name,
)
from pvgis.core.labels import column_display_name
from pvgis.api.datetime.frequency import (
    require_at_least_daily_timestamps,
    require_hourly_timestamps,
)
from pvgis.api.tmy.epw import build_epw_lines
from pvgis.api.tmy.tmy import calculate_tmy
from pvgis.constants import (
    FINKELSTEIN_SCHAEFER_COLUMN_NAME,
    SOURCE_YEARS_COLUMN_NAME,
    TMY_COLUMN_NAME,
    TYPICAL_MONTHS_COLUMN_NAME,
)


def test_tmy_meteorological_variable_keys_are_snake_case():
    for variable in MeteorologicalVariable:
        assert variable.value == variable.value.lower()
        assert " " not in variable.value
    assert MeteorologicalVariable.MEAN_WIND_SPEED.value == "mean_wind_velocity"
    assert (
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE.value
        == "mean_global_horizontal_irradiance"
    )
    assert (
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE.value
        == "mean_direct_normal_irradiance"
    )
    assert (
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE.value
        == "mean_diffuse_horizontal_irradiance"
    )
    assert (
        MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS.value
        == "mean_surface_thermal_radiation_downwards"
    )
    assert MeteorologicalVariable.SURFACE_PRESSURE.value == "mean_surface_pressure"
    for variable in PvgisLegacyMeteorologicalVariable:
        assert variable.value == variable.value.lower()
        assert " " not in variable.value
    assert (
        PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT.value
        == "mean_legacy_beam_coefficient"
    )
    assert (
        column_display_name(MeteorologicalVariable.MEAN_WIND_SPEED.value)
        == "Mean Wind Velocity"
    )
    assert (
        column_display_name(MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE.value)
        == "Mean Global Horizontal Irradiance"
    )
    assert (
        column_display_name(MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE.value)
        == "Maximum Dry Bulb Temperature"
    )


def test_tmy_weighting_variable_display_name_uses_daily_labels():
    assert (
        tmy_weighting_variable_display_name(
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE
        )
        == "Daily Mean Dry Bulb Temperature"
    )
    assert (
        tmy_weighting_variable_display_name(
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
        )
        == "Daily Mean Global Horizontal Irradiance"
    )
    assert (
        tmy_weighting_variable_display_name(
            MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE
        )
        == "Daily Maximum Dry Bulb Temperature"
    )


def test_require_at_least_daily_timestamps_accepts_subdaily():
    require_at_least_daily_timestamps(date_range("2014-01-01", periods=48, freq="30min"))
    require_at_least_daily_timestamps(date_range("2014-01-01", periods=48, freq="h"))


def test_require_at_least_daily_timestamps_accepts_daily():
    require_at_least_daily_timestamps(date_range("2014-01-01", periods=30, freq="D"))


def test_require_at_least_daily_timestamps_rejects_weekly():
    timestamps = date_range("2014-01-01", periods=30, freq="W")
    with pytest.raises(ValueError, match="daily resolution or finer"):
        require_at_least_daily_timestamps(timestamps, context="temperature series")


def test_calculate_tmy_rejects_weekly_series():
    timestamps = date_range("2014-01-01", periods=52, freq="W")
    temperature = DataArray(
        numpy.linspace(0.0, 10.0, len(timestamps)),
        coords={"time": timestamps},
        dims="time",
        name="t2m",
    )
    with pytest.raises(ValueError, match="daily resolution or finer"):
        calculate_tmy(
            meteorological_variables=[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE],
            meteorological_time_series={
                MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: temperature,
            },
            longitude=8.6,
            latitude=45.8,
        )


def test_calculate_tmy_accepts_half_hourly_series():
    timestamps = date_range("2014-01-01", "2016-12-31 23:30", freq="30min")
    temperature = DataArray(
        numpy.sin(numpy.linspace(0.0, 20.0, len(timestamps))),
        coords={"time": timestamps},
        dims="time",
        name="t2m",
    )
    results = calculate_tmy(
        meteorological_variables=[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE],
        meteorological_time_series={
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: temperature,
        },
        longitude=8.6,
        latitude=45.8,
    )
    assert MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE in results
    assert results[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE][TMY_COLUMN_NAME].sizes["time"] > 8760


def test_require_hourly_timestamps_rejects_half_hourly():
    timestamps = date_range("2014-01-01", periods=48, freq="30min")
    with pytest.raises(ValueError, match="hourly"):
        require_hourly_timestamps(timestamps, context="EPW export")


def test_epw_export_rejects_half_hourly_tmy():
    timestamps = date_range("2001-01-01", periods=48, freq="30min")
    tmy = DataArray(
        numpy.linspace(0.0, 10.0, len(timestamps)),
        coords={"time": timestamps},
        dims="time",
        name="temperature",
    )
    months = numpy.arange(1, 13)
    shared = {
        TYPICAL_MONTHS_COLUMN_NAME: DataArray(
            numpy.zeros(12, dtype=int),
            coords={"month": months},
            dims=["month"],
        ),
        SOURCE_YEARS_COLUMN_NAME: DataArray(
            numpy.full(12, 2014),
            coords={"month": months},
            dims=["month"],
        ),
        FinkelsteinSchaferStatisticModel.finkelsteinschafer.value: DataArray(
            numpy.ones((1, 12)),
            coords={"year": [2014], "month": months},
            dims=["year", "month"],
        ),
        FINKELSTEIN_SCHAEFER_COLUMN_NAME: DataArray(
            numpy.ones((1, 12)),
            coords={"year": [2014], "month": months},
            dims=["year", "month"],
        ),
    }
    statistics = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: tmy,
            **shared,
        }
    }
    with pytest.raises(ValueError, match="EPW export"):
        build_epw_lines(
            statistics_by_variable=statistics,
            longitude=8.6,
            latitude=45.8,
            elevation=100.0,
        )
