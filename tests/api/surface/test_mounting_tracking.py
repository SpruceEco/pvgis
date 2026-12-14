"""Tests for mounting / tracking validation and tracked pose helper."""

from math import pi

import numpy as np
import pytest

from pvgis.api.surface.mounting import (
    MountingType,
    TrackingType,
    optimiser_mode_for_mounting,
    validate_mounting_options,
)
from pvgis.api.surface.parameter_models import (
    SurfacePositionOptimizerMethod,
    SurfacePositionOptimizerMode,
)
from pvgis.api.surface.tracking import calculate_tracked_surface_position_series
from pvgis.cli.typer.battery import parse_enum_in_any_case


def test_mounting_and_tracking_enum_values_are_camel_case():
    assert MountingType.fixed.value == "Fixed"
    assert MountingType.tracking.value == "Tracking"
    assert TrackingType.horizontal_ns.value == "Horizontal-NS"
    assert TrackingType.two_axis.value == "Two-Axis"
    assert TrackingType.vertical.value == "Vertical"
    assert TrackingType.horizontal_ew.value == "Horizontal-EW"
    assert TrackingType.inclined.value == "Inclined"


@pytest.mark.parametrize(
    "token",
    ["fixed", "Fixed", "FIXED", "FiXeD"],
)
def test_mounting_enum_case_insensitive(token):
    parse = parse_enum_in_any_case(MountingType)
    assert parse(token) is MountingType.fixed


@pytest.mark.parametrize(
    "token",
    ["two-axis", "Two-Axis", "TWO-AXIS", "two_axis", "TWO_AXIS"],
)
def test_tracking_enum_case_and_separator_insensitive(token):
    parse = parse_enum_in_any_case(TrackingType)
    assert parse(token) is TrackingType.two_axis


@pytest.mark.parametrize(
    "token",
    ["L-BFGS-B", "l-bfgs-b", "l_bfgs_b", "L_BFGS_B"],
)
def test_optimiser_method_case_insensitive(token):
    parse = parse_enum_in_any_case(SurfacePositionOptimizerMethod)
    assert parse(token) is SurfacePositionOptimizerMethod.l_bfgs_b


def test_parse_enum_passes_through_member():
    parse = parse_enum_in_any_case(MountingType)
    assert parse(MountingType.tracking) is MountingType.tracking



def test_fixed_rejects_tracking_type():
    with pytest.raises(ValueError, match="tracking_type"):
        validate_mounting_options(
            MountingType.fixed,
            TrackingType.two_axis,
        )


def test_tracking_requires_type():
    with pytest.raises(ValueError, match="required"):
        validate_mounting_options(
            MountingType.tracking,
            None,
        )


def test_tracking_forbids_orientation_and_tilt_optimisation():
    with pytest.raises(ValueError, match="only valid for Fixed"):
        validate_mounting_options(
            MountingType.tracking,
            TrackingType.vertical,
            optimise=SurfacePositionOptimizerMode.Orientation_and_Tilt,
        )


def test_tracking_forbids_orientation_optimisation():
    with pytest.raises(ValueError, match="only valid for Fixed"):
        validate_mounting_options(
            MountingType.tracking,
            TrackingType.vertical,
            optimise=SurfacePositionOptimizerMode.Orientation,
        )


def test_two_axis_forbids_tilt_optimisation():
    with pytest.raises(ValueError, match="not supported"):
        validate_mounting_options(
            MountingType.tracking,
            TrackingType.two_axis,
            optimise=SurfacePositionOptimizerMode.Tilt,
        )


def test_vertical_allows_tilt_optimisation_validation():
    validate_mounting_options(
        MountingType.tracking,
        TrackingType.vertical,
        optimise=SurfacePositionOptimizerMode.Tilt,
    )


def test_fixed_geometry_optimiser_mode():
    mode = optimiser_mode_for_mounting(
        MountingType.fixed,
        None,
        optimise=SurfacePositionOptimizerMode.Orientation_and_Tilt,
    )
    assert mode == SurfacePositionOptimizerMode.Orientation_and_Tilt


def test_fixed_orientation_optimiser_mode():
    mode = optimiser_mode_for_mounting(
        MountingType.fixed,
        None,
        optimise=SurfacePositionOptimizerMode.Orientation,
    )
    assert mode == SurfacePositionOptimizerMode.Orientation


def test_vertical_allows_tilt_optimiser_mode():
    mode = optimiser_mode_for_mounting(
        MountingType.tracking,
        TrackingType.vertical,
        optimise=SurfacePositionOptimizerMode.Tilt,
    )
    assert mode == SurfacePositionOptimizerMode.Tilt


def test_two_axis_pose_faces_sun():
    altitude = np.array([pi / 4])
    azimuth = np.array([pi])
    pose = calculate_tracked_surface_position_series(
        altitude, azimuth, TrackingType.two_axis
    )
    assert pose.surface_tilt[0] == pytest.approx(pi / 2 - pi / 4)
    assert pose.surface_orientation[0] == pytest.approx(pi)


def test_vertical_keeps_axis_tilt():
    altitude = np.array([pi / 6, pi / 3])
    azimuth = np.array([0.0, pi / 2])
    pose = calculate_tracked_surface_position_series(
        altitude, azimuth, TrackingType.vertical, axis_tilt=0.4
    )
    np.testing.assert_allclose(pose.surface_tilt, [0.4, 0.4])
    np.testing.assert_allclose(pose.surface_orientation, azimuth)


def test_night_zeros_tilt():
    altitude = np.array([-0.1])
    azimuth = np.array([0.0])
    pose = calculate_tracked_surface_position_series(
        altitude, azimuth, TrackingType.two_axis
    )
    assert pose.surface_tilt[0] == 0.0


def test_as_radians_array_accepts_float_model_and_ndarray():
    from pvgis import SurfaceTilt
    from pvgis.api.surface.tracking import as_radians_array
    from pvgis.constants import RADIANS

    np.testing.assert_allclose(as_radians_array(0.5), np.asarray(0.5))
    np.testing.assert_allclose(
        as_radians_array(SurfaceTilt(value=0.25, unit=RADIANS)),
        np.asarray(0.25),
    )
    series = np.array([0.1, 0.2, 0.3])
    np.testing.assert_allclose(as_radians_array(series), series)


def test_two_axis_incidence_cosine_near_one_when_sun_up():
    """Two-axis tracker with matching alt/az yields incidence cosine ≈ 1."""
    from pvgis.api.position.conversions import (
        convert_north_to_south_radians_convention,
    )
    from pvgis.api.surface.tracking import as_radians_array

    # Midday-like geometry: altitude 45°, azimuth south (π from north).
    altitude = np.array([pi / 4])
    azimuth_north = np.array([pi])
    pose = calculate_tracked_surface_position_series(
        altitude, azimuth_north, TrackingType.two_axis
    )
    zenith = pi / 2 - altitude
    tilt = as_radians_array(pose.surface_tilt)
    orientation_south = convert_north_to_south_radians_convention(
        pose.surface_orientation
    )
    azimuth_south = convert_north_to_south_radians_convention(azimuth_north)
    cosine = np.cos(zenith) * np.cos(tilt) + np.sin(tilt) * np.sin(zenith) * np.cos(
        azimuth_south - orientation_south
    )
    np.testing.assert_allclose(cosine, 1.0, atol=1e-6)


def test_resolve_tracking_no_longer_raises():
    from pandas import date_range
    from zoneinfo import ZoneInfo

    from pvgis.api.surface.resolve import resolve_surface_geometry

    timestamps = date_range("2020-06-21", periods=3, freq="h", tz="UTC")
    resolved = resolve_surface_geometry(
        mounting=MountingType.tracking,
        tracking_type=TrackingType.two_axis,
        longitude=8.0,
        latitude=45.0,
        elevation=100.0,
        surface_orientation=pi,
        surface_tilt=0.5,
        timestamps=timestamps,
        timezone=ZoneInfo("UTC"),
    )
    assert resolved.mounting is MountingType.tracking
    assert resolved.tracking_type is TrackingType.two_axis
    assert resolved.surface_tilt == pytest.approx(0.5)


def test_power_series_tracking_and_fixed_scalar_regression():
    """Tracking injects poses; fixed scalars still produce a power series."""
    from math import radians

    from pandas import date_range
    from zoneinfo import ZoneInfo

    from pvgis.api.power.photovoltaic import calculate_photovoltaic_power_output_series
    from pvgis.constants import (
        MOUNTING_COLUMN_NAME,
        SURFACE_ORIENTATION_COLUMN_NAME,
        SURFACE_TILT_COLUMN_NAME,
        TRACKED_SURFACE_ORIENTATION_COLUMN_NAME,
        TRACKED_SURFACE_TILT_COLUMN_NAME,
        TRACKING_TYPE_COLUMN_NAME,
    )

    timestamps = date_range("2020-06-21 06:00", periods=6, freq="h", tz="UTC")
    kwargs = dict(
        longitude=radians(8.0),
        latitude=radians(45.0),
        elevation=100.0,
        timestamps=timestamps,
        timezone=ZoneInfo("UTC"),
        verbose=1,
        log=0,
    )
    fixed = calculate_photovoltaic_power_output_series(
        surface_orientation=pi,
        surface_tilt=0.5,
        mounting=MountingType.fixed,
        **kwargs,
    )
    tracked = calculate_photovoltaic_power_output_series(
        surface_orientation=pi,
        surface_tilt=0.5,
        mounting=MountingType.tracking,
        tracking_type=TrackingType.two_axis,
        **kwargs,
    )
    assert fixed.value.shape == timestamps.shape
    assert tracked.value.shape == timestamps.shape
    assert np.isfinite(fixed.value).any()
    assert np.isfinite(tracked.value).any()
    # Two-axis should harvest at least as much as a fixed 0.5 rad tilt over the day.
    assert float(np.nansum(tracked.value)) >= float(np.nansum(fixed.value)) * 0.9

    # Fixed: scalar face pose. Tracking: hourly face pose (not input placeholders).
    assert fixed.components[MOUNTING_COLUMN_NAME] == MountingType.fixed.value
    assert isinstance(fixed.components[SURFACE_ORIENTATION_COLUMN_NAME], float)
    assert isinstance(fixed.components[SURFACE_TILT_COLUMN_NAME], float)
    assert tracked.components[MOUNTING_COLUMN_NAME] == MountingType.tracking.value
    assert tracked.components[TRACKING_TYPE_COLUMN_NAME] == TrackingType.two_axis.value
    assert tracked.components[SURFACE_ORIENTATION_COLUMN_NAME].shape == timestamps.shape
    assert tracked.components[SURFACE_TILT_COLUMN_NAME].shape == timestamps.shape
    # Two-Axis face tilt is not the unused input placeholder 0.5.
    assert not np.allclose(
        tracked.components[SURFACE_TILT_COLUMN_NAME],
        np.full(timestamps.shape, 0.5),
    )
    assert TRACKED_SURFACE_ORIENTATION_COLUMN_NAME in tracked.components
    assert TRACKED_SURFACE_TILT_COLUMN_NAME in tracked.components
    # tracked_surface_* stay in radians for CLI uniplot; face-pose fields
    # follow angle_output_units (radians here).
    np.testing.assert_allclose(
        tracked.components[SURFACE_TILT_COLUMN_NAME],
        tracked.components[TRACKED_SURFACE_TILT_COLUMN_NAME],
    )



def test_tilt_objective_forwards_tracking_kwargs():
    """Tilt trials must score with mounting/tracking (5.3-style), not fixed-only."""
    from unittest.mock import MagicMock, patch

    from pvgis.api.surface.power import calculate_mean_negative_photovoltaic_power_output

    with patch(
        "pvgis.api.surface.power.calculate_photovoltaic_power_output_series"
    ) as calc:
        calc.return_value = MagicMock(value=np.array([1.0, 2.0, 3.0]))
        loss = calculate_mean_negative_photovoltaic_power_output(
            surface_angle=0.4,
            objective_function_arguments={
                "longitude": 0.15,
                "latitude": 0.8,
                "elevation": 100.0,
                "surface_orientation": pi,
                "mounting": MountingType.tracking,
                "tracking_type": TrackingType.vertical,
            },
            mode=SurfacePositionOptimizerMode.Tilt,
        )
    assert loss == pytest.approx(-2.0)
    assert calc.call_args.kwargs["surface_tilt"] == pytest.approx(0.4)
    assert calc.call_args.kwargs["mounting"] is MountingType.tracking
    assert calc.call_args.kwargs["tracking_type"] is TrackingType.vertical


def test_resolve_forwards_tracking_into_optimiser():
    from unittest.mock import patch

    from pandas import date_range
    from zoneinfo import ZoneInfo

    from pvgis.api.surface.resolve import resolve_surface_geometry
    from pvgis import SurfaceOrientation, SurfaceTilt
    from pvgis.constants import RADIANS, SURFACE_ORIENTATION_NAME, SURFACE_TILT_NAME

    timestamps = date_range("2020-06-21", periods=3, freq="h", tz="UTC")
    fake = {
        SURFACE_ORIENTATION_NAME: SurfaceOrientation(value=pi, unit=RADIANS),
        SURFACE_TILT_NAME: SurfaceTilt(value=0.55, unit=RADIANS, optimal=True),
    }
    with patch(
        "pvgis.api.surface.resolve.optimise_surface_position", return_value=fake
    ) as opt:
        resolved = resolve_surface_geometry(
            mounting=MountingType.tracking,
            tracking_type=TrackingType.inclined,
            optimise=SurfacePositionOptimizerMode.Tilt,
            longitude=0.15,
            latitude=0.8,
            elevation=100.0,
            surface_orientation=pi,
            surface_tilt=0.3,
            timestamps=timestamps,
            timezone=ZoneInfo("UTC"),
        )
    assert opt.call_args.kwargs["mounting"] is MountingType.tracking
    assert opt.call_args.kwargs["tracking_type"] is TrackingType.inclined
    assert resolved.surface_tilt == pytest.approx(0.55)
    assert resolved.optimal_surface_tilt is True



def test_horizontal_ns_uses_hour_angle_for_aspect():
    """5.3: timeAngle <= 0 → east (π/2), else west (1.5π)."""
    altitude = np.array([0.5, 0.5])
    azimuth = np.array([1.0, 1.0])  # same az so stand-in would not flip
    hour_angle = np.array([-0.2, 0.3])
    pose = calculate_tracked_surface_position_series(
        altitude,
        azimuth,
        TrackingType.horizontal_ns,
        solar_hour_angle=hour_angle,
    )
    np.testing.assert_allclose(pose.surface_orientation, [pi / 2, 1.5 * pi])
