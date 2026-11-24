"""Guardrails for horizontal-beam → direct-normal calculation."""

import numpy as np

from pvgis import SolarAltitude
from pvgis.algorithms.pvgis.direct.normal_from_horizontal import (
    calculate_direct_normal_from_horizontal_irradiance_series_pvgis,
)
from pvgis.api.irradiance.direct.horizontal_to_normal import (
    calculate_direct_horizontal_from_normal_irradiance,
    calculate_direct_normal_from_horizontal_irradiance,
)
from pvgis.api.irradiance.limits import (
    MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM,
    UPPER_PHYSICALLY_POSSIBLE_LIMIT,
)


def test_low_solar_altitude_does_not_inflate_direct_normal():
    mid_altitude = 0.5
    solar_altitude = np.array(
        [MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM * 0.5, mid_altitude, 1.0]
    )
    horizontal = np.array([50.0, 50.0, 400.0])

    direct_normal = calculate_direct_normal_from_horizontal_irradiance(
        horizontal,
        solar_altitude,
        clip_to_physically_possible_limits=True,
    )

    assert direct_normal[0] == 0.0
    np.testing.assert_allclose(direct_normal[1], 50.0 / np.sin(mid_altitude))
    assert float(np.nanmax(direct_normal)) <= UPPER_PHYSICALLY_POSSIBLE_LIMIT


def test_direct_normal_is_clipped_to_physical_limits():
    # Just above the altitude cutoff so conversion runs, but BHI / sin exceeds 2000.
    altitude = np.array([MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM + 1e-4])
    horizontal = np.array([100.0])

    direct_normal = calculate_direct_normal_from_horizontal_irradiance(
        horizontal,
        altitude,
        clip_to_physically_possible_limits=True,
    )

    assert float(direct_normal[0]) == float(UPPER_PHYSICALLY_POSSIBLE_LIMIT)


def test_horizontal_from_normal_round_trip():
    altitude = np.array([0.5, 1.0])
    horizontal = np.array([200.0, 400.0])
    direct_normal = calculate_direct_normal_from_horizontal_irradiance(
        horizontal,
        altitude,
        clip_to_physically_possible_limits=False,
    )
    recovered = calculate_direct_horizontal_from_normal_irradiance(
        direct_normal,
        altitude,
    )
    np.testing.assert_allclose(recovered, horizontal)


def test_pvgis_wrapper_uses_shared_calculation():
    mid_altitude = 0.5
    solar_altitude = SolarAltitude(
        value=np.array(
            [MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM * 0.5, mid_altitude, 1.0]
        ),
        unit="radians",
    )
    horizontal = np.array([50.0, 50.0, 400.0])

    direct_normal = calculate_direct_normal_from_horizontal_irradiance_series_pvgis(
        direct_horizontal_irradiance=horizontal,
        solar_altitude_series=solar_altitude,
        verbose=0,
        log=0,
    ).value

    assert direct_normal[0] == 0.0
    np.testing.assert_allclose(direct_normal[1], 50.0 / np.sin(mid_altitude))
    assert float(np.nanmax(direct_normal)) <= UPPER_PHYSICALLY_POSSIBLE_LIMIT


def test_pvgis_wrapper_clips_to_physical_limits():
    solar_altitude = SolarAltitude(
        value=np.array([MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM + 1e-4]),
        unit="radians",
    )
    horizontal = np.array([100.0])

    direct_normal = calculate_direct_normal_from_horizontal_irradiance_series_pvgis(
        direct_horizontal_irradiance=horizontal,
        solar_altitude_series=solar_altitude,
        verbose=0,
        log=0,
    ).value

    assert float(direct_normal[0]) == float(UPPER_PHYSICALLY_POSSIBLE_LIMIT)


def test_negative_horizontal_beam_is_treated_as_zero():
    altitude = np.array([0.5])
    direct_normal = calculate_direct_normal_from_horizontal_irradiance(
        np.array([-50.0]),
        altitude,
        clip_to_physically_possible_limits=False,
    )
    assert direct_normal[0] == 0.0


def test_pvgis_wrapper_requires_solar_altitude_series():
    try:
        calculate_direct_normal_from_horizontal_irradiance_series_pvgis(
            direct_horizontal_irradiance=np.array([50.0]),
            solar_altitude_series=None,  # type: ignore[arg-type]
            verbose=0,
            log=0,
        )
    except ValueError as error:
        assert "solar altitude series is required" in str(error)
    else:
        raise AssertionError("Expected ValueError for missing solar altitude")
