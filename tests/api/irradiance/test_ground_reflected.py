"""Regression checks for ground reflection without angular losses."""

import numpy as np
import pytest
from pandas import date_range

from pvgis.api.irradiance.ground_reflected import (
    calculate_ground_reflected_inclined_irradiance_series,
)


@pytest.mark.parametrize("tilt", [0.0, 35.0, 90.0, 180.0])
def test_ground_reflection_without_angular_losses(tilt):
    ghi = np.array([0.0, 400.0, 800.0])
    result = calculate_ground_reflected_inclined_irradiance_series(
        longitude=0.0,
        latitude=np.radians(45.0),
        elevation=100.0,
        surface_tilt=np.radians(tilt),
        timestamps=date_range("2023-06-21 11:00", periods=3, freq="h", tz="UTC"),
        global_horizontal_irradiance=ghi,
        albedo=0.2,
        apply_reflectivity_factor=False,
    )
    np.testing.assert_allclose(
        result.value, ghi * 0.2 * (1 - np.cos(np.radians(tilt))) / 2
    )
    np.testing.assert_array_equal(ghi, [0.0, 400.0, 800.0])
