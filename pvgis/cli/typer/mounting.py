"""Typer options for surface geometry optimisation (photovoltaic commands)."""

from __future__ import annotations

import typer

from pvgis.api.surface.parameter_models import (
    SurfacePositionOptimizerMethod,
    SurfacePositionOptimizerModeWithoutNone,
)
from pvgis.cli.rich_help_panel_names import rich_help_panel_surface_geometry
from pvgis.cli.typer.battery import enum_choices, parse_enum_in_any_case

typer_option_optimise = typer.Option(
    "--optimise",
    help=(
        "Optimise surface geometry before the run: Tilt, Orientation, or "
        "Orientation & Tilt (same modes as `pvgis surface optimal-surface-position --mode`). "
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

OPTIMISE_DEFAULT = None
OPTIMISER_METHOD_DEFAULT = SurfacePositionOptimizerMethod.l_bfgs_b
