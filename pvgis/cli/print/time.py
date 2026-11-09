from rich.panel import Panel
from rich.table import Table

from pvgis.constants import (
    END_TIME_COLUMN_NAME_WITH_SYMBOL,
    FREQUENCY_COLUMN_NAME_WITH_SYMBOL,
    START_TIME_COLUMN_NAME_WITH_SYMBOL,
    TIMEZONE_NAME,
)


TIME_OFFSET_COLUMN_NAME = "Time offset (h)"


def format_time_offset_hours(hours: float) -> str:
    """Hours as a short decimal fraction, for example ``-0.5``."""
    return f"{float(hours):.6f}".rstrip("0").rstrip(".") or "0"


def build_time_table(*, include_time_offset: bool = False) -> Table:
    """ """
    time_table = Table(
        box=None,
        show_header=True,
        header_style=None,
        show_edge=False,
        pad_edge=False,
    )
    time_table.add_column(START_TIME_COLUMN_NAME_WITH_SYMBOL, justify="left", style="bold")
    time_table.add_column(
        FREQUENCY_COLUMN_NAME_WITH_SYMBOL, justify="left", style="dim bold"
    )
    time_table.add_column(END_TIME_COLUMN_NAME_WITH_SYMBOL, justify="left", style="dim bold")
    time_table.add_column(TIMEZONE_NAME, justify="left", style="dim bold")
    if include_time_offset:
        time_table.add_column(TIME_OFFSET_COLUMN_NAME, justify="left", style="dim bold")

    return time_table


def build_time_panel(
    time_table,
    safe_box: bool = True,
    expand: bool = False,
    padding: tuple = (0, 2),
) -> Panel:
    """ """
    return Panel(
        time_table,
        # title="Time",
        # subtitle="Time",
        # subtitle_align="right",
        safe_box=safe_box,
        border_style="dim",
        expand=expand,
        padding=padding,
    )
