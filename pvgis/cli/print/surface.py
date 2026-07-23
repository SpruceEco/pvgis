from rich.box import HORIZONTALS
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pvgis.cli.print.caption import build_simple_caption
from pvgis.cli.print.legend import build_legend_table
from pvgis.cli.print.panels import build_version_and_fingerprint_columns
from pvgis.constants import (
    ANGLE_UNIT_NAME,
    FINGERPRINT_COLUMN_NAME,
    INCIDENCE_DEFINITION,
    LATITUDE_COLUMN_NAME,
    LONGITUDE_COLUMN_NAME,
    ROUNDING_PLACES_DEFAULT,
    SURFACE_ORIENTATION_NAME,
    SURFACE_TILT_NAME,
    UNIT_NAME,
)

console = Console()


def print_surface_position_table(
    surface_position: dict,
    longitude,
    latitude,
    timezone,
    title="Surface Position",
    version: bool = False,
    fingerprint: bool = False,
    rounding_places=ROUNDING_PLACES_DEFAULT,
):
    """ """
    panels = []
    caption = build_simple_caption(
        longitude,
        latitude,
        surface_position,
        timezone,
        user_requested_timezone=None,
        rounding_places=rounding_places,
    )
    # then : Create a Legend table for the symbols in question
    legend = build_legend_table(
        dictionary=surface_position,
        caption=caption,
        column_names=surface_position.keys(),
        show_header=False,
        box=None,
    )
    caption_panel = Panel(
        caption,
        subtitle="[gray]Reference[/gray]",
        subtitle_align="right",
        border_style="dim",
        expand=False,
    )
    legend_panel = (
        Panel(
            legend,
            subtitle="[dim]Legend[/dim]",
            subtitle_align="right",
            border_style="dim",
            expand=False,
            padding=(0, 1),
        )
        if legend is not None
        else None
    )
    # surface position Panel
    table = Table(box=None, show_header=False, show_edge=False, pad_edge=False)
    table.add_column(justify="right", style="none", no_wrap=True)
    table.add_column(justify="left")
    table.add_row(f"{LATITUDE_COLUMN_NAME} :", f"[bold]{latitude}[/bold]")
    table.add_row(f"{LONGITUDE_COLUMN_NAME} :", f"[bold]{longitude}[/bold]")
    # table.add_row("Time :", f"{timestamp[0]}")
    table.add_row("Time zone :", f"{timezone}")
    longest_label_length = max(len(key) for key in surface_position.keys())
    surface_position_keys = {
        SURFACE_ORIENTATION_NAME,
        SURFACE_TILT_NAME,
        ANGLE_UNIT_NAME,
        INCIDENCE_DEFINITION,
        UNIT_NAME,
    }
    for key, value in surface_position.items():
        if key in surface_position_keys:
            padded_key = f"{key} :".ljust(longest_label_length + 3, " ")
            if key == INCIDENCE_DEFINITION:
                value = f"[yellow]{value}[/yellow]"
            table.add_row(padded_key, str(value))
    position_panel = Panel(
        table,
        title="Surface Position",
        box=HORIZONTALS,
        style="",
        expand=False,
        padding=(0, 2),
    )
    panels.append(position_panel)
    fingerprint_value = (
        str(surface_position.get(FINGERPRINT_COLUMN_NAME))
        if fingerprint and surface_position.get(FINGERPRINT_COLUMN_NAME) is not None
        else None
    )
    version_and_fingerprint_and_column = build_version_and_fingerprint_columns(
        version=version,
        fingerprint=fingerprint_value,
    )
    # Use Columns to place them side-by-side
    from rich.columns import Columns

    columns = [caption_panel]
    if legend_panel is not None:
        columns.append(legend_panel)
    console.print(Columns(columns))
    if version_and_fingerprint_and_column is not None:
        console.print(version_and_fingerprint_and_column)
