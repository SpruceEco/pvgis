from pathlib import Path

from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.cli.meteo.tmy.helpers.inputs import (
    ClearSkySeries,
    build_meteorological_time_series_inputs,
    uses_per_variable_time_series,
)
from pvgis.constants import (
    DEW_POINT_TEMPERATURE_DEFAULT,
    RELATIVE_HUMIDITY_DEFAULT,
    WIND_SPEED_DEFAULT,
)


def test_uses_per_variable_time_series_detects_extra_files():
    assert uses_per_variable_time_series(
        meteorological_variables=[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE],
        temperature_series=None,
        relative_humidity_series=None,
        global_horizontal_irradiance_series=Path("ghi.nc"),
        direct_horizontal_irradiance_series=None,
        wind_speed_series=None,
    )


def test_uses_per_variable_time_series_detects_dew_point_variable():
    assert uses_per_variable_time_series(
        meteorological_variables=[MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE],
        temperature_series=None,
        relative_humidity_series=None,
        global_horizontal_irradiance_series=None,
        direct_horizontal_irradiance_series=None,
        wind_speed_series=None,
    )


def test_uses_per_variable_time_series_detects_constant_temperature():
    assert uses_per_variable_time_series(
        meteorological_variables=[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE],
        temperature_series=25,
        relative_humidity_series=None,
        global_horizontal_irradiance_series=None,
        direct_horizontal_irradiance_series=None,
        wind_speed_series=None,
    )


def test_build_meteorological_time_series_inputs_maps_separate_files():
    temperature = Path("temperature.nc")
    ghi = Path("ghi.nc")
    wind = Path("wind.nc")

    series, variables = build_meteorological_time_series_inputs(
        temperature_series=temperature,
        dew_point_temperature_series=None,
        relative_humidity_series=None,
        global_horizontal_irradiance_series=ghi,
        direct_horizontal_irradiance_series=None,
        wind_speed_series=wind,
        meteorological_variables=[
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
            MeteorologicalVariable.MEAN_WIND_SPEED,
        ],
        include_wind_for_tiebreak=False,
    )

    assert series[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE] == temperature
    assert series[MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE] == ghi
    assert series[MeteorologicalVariable.MEAN_WIND_SPEED] == wind
    # Every file holds a single variable, selected automatically (None).
    assert variables == {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: None,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: None,
        MeteorologicalVariable.MEAN_WIND_SPEED: None,
    }


def test_build_meteorological_time_series_inputs_uses_clear_sky_for_missing_irradiance():
    temperature = Path("temperature.nc")

    series, variables = build_meteorological_time_series_inputs(
        temperature_series=temperature,
        dew_point_temperature_series=None,
        relative_humidity_series=None,
        global_horizontal_irradiance_series=None,
        direct_horizontal_irradiance_series=None,
        wind_speed_series=None,
        meteorological_variables=[
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
            MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
        ],
        include_wind_for_tiebreak=False,
    )

    assert series[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE] == temperature
    assert (
        series[MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE]
        is ClearSkySeries.GLOBAL_HORIZONTAL_IRRADIANCE
    )
    assert (
        series[MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE]
        is ClearSkySeries.DIRECT_NORMAL_IRRADIANCE
    )
    assert variables == {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: None,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: None,
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: None,
    }


def test_build_meteorological_time_series_inputs_maps_relative_humidity_constant():
    series, variables = build_meteorological_time_series_inputs(
        temperature_series=Path("temperature.nc"),
        dew_point_temperature_series=DEW_POINT_TEMPERATURE_DEFAULT,
        relative_humidity_series=70,
        global_horizontal_irradiance_series=None,
        direct_horizontal_irradiance_series=None,
        wind_speed_series=WIND_SPEED_DEFAULT,
        meteorological_variables=[
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
            MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY,
        ],
        include_wind_for_tiebreak=False,
    )

    assert series[MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY] == 70
    assert variables[MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY] is None


def test_build_meteorological_time_series_inputs_maps_dew_point_constant():
    shared = Path("temperature.nc")

    series, variables = build_meteorological_time_series_inputs(
        temperature_series=shared,
        dew_point_temperature_series=DEW_POINT_TEMPERATURE_DEFAULT,
        relative_humidity_series=RELATIVE_HUMIDITY_DEFAULT,
        global_horizontal_irradiance_series=None,
        direct_horizontal_irradiance_series=None,
        wind_speed_series=WIND_SPEED_DEFAULT,
        meteorological_variables=[
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
            MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE,
        ],
        include_wind_for_tiebreak=False,
    )

    assert series[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE] == shared
    assert series[MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE] == (
        DEW_POINT_TEMPERATURE_DEFAULT
    )
    assert variables[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE] is None
    assert variables[MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE] is None


def test_build_meteorological_time_series_inputs_accepts_constant_temperature():
    series, variables = build_meteorological_time_series_inputs(
        temperature_series=25,
        dew_point_temperature_series=None,
        relative_humidity_series=None,
        global_horizontal_irradiance_series=None,
        direct_horizontal_irradiance_series=None,
        wind_speed_series=None,
        meteorological_variables=[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE],
        include_wind_for_tiebreak=False,
    )

    assert series[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE] == 25
    assert variables[MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE] is None
