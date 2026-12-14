"""API tests for battery dual power models."""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from pandas import date_range

from pvgis import BatteryPower
from pvgis.algorithms.pvgis.battery import (
    battery_performance_from_power,
    shift_consumption_profile,
)
from pvgis.api.power.battery import (
    BatteryModel,
    BatteryType,
    ConsumptionAlignment,
    PhotovoltaicModel,
    calculate_battery_performance,
    calculate_multiple_surfaces_battery_performance,
)
from pvgis.constants import SYSTEM_EFFICIENCY_BATTERY_DEFAULT


def test_simplified_model_matches_poa_times_system_efficiency():
    """Legacy SHS: power = inclined POA × SE × peak (not raw GHI)."""
    fake_inclined = MagicMock()
    fake_inclined.value = np.full(24, 1000.0)

    with patch(
        "pvgis.api.power.battery.calculate_global_inclined_irradiance_series",
        return_value=fake_inclined,
    ) as mocked:
        power = calculate_battery_performance(
            photovoltaic_model=PhotovoltaicModel.simplified,
            battery_model=BatteryModel.simple,
            global_horizontal_irradiance=np.full(24, 800.0),
            direct_horizontal_irradiance=np.zeros(24),
            peak_power=1.0,
            battery_capacity_wh=1000.0,
            cutoff_percent=0.0,
            consumption=1000.0,
            consumption_fraction=np.full(24, 1.0 / 24.0),
        )

    mocked.assert_called_once()
    assert mocked.call_args.kwargs["apply_reflectivity_factor"] is False
    assert isinstance(power, BatteryPower)
    assert power.value.shape == (24,)

    performance = battery_performance_from_power(power)
    produced = 1000.0 * SYSTEM_EFFICIENCY_BATTERY_DEFAULT
    surplus = produced - 1000.0 / 24.0
    assert performance.days == 1
    assert performance.days_full == 1
    assert performance.energy_surplus_wh == pytest.approx(24 * surplus)


def test_simplified_model_accepts_custom_system_efficiency():
    fake_inclined = MagicMock()
    fake_inclined.value = np.full(24, 1000.0)

    with patch(
        "pvgis.api.power.battery.calculate_global_inclined_irradiance_series",
        return_value=fake_inclined,
    ):
        power = calculate_battery_performance(
            photovoltaic_model=PhotovoltaicModel.simplified,
            battery_model=BatteryModel.simple,
            system_efficiency=0.5,
            global_horizontal_irradiance=np.full(24, 1000.0),
            direct_horizontal_irradiance=np.zeros(24),
            peak_power=1.0,
            battery_capacity_wh=1000.0,
            cutoff_percent=0.0,
            consumption=1000.0,
            consumption_fraction=np.full(24, 1.0 / 24.0),
        )
    performance = battery_performance_from_power(power)
    surplus = 1000.0 * 0.5 - 1000.0 / 24.0
    assert performance.energy_surplus_wh == pytest.approx(24 * surplus)


def test_pvgis_model_uses_photovoltaic_power_series():
    fake_power = MagicMock()
    fake_power.value = np.full(24, 500.0)
    fake_power.components = {"power": np.full(24, 500.0)}

    with patch(
        "pvgis.api.power.battery.calculate_photovoltaic_power_output_series",
        return_value=fake_power,
    ) as mocked:
        power = calculate_battery_performance(
            photovoltaic_model=PhotovoltaicModel.pvgis,
            battery_model=BatteryModel.simple,
            longitude=0.0,
            latitude=0.785,
            elevation=100.0,
            peak_power=1.0,
            battery_capacity_wh=1000.0,
            cutoff_percent=0.0,
            consumption=1000.0,
            consumption_fraction=np.full(24, 1.0 / 24.0),
        )

    mocked.assert_called_once()
    assert mocked.call_args.kwargs["apply_reflectivity_factor"] is True
    assert isinstance(power, BatteryPower)
    performance = battery_performance_from_power(power)
    assert performance.days == 1
    # 500 Wh/h vs ~41.7 Wh load → surplus every hour from a full battery.
    assert performance.days_full == 1
    assert performance.energy_surplus_wh == pytest.approx(24 * (500.0 - 1000.0 / 24.0))


def test_maximum_power_point_battery_model_via_api():
    fake_inclined = MagicMock()
    fake_inclined.value = np.full(24, 1000.0)
    with patch(
        "pvgis.api.power.battery.calculate_global_inclined_irradiance_series",
        return_value=fake_inclined,
    ):
        power = calculate_battery_performance(
            photovoltaic_model=PhotovoltaicModel.simplified,
            battery_model=BatteryModel.maximum_power_point,
            battery_type=BatteryType.li_ion_12v,
            global_horizontal_irradiance=np.full(24, 1000.0),
            direct_horizontal_irradiance=np.zeros(24),
            peak_power=1.0,
            battery_capacity_wh=1000.0,
            cutoff_percent=0.0,
            consumption=1000.0,
            consumption_fraction=np.full(24, 1.0 / 24.0),
        )
    performance = battery_performance_from_power(power)

    assert isinstance(power, BatteryPower)
    assert performance.days == 1
    assert performance.charge_histogram.sum() == 24


def test_coupled_iv_uses_builtin_power_matrix():
    from pvgis.constants import GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME

    fake_inclined = MagicMock()
    fake_inclined.value = np.full(24, 900.0)
    fake_inclined.components = {}
    with patch(
        "pvgis.api.power.battery.calculate_global_inclined_irradiance_series",
        return_value=fake_inclined,
    ) as mocked:
        power = calculate_battery_performance(
            battery_model=BatteryModel.coupled_iv,
            global_horizontal_irradiance=np.full(24, 800.0),
            direct_horizontal_irradiance=np.zeros(24),
            surface_orientation=1.2,
            surface_tilt=0.4,
            peak_power=1.0,
            battery_capacity_wh=1000.0,
            consumption=500.0,
            consumption_fraction=np.full(24, 1.0 / 24.0),
        )
    mocked.assert_called_once()
    assert mocked.call_args.kwargs["surface_orientation"] == 1.2
    assert mocked.call_args.kwargs["surface_tilt"] == 0.4
    assert mocked.call_args.kwargs["apply_reflectivity_factor"] is False
    performance = battery_performance_from_power(power)

    assert isinstance(power, BatteryPower)
    assert power.value.shape == (24,)
    assert np.allclose(
        power.components[GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME], np.full(24, 900.0)
    )
    assert performance.days == 1
    assert performance.charge_histogram.sum() == 24


def test_utc_timezone_resolves_consumption_zone_from_location():
    from zoneinfo import ZoneInfo

    from pvgis.api.power.battery import _resolve_consumption_timezone

    zone = _resolve_consumption_timezone(
        ZoneInfo("UTC"), longitude=np.radians(8.625), latitude=np.radians(45.825)
    )
    assert str(zone) == "Europe/Rome"


def test_legacy_longitude_consumption_alignment():
    fake_inclined = MagicMock()
    fake_inclined.value = np.full(24, 1000.0)
    with patch(
        "pvgis.api.power.battery.calculate_global_inclined_irradiance_series",
        return_value=fake_inclined,
    ):
        power = calculate_battery_performance(
            photovoltaic_model=PhotovoltaicModel.simplified,
            battery_model=BatteryModel.simple,
            consumption_alignment=ConsumptionAlignment.longitude,
            longitude=np.radians(30.0),
            timestamps=date_range("2023-01-01", periods=24, freq="h", tz="UTC"),
            global_horizontal_irradiance=np.full(24, 1000.0),
            direct_horizontal_irradiance=np.zeros(24),
            peak_power=1.0,
            battery_capacity_wh=1000.0,
            cutoff_percent=0.0,
            consumption=1000.0,
        )
    performance = battery_performance_from_power(power)
    assert isinstance(power, BatteryPower)
    assert performance.days == 1
    rolled = shift_consumption_profile(30.0)
    np.testing.assert_allclose(power.consumption_wh, 1000.0 * rolled)
    assert rolled.shape == (24,)
    assert float(rolled.sum()) == pytest.approx(1.0, abs=1e-6)


def test_multi_surface_list_length_mismatch_raises():
    with pytest.raises(ValueError, match="same length"):
        calculate_multiple_surfaces_battery_performance(
            photovoltaic_model=PhotovoltaicModel.simplified,
            battery_model=BatteryModel.simple,
            global_horizontal_irradiance=np.full(24, 1000.0),
            direct_horizontal_irradiance=np.zeros(24),
            surface_orientation=[0.0, 3.14],
            surface_tilt=[0.5],
            peak_power=[1.0, 1.0],
            battery_capacity_wh=1000.0,
            consumption=1000.0,
            consumption_fraction=np.full(24, 1.0 / 24.0),
        )  # validation runs before inclined irradiance


def test_simplified_multi_equals_scalar_when_geometry_matches():
    """Same tilt/aspect on both surfaces: multi peaks [1,1] ≡ scalar peak 2."""
    fake_inclined = MagicMock()
    fake_inclined.value = np.full(24, 900.0)
    kwargs = dict(
        photovoltaic_model=PhotovoltaicModel.simplified,
        battery_model=BatteryModel.simple,
        global_horizontal_irradiance=np.full(24, 1000.0),
        direct_horizontal_irradiance=np.zeros(24),
        battery_capacity_wh=1000.0,
        cutoff_percent=0.0,
        consumption=1000.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        surface_orientation=0.0,
        surface_tilt=0.5,
    )
    with patch(
        "pvgis.api.power.battery.calculate_global_inclined_irradiance_series",
        return_value=fake_inclined,
    ):
        scalar = calculate_battery_performance(peak_power=2.0, **kwargs)
        multi = calculate_multiple_surfaces_battery_performance(
            peak_power=[1.0, 1.0],
            surface_orientation=[0.0, 0.0],
            surface_tilt=[0.5, 0.5],
            photovoltaic_model=PhotovoltaicModel.simplified,
            battery_model=BatteryModel.simple,
            global_horizontal_irradiance=np.full(24, 1000.0),
            direct_horizontal_irradiance=np.zeros(24),
            battery_capacity_wh=1000.0,
            cutoff_percent=0.0,
            consumption=1000.0,
            consumption_fraction=np.full(24, 1.0 / 24.0),
        )
    np.testing.assert_allclose(multi.value, scalar.value)


def test_simplified_uses_surface_geometry_for_inclined_irradiance():
    fake_inclined = MagicMock()
    fake_inclined.value = np.full(24, 500.0)
    with patch(
        "pvgis.api.power.battery.calculate_global_inclined_irradiance_series",
        return_value=fake_inclined,
    ) as mocked:
        calculate_battery_performance(
            photovoltaic_model=PhotovoltaicModel.simplified,
            battery_model=BatteryModel.simple,
            surface_orientation=1.2,
            surface_tilt=0.4,
            global_horizontal_irradiance=np.full(24, 1000.0),
            direct_horizontal_irradiance=np.zeros(24),
            peak_power=1.0,
            battery_capacity_wh=1000.0,
            consumption=1000.0,
            consumption_fraction=np.full(24, 1.0 / 24.0),
        )
    assert mocked.call_args.kwargs["surface_orientation"] == 1.2
    assert mocked.call_args.kwargs["surface_tilt"] == 0.4


def test_pvgis_multi_uses_multi_surface_photovoltaic_api():
    fake_power = MagicMock()
    fake_power.value = np.full(24, 400.0)
    fake_power.components = {"power": np.full(24, 400.0)}

    with patch(
        "pvgis.api.power.battery.calculate_photovoltaic_power_output_series_from_multiple_surfaces",
        return_value=fake_power,
    ) as mocked:
        power = calculate_multiple_surfaces_battery_performance(
            photovoltaic_model=PhotovoltaicModel.pvgis,
            battery_model=BatteryModel.simple,
            longitude=0.0,
            latitude=0.785,
            elevation=100.0,
            surface_orientation=[0.0, 3.14],
            surface_tilt=[0.6, 0.6],
            peak_power=[0.5, 0.5],
            battery_capacity_wh=1000.0,
            cutoff_percent=0.0,
            consumption=1000.0,
            consumption_fraction=np.full(24, 1.0 / 24.0),
        )

    mocked.assert_called_once()
    assert isinstance(power, BatteryPower)
    assert power.value.shape == (24,)


@pytest.mark.parametrize("multiple", [False, True])
@pytest.mark.parametrize(
    "missing", ["global_horizontal_irradiance", "direct_horizontal_irradiance"]
)
def test_simplified_rejects_unpaired_irradiance(multiple, missing):
    inputs = {
        "global_horizontal_irradiance": np.zeros(24),
        "direct_horizontal_irradiance": np.zeros(24),
    }
    del inputs[missing]
    calculate = (
        calculate_multiple_surfaces_battery_performance
        if multiple
        else calculate_battery_performance
    )
    with pytest.raises(ValueError, match="requires both"):
        calculate(photovoltaic_model=PhotovoltaicModel.simplified, **inputs)


def test_simplified_rejects_mismatched_irradiance_lengths():
    with pytest.raises(ValueError, match="must match the global horizontal"):
        calculate_battery_performance(
            photovoltaic_model=PhotovoltaicModel.simplified,
            global_horizontal_irradiance=np.zeros(24),
            direct_horizontal_irradiance=np.zeros(23),
        )


@pytest.mark.parametrize("reflectivity", [None, False, True])
@pytest.mark.parametrize("supply_irradiance", [False, True])
def test_simplified_zero_irradiance_produces_no_energy(reflectivity, supply_irradiance):
    inputs = {}
    if supply_irradiance:
        inputs = {
            "global_horizontal_irradiance": np.zeros(24),
            "direct_horizontal_irradiance": np.zeros(24),
        }
    power = calculate_battery_performance(
        photovoltaic_model=PhotovoltaicModel.simplified,
        longitude=np.radians(8.625),
        latitude=np.radians(45.825),
        surface_orientation=np.pi,
        surface_tilt=np.radians(35),
        timestamps=date_range("2023-06-21", periods=24, freq="h", tz="UTC"),
        apply_reflectivity_factor=reflectivity,
        verbose=1,
        **inputs,
    )
    np.testing.assert_array_equal(power.produced_wh, np.zeros(24))
    np.testing.assert_array_equal(power.components["power_without_loss"], np.zeros(24))


def test_simplified_reflection_diagnostics_match_unattenuated_irradiance():
    profile = np.maximum(np.sin(np.pi * (np.arange(24) - 5) / 14), 0)
    inputs = dict(
        photovoltaic_model=PhotovoltaicModel.simplified,
        longitude=np.radians(8.625),
        latitude=np.radians(45.825),
        surface_orientation=np.pi,
        surface_tilt=np.radians(35),
        timestamps=date_range("2023-06-21", periods=24, freq="h", tz="UTC"),
        global_horizontal_irradiance=800 * profile,
        direct_horizontal_irradiance=600 * profile,
        peak_power=1.0,
        verbose=1,
    )
    unattenuated = calculate_battery_performance(**inputs)
    reflected = calculate_battery_performance(**inputs, apply_reflectivity_factor=True)
    from pvgis.constants import (
        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
        GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME,
        REFLECTIVITY_COLUMN_NAME,
    )

    np.testing.assert_allclose(
        reflected.components[
            GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME
        ],
        unattenuated.components[GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME],
        atol=1e-4,
    )
    np.testing.assert_allclose(
        reflected.components[GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME],
        reflected.components[GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME]
        + reflected.components[REFLECTIVITY_COLUMN_NAME],
    )
    assert 0 < reflected.produced_wh.sum() < unattenuated.produced_wh.sum()


@pytest.mark.parametrize(
    "peaks,expected", [([1.0, 1.0], 1000.0), ([1.0, 3.0], 2200.0), ([0.0, 0.0], 0.0)]
)
def test_multi_surface_power_and_diagnostics_are_weighted_by_peak(peaks, expected):
    from pvgis.constants import GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME

    surfaces = [MagicMock(value=np.full(24, poa)) for poa in (400.0, 600.0)]
    with patch(
        "pvgis.api.power.battery.calculate_global_inclined_irradiance_series",
        side_effect=surfaces,
    ):
        power = calculate_multiple_surfaces_battery_performance(
            photovoltaic_model=PhotovoltaicModel.simplified,
            global_horizontal_irradiance=np.full(24, 800.0),
            direct_horizontal_irradiance=np.full(24, 600.0),
            surface_orientation=[0.0, np.pi],
            surface_tilt=[0.5, 0.5],
            peak_power=peaks,
            verbose=1,
        )
    np.testing.assert_allclose(power.produced_wh, expected * SYSTEM_EFFICIENCY_BATTERY_DEFAULT)
    np.testing.assert_allclose(power.components["power_without_loss"], expected)
    np.testing.assert_allclose(
        power.components[GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME] * sum(peaks), expected
    )


@pytest.mark.parametrize(
    "longitude,offset", [(30.0, 2), (-30.0, -2), (15.0, 1), (14.999, 0), (8.625, 0)]
)
def test_longitude_alignment_uses_degrees_from_api_radians(longitude, offset):
    from pvgis.api.power.battery import _local_consumption_timestamps

    times = date_range("2023-01-01", periods=24, freq="h", tz="UTC")
    local = _local_consumption_timestamps(
        times, ConsumptionAlignment.longitude, None, np.radians(longitude), 0.0
    )
    np.testing.assert_array_equal(local.hour, (times.hour + offset) % 24)


def test_simplified_raises_when_tracking_requested():
    from pvgis.api.power.battery import (
        _warn_if_simplified_ignores_tracking_or_bifacial,
    )
    from pvgis.api.surface.mounting import MountingType, TrackingType

    with pytest.raises(ValueError, match="Tracking is not supported"):
        _warn_if_simplified_ignores_tracking_or_bifacial(
            photovoltaic_model=PhotovoltaicModel.simplified,
            mounting=MountingType.tracking,
            tracking_type=TrackingType.vertical,
        )


def test_simplified_warns_when_bifacial_ignored():
    from pvgis.api.power.battery import (
        _warn_if_simplified_ignores_tracking_or_bifacial,
    )
    from pvgis.api.power.photovoltaic_module import PhotovoltaicModuleType

    with patch("pvgis.log.logger.warning") as warn:
        _warn_if_simplified_ignores_tracking_or_bifacial(
            photovoltaic_model=PhotovoltaicModel.simplified,
            photovoltaic_module_type=PhotovoltaicModuleType.Bifacial,
        )
    assert warn.call_count == 1
    assert "Bifacial modules are ignored" in warn.call_args.args[0]


def test_pvgis_model_does_not_warn_for_tracking_or_bifacial():
    from pvgis.api.power.battery import (
        _warn_if_simplified_ignores_tracking_or_bifacial,
    )
    from pvgis.api.power.photovoltaic_module import PhotovoltaicModuleType
    from pvgis.api.surface.mounting import MountingType, TrackingType

    with patch("pvgis.log.logger.warning") as warn:
        _warn_if_simplified_ignores_tracking_or_bifacial(
            photovoltaic_model=PhotovoltaicModel.pvgis,
            mounting=MountingType.tracking,
            tracking_type=TrackingType.vertical,
            photovoltaic_module_type=PhotovoltaicModuleType.Bifacial,
        )
    warn.assert_not_called()
