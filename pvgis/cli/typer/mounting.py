"""Typer options for mounting and tracking (photovoltaic commands)."""

from __future__ import annotations

import typer

from pvgis.api.surface.mounting import MountingType, TrackingType
from pvgis.api.surface.parameter_models import (
    SurfacePositionOptimizerMethod,
    SurfacePositionOptimizerModeWithoutNone,
)
from pvgis.cli.rich_help_panel_names import rich_help_panel_surface_geometry
from pvgis.cli.typer.battery import enum_choices, parse_enum_in_any_case

typer_option_mounting = typer.Option(
    "--mounting",
    help="Mounting class: Fixed (default) or Tracking. Case-insensitive.",
    parser=parse_enum_in_any_case(MountingType),
    metavar=enum_choices(MountingType),
    show_default=True,
    rich_help_panel=rich_help_panel_surface_geometry,
)

typer_option_tracking_type = typer.Option(
    "--tracking-type",
    help=(
        "Axis tracking subtype when --mounting Tracking "
        "(Horizontal-NS, Two-Axis, Vertical, Horizontal-EW, Inclined). "
        "Case-insensitive."
    ),
    parser=parse_enum_in_any_case(TrackingType),
    metavar=enum_choices(TrackingType),
    show_default=False,
    rich_help_panel=rich_help_panel_surface_geometry,
)

typer_option_optimise = typer.Option(
    "--optimise",
    help=(
        "Optimise surface geometry before the run: Tilt, Orientation, or "
        "Orientation & Tilt (same modes as `pvgis surface optimal-surface-position --mode`). "
        "With --mounting Tracking, only Tilt is allowed (Vertical / Inclined); "
        "each trial tilt is scored with tracked poses. "
        "Omit to keep the given tilt and orientation. Case-insensitive."
    ),
    parser=parse_enum_in_any_case(SurfacePositionOptimizerModeWithoutNone),
    metavar=enum_choices(SurfacePositionOptimizerModeWithoutNone),
    show_default=False,
    rich_help_panel=rich_help_panel_surface_geometry,
)

typer_option_optimiser_method = typer.Option(
    "--optimiser-method",
    help="Surface-position optimiser method (default L-BFGS-B). Case-insensitive.",
    parser=parse_enum_in_any_case(SurfacePositionOptimizerMethod),
    metavar=enum_choices(SurfacePositionOptimizerMethod),
    show_default=True,
    rich_help_panel=rich_help_panel_surface_geometry,
)

MOUNTING_DEFAULT = MountingType.fixed
TRACKING_TYPE_DEFAULT = None
OPTIMISE_DEFAULT = None
OPTIMISER_METHOD_DEFAULT = SurfacePositionOptimizerMethod.l_bfgs_b
