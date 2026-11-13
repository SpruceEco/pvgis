"""Tests for TMY EPW export."""

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from xarray import DataArray

from pvgis.algorithms.tmy.models import FinkelsteinSchaferStatisticModel
from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.api.tmy.epw import (
    assemble_epw_input_hourly_series,
    build_epw_lines,
    calculate_date_from_hour_tmy,
    model_epw_irradiance_from_horizontal_beam_and_diffuse,
    write_tmy_epw,
)
from pvgis.api.tmy.meteorology import (
    calculate_dew_point_temperature_from_relative_humidity,
    calculate_pressure_correction_for_elevation,
    calculate_surface_pressure_from_elevation,
    calculate_surface_thermal_radiation_downwards_from_meteorology,
)
from pvgis.api.tmy.time_offset import (
    DEFAULT_IRRADIANCE_TIME_OFFSET_HOURS,
    calculate_standard_timezone_offset_from_location,
    convert_timestamps_to_local_timezone,
    resolve_irradiance_time_offset_hours,
)
from pvgis.api.tmy.tmy import calculate_tmy
from pvgis.constants import (
    FINKELSTEIN_SCHAEFER_COLUMN_NAME,
    SOURCE_YEARS_COLUMN_NAME,
    TMY_COLUMN_NAME,
    TYPICAL_MONTHS_COLUMN_NAME,
)


def test_calculate_dew_point_temperature_from_relative_humidity_caps_below_dry_bulb():
    dry_bulb_temperature = np.array([20.0, 0.0])
    relative_humidity = np.array([50.0, 80.0])

    dew_point_temperature = calculate_dew_point_temperature_from_relative_humidity(
        dry_bulb_temperature,
        relative_humidity,
    )

    assert dew_point_temperature[0] < dry_bulb_temperature[0]
    assert dew_point_temperature[1] <= dry_bulb_temperature[1] - 0.1


def test_calculate_date_from_hour_tmy_first_hour_is_january_first():
    year, month, day, hour = calculate_date_from_hour_tmy(
        1,
        start_year=2005,
        use_epw_hour=True,
    )

    assert (year, month, day, hour) == (2005, 1, 1, 1)


def test_calculate_date_from_hour_tmy_last_hour_of_year():
    year, month, day, hour = calculate_date_from_hour_tmy(
        8760,
        start_year=2005,
        use_epw_hour=True,
    )

    assert (year, month, day, hour) == (2005, 12, 31, 24)


def test_calculate_standard_timezone_offset_from_location_uses_location_timezone():
    offset = calculate_standard_timezone_offset_from_location(
        longitude=8.61,
        latitude=45.815,
        reference_year=2005,
    )
    assert offset == pytest.approx(1.0)


def test_resolve_irradiance_time_offset_hours_from_float():
    assert resolve_irradiance_time_offset_hours(0.5) == 0.5
    assert resolve_irradiance_time_offset_hours(0) == 0.0
    assert resolve_irradiance_time_offset_hours(3599 / 3600) == pytest.approx(3599 / 3600)
    assert resolve_irradiance_time_offset_hours(-(3599 / 3600)) == pytest.approx(-(3599 / 3600))
    assert DEFAULT_IRRADIANCE_TIME_OFFSET_HOURS == 0.0


def test_resolve_irradiance_time_offset_hours_rejects_an_hour_or_more():
    with pytest.raises(ValueError, match="59:59"):
        resolve_irradiance_time_offset_hours(1)
    with pytest.raises(ValueError, match="59:59"):
        resolve_irradiance_time_offset_hours(-1)


@pytest.mark.skipif(
    not Path("data/sample_auxilary_time_offset_over_esti.nc").exists(),
    reason="sample irradiance time offset data not available",
)
def test_resolve_irradiance_time_offset_hours_from_sarah_netcdf():
    offset = resolve_irradiance_time_offset_hours(
        Path("data/sample_auxilary_time_offset_over_esti.nc"),
        longitude=8.625,
        latitude=45.83,
    )
    assert offset == pytest.approx(0.177101, rel=1e-4)


def test_build_epw_lines_writes_irradiance_time_offset_comment():
    lines = build_epw_lines(
        statistics_by_variable=_minimal_statistics_by_variable(),
        longitude=8.61,
        latitude=45.815,
        elevation=225.0,
        timezone_offset=1.0,
        irradiance_time_offset=0.1771,
        legacy_beam_is_horizontal=True,
    )

    assert "COMMENTS 2,Irradiance Time Offset (h):0.1771" in lines


def test_build_epw_lines_applies_irradiance_time_offset_to_direct_normal():
    """The offset moves the sun used to convert horizontal beam into direct normal."""
    common = dict(
        statistics_by_variable=_minimal_statistics_by_variable(),
        longitude=8.61,
        latitude=45.815,
        elevation=225.0,
        timezone_offset=1.0,
        legacy_beam_is_horizontal=True,
    )
    baseline = build_epw_lines(**common, irradiance_time_offset=0.0)
    shifted = build_epw_lines(**common, irradiance_time_offset=0.5)
    # 21 June 12:00 of the non-leap TMY year, after the 8 header lines.
    data_index = 8 + 171 * 24 + 12
    baseline_fields = baseline[data_index].split(",")
    shifted_fields = shifted[data_index].split(",")

    assert float(baseline_fields[13]) == pytest.approx(float(shifted_fields[13]))
    assert float(baseline_fields[14]) != pytest.approx(float(shifted_fields[14]))


def test_convert_timestamps_to_local_timezone_from_naive_utc():
    timestamps = pd.date_range("2005-01-01 00:00", periods=2, freq="h")
    converted = convert_timestamps_to_local_timezone(
        timestamps,
        longitude=8.61,
        latitude=45.815,
    )
    assert converted.tz is not None
    assert converted[0].hour == 1


def test_model_epw_irradiance_from_horizontal_beam_and_diffuse():
    horizontal_beam_irradiance = np.array([100.0, 0.0])
    diffuse_horizontal_irradiance = np.array([50.0, 20.0])
    solar_altitude_radians = np.array([np.pi / 4, 0.0])

    (
        global_horizontal_irradiance,
        direct_normal_irradiance,
        diffuse_horizontal_irradiance_out,
    ) = model_epw_irradiance_from_horizontal_beam_and_diffuse(
        horizontal_beam_irradiance=horizontal_beam_irradiance,
        diffuse_horizontal_irradiance=diffuse_horizontal_irradiance,
        solar_altitude_radians=solar_altitude_radians,
    )

    assert global_horizontal_irradiance[0] == pytest.approx(150.0)
    assert direct_normal_irradiance[0] == pytest.approx(100.0 / np.sin(np.pi / 4))
    assert diffuse_horizontal_irradiance_out[0] == pytest.approx(50.0)
    assert direct_normal_irradiance[1] == 0.0


def _minimal_statistics_by_variable() -> dict:
    timestamps = pd.date_range("2005-01-01", periods=8760, freq="h")
    years = [2010, 2011, 2012]
    months = np.arange(1, 13)
    typical_months = DataArray(
        np.arange(12),
        coords={"month": months},
        dims=["month"],
    )
    source_years = DataArray(
        [years[index % len(years)] for index in range(12)],
        coords={"month": months},
        dims=["month"],
    )
    reference_ranked = DataArray(
        np.ones((len(years), 12)),
        coords={"year": years, "month": months},
        dims=["year", "month"],
    )

    def _hourly(name: str, base: float) -> DataArray:
        values = base + np.sin(np.arange(8760) * 2 * np.pi / 8760)
        return DataArray(values, coords={"time": timestamps}, dims=["time"], name=name)

    shared = {
        TYPICAL_MONTHS_COLUMN_NAME: typical_months,
        SOURCE_YEARS_COLUMN_NAME: source_years,
        FinkelsteinSchaferStatisticModel.finkelsteinschafer.value: reference_ranked,
        FINKELSTEIN_SCHAEFER_COLUMN_NAME: reference_ranked,
    }

    return {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: _hourly("temperature", 10.0),
            **shared,
        },
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: {
            TMY_COLUMN_NAME: _hourly("relative_humidity", 60.0),
            **shared,
        },
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: {
            TMY_COLUMN_NAME: _hourly("global_horizontal_irradiance", 200.0),
            **shared,
        },
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: {
            TMY_COLUMN_NAME: _hourly("direct_normal_irradiance", 150.0),
            **shared,
        },
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: {
            TMY_COLUMN_NAME: _hourly("diffuse_horizontal_irradiance", 80.0),
            **shared,
        },
        MeteorologicalVariable.MEAN_WIND_SPEED: {
            TMY_COLUMN_NAME: _hourly("wind_speed", 2.0),
            **shared,
        },
    }


def test_assemble_epw_input_hourly_series_supplements_clear_sky_irradiance():
    timestamps = pd.date_range("2014-01-01", "2014-12-31 23:00", freq="h")
    ghi = DataArray(
        np.linspace(0.0, 800.0, len(timestamps)),
        coords={"time": timestamps},
        dims="time",
        name="global_horizontal_irradiance",
    )
    resolved = assemble_epw_input_hourly_series(
        meteorological_time_series={
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: ghi,
        },
        global_horizontal_irradiance_series=None,
        direct_horizontal_irradiance_series=None,
        longitude=8.6,
        latitude=45.8,
        elevation=255.0,
        timestamps=timestamps,
        start_time=None,
        end_time=None,
        neighbor_lookup="nearest",
        tolerance=None,
        mask_and_scale=True,
        in_memory=True,
        verbose=0,
    )
    assert MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE in resolved
    assert MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE in resolved
    assert len(resolved[MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE]) == len(
        timestamps
    )


def test_build_epw_lines_iso_scheme_with_ghi_only_tmy():
    input_timestamps = pd.date_range("2010-01-01", "2012-12-31 23:00", freq="h")
    tmy_timestamps = pd.date_range("2005-01-01", periods=8760, freq="h")
    months = np.arange(1, 13)
    shared = {
        TYPICAL_MONTHS_COLUMN_NAME: DataArray(
            np.tile(np.arange(3), 4),
            coords={"month": months},
            dims=["month"],
        ),
        SOURCE_YEARS_COLUMN_NAME: DataArray(
            np.full(12, 2010),
            coords={"month": months},
            dims=["month"],
        ),
        FinkelsteinSchaferStatisticModel.finkelsteinschafer.value: DataArray(
            np.ones((3, 12)),
            coords={"year": [2010, 2011, 2012], "month": months},
            dims=["year", "month"],
        ),
        FINKELSTEIN_SCHAEFER_COLUMN_NAME: DataArray(
            np.ones((3, 12)),
            coords={"year": [2010, 2011, 2012], "month": months},
            dims=["year", "month"],
        ),
    }

    def _hourly(timestamps: pd.DatetimeIndex, name: str, base: float) -> DataArray:
        values = base + np.sin(np.arange(len(timestamps)) * 2 * np.pi / len(timestamps))
        return DataArray(values, coords={"time": timestamps}, dims=["time"], name=name)

    statistics = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: _hourly(tmy_timestamps, "temperature", 10.0),
            **shared,
        },
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: {
            TMY_COLUMN_NAME: _hourly(tmy_timestamps, "relative_humidity", 60.0),
            **shared,
        },
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: {
            TMY_COLUMN_NAME: _hourly(tmy_timestamps, "global_horizontal_irradiance", 200.0),
            **shared,
        },
    }
    input_hourly = assemble_epw_input_hourly_series(
        meteorological_time_series={
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: _hourly(
                input_timestamps, "global_horizontal_irradiance", 200.0
            ),
        },
        global_horizontal_irradiance_series=None,
        direct_horizontal_irradiance_series=None,
        longitude=8.6,
        latitude=45.8,
        elevation=255.0,
        timestamps=input_timestamps,
        start_time=None,
        end_time=None,
        neighbor_lookup="nearest",
        tolerance=None,
        mask_and_scale=True,
        in_memory=True,
        verbose=0,
    )
    lines = build_epw_lines(
        statistics_by_variable=statistics,
        longitude=8.6,
        latitude=45.8,
        elevation=255.0,
        timezone_offset=1.0,
        input_hourly_series=input_hourly,
        legacy_beam_is_horizontal=True,
    )
    assert len(lines) == 8 + 8760


def test_calculate_surface_thermal_radiation_downwards_from_meteorology_matches_magnitude():
    dry_bulb_temperature = np.array([0.82])
    dew_point_temperature = np.array([0.17])

    surface_thermal_radiation_downwards = (
        calculate_surface_thermal_radiation_downwards_from_meteorology(
            dry_bulb_temperature,
            dew_point_temperature,
        )
    )

    assert 200.0 < surface_thermal_radiation_downwards[0] < 350.0


def test_calculate_surface_pressure_from_elevation_matches_legacy_correction():
    elevation = 255.0
    surface_pressure = calculate_surface_pressure_from_elevation(elevation)

    assert surface_pressure == pytest.approx(
        101_325.0 * calculate_pressure_correction_for_elevation(elevation),
        rel=1e-6,
    )


def test_build_epw_lines_uses_simulated_surface_thermal_radiation_and_pressure():
    lines = build_epw_lines(
        statistics_by_variable=_minimal_statistics_by_variable(),
        longitude=8.61,
        latitude=45.815,
        elevation=225.0,
        timezone_offset=1.0,
        legacy_beam_is_horizontal=True,
    )

    first_data = lines[8].split(",")
    surface_thermal_radiation_downwards = float(first_data[12])
    surface_pressure = float(first_data[9])

    assert surface_thermal_radiation_downwards > 0.0
    assert surface_pressure == pytest.approx(
        calculate_surface_pressure_from_elevation(225.0),
        rel=1e-3,
    )


def test_build_epw_lines_header_and_row_count():
    lines = build_epw_lines(
        statistics_by_variable=_minimal_statistics_by_variable(),
        longitude=8.61,
        latitude=45.815,
        elevation=225.0,
        timezone_offset=1.0,
        legacy_beam_is_horizontal=True,
    )

    assert lines[0].startswith("LOCATION,PVGIS-TMY")
    assert "HOLIDAYS/DAYLIGHT SAVING,No,0,0,0" in lines
    assert len(lines) == 8 + 8760
    assert lines[8].split(",")[20] == "999"


def test_write_tmy_epw_round_trip(tmp_path: Path):
    path = tmp_path / "tmy.epw"
    write_tmy_epw(
        path,
        statistics_by_variable=_minimal_statistics_by_variable(),
        longitude=8.61,
        latitude=45.815,
        elevation=225.0,
        timezone_offset=1.0,
    )

    content = path.read_text(encoding="utf-8").splitlines()
    assert content[0].startswith("LOCATION,")
    assert len(content) == 8 + 8760
    first_data = content[8].split(",")
    assert first_data[:4] == ["2010", "1", "1", "1"]


@pytest.mark.skipif(
    not Path("data/sample_era5landplus_t2m_over_esti.nc").exists(),
    reason="sample data not available",
)
def test_calculate_tmy_epw_export(tmp_path: Path):
    results = calculate_tmy(
        time_series=Path("data/sample_era5landplus_t2m_over_esti.nc"),
        meteorological_variables=[
            MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
            MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY,
            MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
            MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
            MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE,
            MeteorologicalVariable.MEAN_WIND_SPEED,
        ],
        longitude=8.6,
        latitude=45.8,
        start_time=datetime(2014, 1, 1),
        end_time=datetime(2016, 12, 31),
    )

    path = write_tmy_epw(
        tmp_path / "sample.epw",
        statistics_by_variable=results,
        longitude=8.6,
        latitude=45.8,
        elevation=225.0,
        timezone_offset=1.0,
    )

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 8 + 8760
