"""Energy CLI for photovoltaic-battery summary tables.

Reuses the ``power series battery`` command implementation; output mode
is selected from the parent Typer group name (``energy`` → summary tables).
"""

from pvgis.cli.power.photovoltaic_battery import battery

__all__ = ["battery"]
