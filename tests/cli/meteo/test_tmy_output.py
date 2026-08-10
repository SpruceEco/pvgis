import pandas as pd
from io import StringIO
from rich.console import Console
from xarray import DataArray

from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.cli.meteo.tmy.helpers.output import (
    _resolve_tmy_frequency_display,
    build_tmy_time_panel,
)
from pvgis.constants import TMY_COLUMN_NAME


def test_resolve_tmy_frequency_display_from_assembled_tmy():
    timestamps = pd.date_range("2000-01-01", periods=48, freq="30min")
    tmy = DataArray(
        range(len(timestamps)),
        coords={"time": timestamps},
        dims="time",
    )
    statistics = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: tmy,
        }
    }
    assert _resolve_tmy_frequency_display(
        timestamps=None,
        statistics_by_variable=statistics,
    ) == "30min"


def test_build_tmy_time_panel_includes_frequency():
    timestamps = pd.date_range("2014-01-01", periods=8760, freq="h")
    tmy = DataArray(
        range(len(timestamps)),
        coords={"time": timestamps},
        dims="time",
    )
    statistics = {
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: {
            TMY_COLUMN_NAME: tmy,
        }
    }
    panel = build_tmy_time_panel(
        start_time=None,
        end_time=None,
        timestamps=timestamps,
        irradiance_time_offset=0.0,
        rounding_places=2,
        statistics_by_variable=statistics,
    )
    console = Console(file=StringIO(), width=200)
    console.print(panel)
    rendered = console.file.getvalue()
    assert "Hourly" in rendered
