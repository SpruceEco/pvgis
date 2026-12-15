"""Energy CLI for multi-surface photovoltaic-battery summary tables.

Reuses the ``power series multiple-surfaces-with-battery`` command;
output mode is selected from the resource group name (``energy`` → summary).
"""

from pvgis.cli.power.photovoltaic_multiple_surfaces_battery import (
    multiple_surfaces_battery,
)

__all__ = ["multiple_surfaces_battery"]
