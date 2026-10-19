"""Tests for legacy PVGIS radiation daily statistics."""

import numpy as np
import pandas as pd
from xarray import DataArray

from pvgis.algorithms.tmy.pvgis_legacy.daily_statistics import (
    calculate_pvgis_legacy_daily_beam_coefficient,
    calculate_pvgis_legacy_daily_diff_coefficient,
)


def _hourly_irradiance_pair(
    *,
    ghi_values: list[float],
    dhi_values: list[float],
    start: str = "2010-01-01",
) -> tuple[DataArray, DataArray]:
    timestamps = pd.date_range(start, periods=len(ghi_values), freq="h")
    ghi = DataArray(ghi_values, coords={"time": timestamps}, dims=["time"], name="ghi")
    dhi = DataArray(dhi_values, coords={"time": timestamps}, dims=["time"], name="dhi")
    return ghi, dhi


def test_legacy_beam_coefficient_uses_dhi_not_horizontal_beam_directly():
    # One sunlit day: beam=80, dhi=20 -> ghi=100; one night day: all zeros.
    ghi_values = [100.0] * 24 + [0.0] * 24
    dhi_values = [20.0] * 24 + [0.0] * 24
    ghi, dhi = _hourly_irradiance_pair(ghi_values=ghi_values, dhi_values=dhi_values)

    beam_coefficient = calculate_pvgis_legacy_daily_beam_coefficient(ghi, dhi)

    assert beam_coefficient.iloc[0] == 100.0
    assert beam_coefficient.iloc[1] == 0.0


def test_legacy_diff_coefficient_uses_dhi():
    ghi_values = [100.0] * 24 + [0.0] * 24
    dhi_values = [20.0] * 24 + [0.0] * 24
    ghi, dhi = _hourly_irradiance_pair(ghi_values=ghi_values, dhi_values=dhi_values)

    diff_coefficient = calculate_pvgis_legacy_daily_diff_coefficient(ghi, dhi)

    assert diff_coefficient.iloc[0] == 20.0
    assert diff_coefficient.iloc[1] == 0.0
