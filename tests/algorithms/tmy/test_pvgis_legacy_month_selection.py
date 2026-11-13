"""Tests for legacy PVGIS month combination and weighting schemes."""

import numpy as np
from xarray import DataArray

from pvgis.algorithms.tmy.pvgis_legacy.month_selection import (
    combine_pvgis_legacy_finkelstein_schafer_statistics,
    pvgis_rank_vector,
    select_typical_months_pvgis_legacy,
)
from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
)


def test_pvgis_rank_vector_orders_year_indices_by_fs():
    rank_slots = pvgis_rank_vector(np.array([3.0, 1.0, 2.0]))
    assert rank_slots.tolist() == [1, 2, 0]


def test_legacy_rank_sum_selects_the_closest_year():
    # 2012 is closest on both variables. Summing year indexes along the rank
    # line used to select 2011.
    years = [2010, 2011, 2012]
    month = 1
    fs_statistics = {
        PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: DataArray(
            [[2.0], [3.0], [1.0]],
            coords={"year": years, "month": [month]},
            dims=["year", "month"],
        ),
        PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: DataArray(
            [[3.0], [2.0], [1.0]],
            coords={"year": years, "month": [month]},
            dims=["year", "month"],
        ),
        PvgisLegacyMeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: DataArray(
            [[0.0], [0.0], [0.0]],
            coords={"year": years, "month": [month]},
            dims=["year", "month"],
        ),
    }
    # Humidity is tied, so its places follow the lowest year index first.
    # Temperature places: 2012=0, 2010=1, 2011=2. GHI places: 2012=0, 2011=1, 2010=2.
    # Humidity places: 2010=0, 2011=1, 2012=2.
    combined = combine_pvgis_legacy_finkelstein_schafer_statistics(
        fs_statistics,
        PvgisLegacyWeightingScheme.ISO,
    )
    selected = select_typical_months_pvgis_legacy(
        combined,
        weighting_scheme=PvgisLegacyWeightingScheme.ISO,
    )

    assert combined.sel(year=2010, month=month).values == 1 + 2 + 0
    assert combined.sel(year=2011, month=month).values == 2 + 1 + 1
    assert combined.sel(year=2012, month=month).values == 0 + 0 + 2
    assert int(selected.sel(month=month).values) == 2


def test_legacy_rank_vector_selects_minimum_rank_slot():
    years = [2010, 2011, 2012]
    month = 1
    fs_statistics = {
        PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: DataArray(
            [[2.0], [1.0], [3.0]],
            coords={"year": years, "month": [month]},
            dims=["year", "month"],
        ),
        PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: DataArray(
            [[5.0], [1.0], [4.0]],
            coords={"year": years, "month": [month]},
            dims=["year", "month"],
        ),
        PvgisLegacyMeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: DataArray(
            [[5.0], [5.0], [1.0]],
            coords={"year": years, "month": [month]},
            dims=["year", "month"],
        ),
    }

    legacy_combined = combine_pvgis_legacy_finkelstein_schafer_statistics(
        fs_statistics,
        PvgisLegacyWeightingScheme.ISO,
    )
    legacy_selected = select_typical_months_pvgis_legacy(
        legacy_combined,
        weighting_scheme=PvgisLegacyWeightingScheme.ISO,
    )

    # rankRad=[1,0,2], rankTemp=[1,2,0], rankRH=[2,0,1] -> rankSum=[4,2,3]
    assert legacy_combined.sel(year=2011, month=month).values == 2.0
    assert int(legacy_selected.sel(month=month).values) == 1


def test_pvgis_legacy_pv_applies_weighted_rank_slot_sum():
    years = [2010, 2011]
    month = 1
    fs_statistics = {
        PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT: DataArray(
            [[1.0], [2.0]],
            coords={"year": years, "month": [month]},
            dims=["year", "month"],
        ),
        PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: DataArray(
            [[2.0], [1.0]],
            coords={"year": years, "month": [month]},
            dims=["year", "month"],
        ),
        PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: DataArray(
            [[2.0], [1.0]],
            coords={"year": years, "month": [month]},
            dims=["year", "month"],
        ),
    }

    combined = combine_pvgis_legacy_finkelstein_schafer_statistics(
        fs_statistics,
        PvgisLegacyWeightingScheme.PV,
    )

    # rankRad=[0,1], rankTemp=[1,0], rankDiff=[1,0]
    # slot 0: 0.75*0 + 0.05*1 + 0.2*1 = 0.25
    # slot 1: 0.75*1 + 0.05*0 + 0.2*0 = 0.75
    assert combined.sel(year=2010, month=month).values == 0.25
    assert combined.sel(year=2011, month=month).values == 0.75
