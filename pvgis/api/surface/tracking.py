"""Per-timestep tracked surface pose.

Ports the geometry branches of ``updateGeometryYear`` in
``rsun_standalone_hourly_opt.cpp`` for each :class:`TrackingType` to NumPy.

Pose series are injected into the inclined irradiance / power cascade and
broadcast with solar position arrays (see ``as_radians_array``).
"""

from __future__ import annotations

from typing import Any

import numpy as np
from numpy import ndarray

from pvgis import TrackedSurfacePosition
from pvgis.api.surface.mounting import TrackingType
from pvgis.constants import RADIANS

_PI = np.pi
_PI_HALF = np.pi / 2


def as_radians_array(angle: Any) -> ndarray:
    """Coerce float, angle model, or array-like to a float ``ndarray`` of radians.

    Accepts plain numbers, objects with a ``.radians`` property (e.g.
    ``SurfaceTilt`` / ``SurfaceOrientation``), or NumPy arrays. Scalars become
    0-d arrays so callers can broadcast uniformly.
    """
    if angle is None:
        raise TypeError("angle must not be None")
    if hasattr(angle, "radians"):
        return np.asarray(angle.radians, dtype=float)
    return np.asarray(angle, dtype=float)


def calculate_tracked_surface_position_series(
    solar_altitude: ndarray,
    solar_azimuth: ndarray,
    tracking_type: TrackingType,
    axis_tilt: float = 0.0,
    solar_hour_angle: ndarray | None = None,
) -> TrackedSurfacePosition:
    """Return tracked orientation and tilt for each timestep.

    Parameters
    ----------
    solar_altitude, solar_azimuth
        Solar position in radians (same azimuth convention as the C++ r.sun
        stand-alone: used directly as in ``sunVarGeom``).
    tracking_type
        Axis tracking subtype.
    axis_tilt
        Fixed axis inclination in radians for vertical / inclined trackers
        (C++ ``slope`` / ``sinAxisSlope``). Ignored for two-axis and
        horizontal-axis types.
    solar_hour_angle
        Hour angle in radians; used for ``horizontal-ns`` (≤ 0 → morning /
        east aspect, else afternoon / west), matching 5.3 ``timeAngle``.
        When omitted, azimuth ≤ π is used as a stand-in.
    """
    solar_altitude_radians = np.asarray(solar_altitude, dtype=float).reshape(-1)
    solar_azimuth_radians = np.asarray(solar_azimuth, dtype=float).reshape(-1)
    if solar_altitude_radians.shape != solar_azimuth_radians.shape:
        raise ValueError("solar_altitude and solar_azimuth must have the same shape")

    below_horizon = solar_altitude_radians <= 0.0
    # Avoid division by zero near sunrise / sunset in horizontal-axis formulas.
    tangent_solar_altitude = np.tan(np.clip(solar_altitude_radians, 1e-6, None))

    if tracking_type == TrackingType.two_axis:
        surface_tilt = np.clip(_PI_HALF - solar_altitude_radians, 0.0, _PI_HALF)
        surface_orientation = solar_azimuth_radians.copy()
    elif tracking_type == TrackingType.vertical:
        surface_tilt = np.full(solar_altitude_radians.shape, float(axis_tilt))
        surface_orientation = solar_azimuth_radians.copy()
    elif tracking_type == TrackingType.horizontal_ew:
        surface_orientation = np.where(
            (solar_azimuth_radians > _PI_HALF)
            & (solar_azimuth_radians < _PI + _PI_HALF),
            _PI,
            0.001,
        )
        surface_tilt = np.abs(
            np.arctan(np.cos(solar_azimuth_radians) / tangent_solar_altitude)
        )
    elif tracking_type == TrackingType.horizontal_ns:
        if solar_hour_angle is None:
            is_morning = solar_azimuth_radians <= _PI  # stand-in when hour angle absent
        else:
            is_morning = np.asarray(solar_hour_angle, dtype=float).reshape(-1) <= 0.0
            if is_morning.shape != solar_altitude_radians.shape:
                raise ValueError(
                    "solar_hour_angle must match solar_altitude / solar_azimuth"
                )
        surface_orientation = np.where(is_morning, _PI_HALF, 1.5 * _PI)
        surface_tilt = np.abs(
            np.arctan(np.sin(solar_azimuth_radians) / tangent_solar_altitude)
        )
    elif tracking_type == TrackingType.inclined:
        surface_orientation, surface_tilt = _inclined_axis_pose(
            solar_altitude_radians,
            solar_azimuth_radians,
            float(axis_tilt),
        )
    else:
        raise ValueError(f"Unsupported tracking type: {tracking_type}")

    surface_tilt = np.where(below_horizon, 0.0, surface_tilt)
    return TrackedSurfacePosition(
        surface_orientation=surface_orientation,
        surface_tilt=surface_tilt,
        unit=RADIANS,
        tracking_type=tracking_type.value,
    )


def _inclined_axis_pose(
    solar_altitude_radians: ndarray,
    solar_azimuth_radians: ndarray,
    axis_tilt: float,
) -> tuple[ndarray, ndarray]:
    """Inclined-axis tracker surface orientation and tilt."""
    cosine_axis_tilt = np.cos(axis_tilt)
    sine_axis_tilt = np.sin(axis_tilt)
    local_azimuth = _PI - solar_azimuth_radians
    sine_local_azimuth = np.sin(local_azimuth)
    cosine_local_azimuth = np.cos(local_azimuth)
    sine_solar_altitude = np.sin(solar_altitude_radians)
    cosine_solar_altitude = np.cos(solar_altitude_radians)

    rotation_denominator = (
        cosine_local_azimuth * cosine_solar_altitude * sine_axis_tilt
        + sine_solar_altitude * cosine_axis_tilt
    )
    # Guard near-singular geometry.
    rotation_denominator = np.where(
        np.abs(rotation_denominator) < 1e-12, 1e-12, rotation_denominator
    )
    axis_rotation = np.arctan(
        (sine_local_azimuth * cosine_solar_altitude) / rotation_denominator
    )
    axis_rotation = np.where(
        (axis_rotation < 0.0) & (local_azimuth > 0.0),
        axis_rotation + _PI,
        axis_rotation,
    )
    axis_rotation = np.where(
        (axis_rotation > 0.0) & (local_azimuth < 0.0),
        axis_rotation - _PI,
        axis_rotation,
    )

    cosine_axis_rotation = np.cos(axis_rotation)
    arcsin_argument = np.clip(cosine_axis_tilt * cosine_axis_rotation, -1.0, 1.0)
    surface_tilt = _PI_HALF - np.arcsin(arcsin_argument)
    sine_surface_tilt = np.sin(surface_tilt)
    sine_surface_tilt = np.where(
        np.abs(sine_surface_tilt) < 1e-12, 1e-12, sine_surface_tilt
    )
    arccos_argument = np.clip(
        (sine_axis_tilt * cosine_axis_rotation) / sine_surface_tilt, -1.0, 1.0
    )
    surface_orientation = np.where(
        local_azimuth > 0.0,
        _PI - np.arccos(arccos_argument),
        _PI + np.arccos(arccos_argument),
    )
    return surface_orientation, surface_tilt


def calculate_tracked_surface_position(
    longitude: float,
    latitude: float,
    timestamps,
    timezone,
    tracking_type: TrackingType,
    axis_tilt: float = 0.0,
    *,
    solar_position_model=None,
    solar_time_model=None,
    apply_atmospheric_refraction: bool = True,
    refracted_solar_zenith=None,
    perigee_offset: float | None = None,
    eccentricity_correction_factor: float | None = None,
    angle_output_units: str = RADIANS,
    dtype: str = "float64",
    array_backend: str = "numpy",
    fingerprint: bool = False,
    verbose: int = 0,
    log: int = 0,
    validate_output: bool = True,
) -> dict:
    """Tracked face orientation and tilt for a location and time series.

    Models solar altitude / azimuth (and hour angle for Horizontal-NS), then
    returns a components-style dictionary with scalar metadata, output-unit
    face-pose series for tables / CSV / QR, and radian tracked-pose series for
    uniplots (same keys as photovoltaic power / energy).
    """
    from zoneinfo import ZoneInfo

    from pandas import DatetimeIndex

    from pvgis.api.position.altitude import model_solar_altitude_series
    from pvgis.api.position.azimuth import model_solar_azimuth_series
    from pvgis.api.position.hour_angle import model_solar_hour_angle_series
    from pvgis.api.position.models import (
        SOLAR_POSITION_ALGORITHM_DEFAULT,
        SOLAR_TIME_ALGORITHM_DEFAULT,
        SolarPositionModel,
        SolarTimeModel,
    )
    from pvgis.api.surface.mounting import MountingType
    from pvgis.api.utilities.conversions import (
        convert_angles_to_degrees_if_requested,
        convert_float_to_degrees_if_requested,
    )
    from pvgis.constants import (
        AXIS_TILT_COLUMN_NAME,
        FINGERPRINT_COLUMN_NAME,
        MOUNTING_COLUMN_NAME,
        POSITION_ALGORITHM_COLUMN_NAME,
        SURFACE_ORIENTATION_COLUMN_NAME,
        SURFACE_TILT_COLUMN_NAME,
        TIME_ALGORITHM_COLUMN_NAME,
        TITLE_KEY_NAME,
        TRACKED_POSE_SOLAR_ALTITUDE_COLUMN_NAME,
        TRACKED_SURFACE_ORIENTATION_COLUMN_NAME,
        TRACKED_SURFACE_TILT_COLUMN_NAME,
        TRACKING_TYPE_COLUMN_NAME,
        UNITS_COLUMN_NAME,
    )
    from pvgis.core.hashing import generate_hash

    if solar_position_model is None:
        solar_position_model = SOLAR_POSITION_ALGORITHM_DEFAULT
    if solar_time_model is None:
        solar_time_model = SOLAR_TIME_ALGORITHM_DEFAULT
    if not isinstance(solar_position_model, SolarPositionModel):
        solar_position_model = SolarPositionModel(solar_position_model)
    if not isinstance(solar_time_model, SolarTimeModel):
        solar_time_model = SolarTimeModel(solar_time_model)
    if not isinstance(timestamps, DatetimeIndex):
        timestamps = DatetimeIndex(timestamps)
    if timezone is None:
        timezone = timestamps.tz if timestamps.tz is not None else ZoneInfo("UTC")

    from pvgis.constants import (
        ECCENTRICITY_CORRECTION_FACTOR,
        PERIGEE_OFFSET,
        REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    )

    if perigee_offset is None:
        perigee_offset = PERIGEE_OFFSET
    if eccentricity_correction_factor is None:
        eccentricity_correction_factor = ECCENTRICITY_CORRECTION_FACTOR
    if refracted_solar_zenith is None:
        refracted_solar_zenith = REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT

    solar_altitude_series = model_solar_altitude_series(
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        timezone=timezone,
        solar_position_model=solar_position_model,
        apply_atmospheric_refraction=apply_atmospheric_refraction,
        perigee_offset=perigee_offset,
        eccentricity_correction_factor=eccentricity_correction_factor,
        dtype=dtype,
        array_backend=array_backend,
        verbose=verbose,
        log=log,
        validate_output=validate_output,
    )
    solar_azimuth_series = model_solar_azimuth_series(
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        timezone=timezone,
        solar_position_model=solar_position_model,
        apply_atmospheric_refraction=apply_atmospheric_refraction,
        refracted_solar_zenith=refracted_solar_zenith,
        dtype=dtype,
        array_backend=array_backend,
        verbose=0,
        log=log,
        validate_output=validate_output,
    )

    solar_hour_angle = None
    if tracking_type == TrackingType.horizontal_ns:
        solar_hour_angle_series = model_solar_hour_angle_series(
            longitude=longitude,
            timestamps=timestamps,
            timezone=timezone,
            solar_position_model=solar_position_model,
            solar_time_model=solar_time_model,
            dtype=dtype,
            array_backend=array_backend,
            verbose=0,
            log=log,
            validate_output=validate_output,
        )
        if solar_hour_angle_series is not None:
            solar_hour_angle = solar_hour_angle_series.radians

    tracked = calculate_tracked_surface_position_series(
        solar_altitude=solar_altitude_series.radians,
        solar_azimuth=solar_azimuth_series.radians,
        tracking_type=tracking_type,
        axis_tilt=float(axis_tilt),
        solar_hour_angle=solar_hour_angle,
    )

    components: dict[str, Any] = {
        TITLE_KEY_NAME: "Tracked Surface Position",
        MOUNTING_COLUMN_NAME: MountingType.tracking.value,
        TRACKING_TYPE_COLUMN_NAME: tracking_type.value,
        UNITS_COLUMN_NAME: angle_output_units,
        POSITION_ALGORITHM_COLUMN_NAME: getattr(
            solar_altitude_series, "position_algorithm", None
        ),
        TIME_ALGORITHM_COLUMN_NAME: getattr(
            solar_altitude_series, "timing_algorithm", None
        ),
        # Face pose in requested output units (table / CSV / QR means).
        SURFACE_ORIENTATION_COLUMN_NAME: convert_angles_to_degrees_if_requested(
            tracked.surface_orientation, angle_output_units
        ),
        SURFACE_TILT_COLUMN_NAME: convert_angles_to_degrees_if_requested(
            tracked.surface_tilt, angle_output_units
        ),
        # Always radians for uniplot_tracked_poses_from_components.
        TRACKED_SURFACE_ORIENTATION_COLUMN_NAME: tracked.surface_orientation,
        TRACKED_SURFACE_TILT_COLUMN_NAME: tracked.surface_tilt,
        TRACKED_POSE_SOLAR_ALTITUDE_COLUMN_NAME: solar_altitude_series.radians,
    }
    if tracking_type in (TrackingType.vertical, TrackingType.inclined):
        components[AXIS_TILT_COLUMN_NAME] = convert_float_to_degrees_if_requested(
            float(axis_tilt), angle_output_units
        )

    if fingerprint:
        components[FINGERPRINT_COLUMN_NAME] = generate_hash(
            {
                TRACKING_TYPE_COLUMN_NAME: tracking_type.value,
                AXIS_TILT_COLUMN_NAME: float(axis_tilt),
                TRACKED_SURFACE_ORIENTATION_COLUMN_NAME: tracked.surface_orientation,
                TRACKED_SURFACE_TILT_COLUMN_NAME: tracked.surface_tilt,
            }
        )

    return components
