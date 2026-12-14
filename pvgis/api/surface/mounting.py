"""Mounting and tracking types for photovoltaic commands.

Follows the API/CLI taxonomy: ``--mounting fixed|tracking`` plus a
``--tracking-type`` enum when mounting is tracking.
"""

from __future__ import annotations

from enum import StrEnum

from pvgis.api.surface.parameter_models import SurfacePositionOptimizerMode


class MountingType(StrEnum):
    """Opposite of tracking is ``Fixed``."""

    fixed = "Fixed"
    tracking = "Tracking"


class TrackingType(StrEnum):
    """Axis tracking subtypes."""

    horizontal_ns = "Horizontal-NS"
    two_axis = "Two-Axis"
    vertical = "Vertical"
    horizontal_ew = "Horizontal-EW"
    inclined = "Inclined"


_TRACKING_TYPES_ALLOWING_TILT_OPTIMISATION = frozenset(
    {TrackingType.vertical, TrackingType.inclined}
)
_TRACKING_TYPES_FORBIDDING_TILT_OPTIMISATION = frozenset(
    {
        TrackingType.horizontal_ns,
        TrackingType.two_axis,
        TrackingType.horizontal_ew,
    }
)


def validate_mounting_options(
    mounting: MountingType,
    tracking_type: TrackingType | None,
    optimise: SurfacePositionOptimizerMode | None = None,
) -> None:
    """Raise ``ValueError`` when mounting / tracking / optimise flags conflict."""
    if mounting == MountingType.fixed:
        if tracking_type is not None:
            raise ValueError(
                "tracking_type applies only when mounting is Tracking"
            )
        return

    if tracking_type is None:
        raise ValueError(
            "tracking_type is required when mounting is Tracking "
            f"(one of: {', '.join(t.value for t in TrackingType)})"
        )

    if optimise is None or optimise is SurfacePositionOptimizerMode.NoneValue:
        return

    if optimise in {
        SurfacePositionOptimizerMode.Orientation,
        SurfacePositionOptimizerMode.Orientation_and_Tilt,
    }:
        raise ValueError(
            f"Optimisation mode {optimise.value!r} is only valid for Fixed mounts. "
            "For Vertical / Inclined tracking, use Tilt only."
        )

    if (
        optimise == SurfacePositionOptimizerMode.Tilt
        and tracking_type in _TRACKING_TYPES_FORBIDDING_TILT_OPTIMISATION
    ):
        raise ValueError(
            f"Tilt optimisation is not supported for tracking type "
            f"'{tracking_type.value}'. "
            "Only Vertical and Inclined axis trackers allow tilt optimisation."
        )


def optimiser_mode_for_mounting(
    mounting: MountingType,
    tracking_type: TrackingType | None,
    optimise: SurfacePositionOptimizerMode | None = None,
) -> SurfacePositionOptimizerMode | None:
    """Return the surface-optimiser mode, or ``None`` when optimisation is off."""
    if optimise is SurfacePositionOptimizerMode.NoneValue:
        optimise = None
    validate_mounting_options(
        mounting=mounting,
        tracking_type=tracking_type,
        optimise=optimise,
    )
    if optimise is None:
        return None

    if mounting == MountingType.tracking:
        if tracking_type in _TRACKING_TYPES_ALLOWING_TILT_OPTIMISATION and (
            optimise == SurfacePositionOptimizerMode.Tilt
        ):
            return SurfacePositionOptimizerMode.Tilt
        return None

    return optimise
