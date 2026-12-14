from numpy import asarray, nanmean
from pandas import DatetimeIndex, to_datetime
from rich.box import HORIZONTALS, SIMPLE_HEAD
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from pvgis.api.utilities.conversions import round_float_values
from pvgis.cli.formatting import (
    format_mounting_or_tracking_label,
    get_display_column_name,
)
from pvgis.cli.print.caption import build_simple_caption
from pvgis.cli.print.legend import build_legend_table
from pvgis.cli.print.panels import build_version_and_fingerprint_columns
from pvgis.constants import (
    ANGLE_UNIT_NAME,
    AXIS_TILT_COLUMN_NAME,
    FINGERPRINT_COLUMN_NAME,
    INCIDENCE_DEFINITION,
    LATITUDE_COLUMN_NAME,
    LONGITUDE_COLUMN_NAME,
    MOUNTING_COLUMN_NAME,
    ROUNDING_PLACES_DEFAULT,
    SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_ORIENTATION_NAME,
    SURFACE_TILT_COLUMN_NAME,
    SURFACE_TILT_NAME,
    SYMBOL_MEAN,
    TRACKING_TYPE_COLUMN_NAME,
    UNIT_NAME,
    UNITS_COLUMN_NAME,
)

console = Console()


def print_tracked_surface_position_table(
    components: dict,
    longitude,
    latitude,
    elevation,
    timestamps: DatetimeIndex,
    timezone,
    title: str = "Tracked Surface Position",
    index: bool = False,
    fingerprint: bool = False,
    rounding_places: int = ROUNDING_PLACES_DEFAULT,
):
    """Print tracked face orientation and tilt as a time-series table."""
    orientation = asarray(
        components.get(SURFACE_ORIENTATION_COLUMN_NAME, []), dtype=float
    ).reshape(-1)
    tilt = asarray(
        components.get(SURFACE_TILT_COLUMN_NAME, []), dtype=float
    ).reshape(-1)
    if orientation.size == 0 or tilt.size == 0:
        return

    from pvgis.api.surface.mounting import TrackingType

    tracking_type = components.get(TRACKING_TYPE_COLUMN_NAME)
    mounting = components.get(MOUNTING_COLUMN_NAME)
    axis_tilt = components.get(AXIS_TILT_COLUMN_NAME)
    units = components.get(UNITS_COLUMN_NAME, "")

    caption = (
        f"[underline]Location[/underline]  "
        f"{get_display_column_name(LONGITUDE_COLUMN_NAME)}, "
        f"{get_display_column_name(LATITUDE_COLUMN_NAME)} = "
        f"[bold]{round_float_values(longitude, rounding_places)}[/bold], "
        f"[bold]{round_float_values(latitude, rounding_places)}[/bold]"
    )
    if elevation is not None:
        caption += f", Elevation: [bold]{int(elevation)} m[/bold]"
    caption += (
        f"\n[underline]Position[/underline]  "
        f"{get_display_column_name(MOUNTING_COLUMN_NAME)}: "
        f"[bold]{format_mounting_or_tracking_label(mounting)}[/bold], "
        f"{get_display_column_name(TRACKING_TYPE_COLUMN_NAME)}: "
        f"[bold]{format_mounting_or_tracking_label(tracking_type)}[/bold]"
    )
    include_axis_tilt = tracking_type in {
        TrackingType.vertical.value,
        TrackingType.inclined.value,
        TrackingType.vertical,
        TrackingType.inclined,
    }
    if include_axis_tilt and axis_tilt is not None:
        caption += (
            f", {get_display_column_name(AXIS_TILT_COLUMN_NAME)}: "
            f"[bold]{round_float_values(axis_tilt, rounding_places)}[/bold]"
        )
    if units:
        caption += f"\n[underline]Units[/underline]  [bold]{units}[/bold]"
    if timezone is not None:
        caption += f", Time zone: [bold]{timezone}[/bold]"

    table = Table(
        title=title,
        caption=caption,
        caption_justify="left",
        expand=False,
        padding=(0, 1),
        box=SIMPLE_HEAD,
        header_style="bold gray50",
        show_footer=True,
        footer_style="white",
        row_styles=["none", "dim"],
        highlight=True,
    )
    if index:
        table.add_column("Index", no_wrap=True)
    table.add_column(
        "Time",
        no_wrap=True,
        footer=f"[blue]{SYMBOL_MEAN}[/blue]",
        footer_style="purple",
    )
    table.add_column(
        get_display_column_name(SURFACE_ORIENTATION_COLUMN_NAME),
        footer=Text(
            str(round_float_values(float(nanmean(orientation)), rounding_places)),
            style="italic blue",
        ),
        no_wrap=True,
    )
    table.add_column(
        get_display_column_name(SURFACE_TILT_COLUMN_NAME),
        footer=Text(
            str(round_float_values(float(nanmean(tilt)), rounding_places)),
            style="italic blue",
        ),
        no_wrap=True,
    )

    n = min(len(timestamps), orientation.size, tilt.size)
    for row_index in range(n):
        row: list = []
        if index:
            row.append(str(row_index + 1))
        row.append(to_datetime(timestamps[row_index]).strftime("%Y-%m-%d %H:%M:%S"))
        row.append(str(round_float_values(float(orientation[row_index]), rounding_places)))
        row.append(str(round_float_values(float(tilt[row_index]), rounding_places)))
        table.add_row(*row)

    console.print(table)

    fingerprint_value = (
        str(components.get(FINGERPRINT_COLUMN_NAME))
        if fingerprint and components.get(FINGERPRINT_COLUMN_NAME) is not None
        else None
    )
    version_and_fingerprint = build_version_and_fingerprint_columns(
        version=False,
        fingerprint=fingerprint_value,
    )
    if version_and_fingerprint is not None:
        console.print(version_and_fingerprint)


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
