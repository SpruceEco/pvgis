"""Performance CLI for multi-surface off-grid battery summary tables.

Reuses the ``power battery-multi`` command implementation; output mode is
selected from the parent Typer group name (``performance`` → summary tables).
"""

from pvgis.cli.power.battery_multiple_surfaces import battery_multiple_surfaces

__all__ = ["battery_multiple_surfaces"]
