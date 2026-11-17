"""Performance CLI for battery summary tables.

Reuses the ``power battery`` command implementation; output mode is selected
from the parent Typer group name (``performance`` → summary tables).
"""

from pvgis.cli.power.battery import battery

__all__ = ["battery"]
