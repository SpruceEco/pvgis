"""Backward-compatible alias for :mod:`pvgis.api.power.photovoltaic`.

Prefer importing from ``pvgis.api.power.photovoltaic``.
"""

from pvgis.api.power.photovoltaic import *  # noqa: F401,F403
from pvgis.api.power.photovoltaic import (  # noqa: F401
    calculate_photovoltaic_power_output_series,
    )
