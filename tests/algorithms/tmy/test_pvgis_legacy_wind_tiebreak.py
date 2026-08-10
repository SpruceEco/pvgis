"""Tests for legacy PVGIS wind tiebreak behaviour."""

import numpy as np
from xarray import DataArray

from pvgis.algorithms.tmy.pvgis_legacy.month_selection import (
    _legacy_top_rank_slots,
    _legacy_wind_tiebreak_slot,
    select_typical_months_pvgis_legacy,
)
from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme


def test_top_rank_slots_returns_lowest_slots_in_order():
    slots = _legacy_top_rank_slots(np.array([12.0, 15.0, 16.0, 40.0]), top_n=3)
    assert slots == [0, 1, 2]


def test_wind_tiebreak_uses_slot_index_not_monthly_wind():
    monthly_wind = np.arange(24, dtype=float)
    chosen = _legacy_wind_tiebreak_slot(
        [0, 1, 2],
        monthly_wind=monthly_wind,
        long_term_wind=12.5,
    )
    assert chosen == 2


def test_select_typical_months_pvgis_legacy_applies_wind_among_top_slots():
    years = [2005, 2006, 2007]
    month = 4
    combined = DataArray(
        [[12.0], [15.0], [16.0]],
        coords={"year": years, "month": [month]},
        dims=["year", "month"],
    )
    yearly_monthly_wind = DataArray(
        np.array(
            [
                [0.79, 0.82, 0.95, 0.7, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                [0.0, 0.0, 0.0, 0.8, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                [0.0, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            ]
        ),
        coords={"year": years, "month": np.arange(1, 13)},
        dims=["year", "month"],
    )
    long_term_monthly_wind = DataArray(
        [0.0, 0.0, 0.0, 0.8],
        coords={"month": [1, 2, 3, 4]},
        dims=["month"],
    )

    selected = select_typical_months_pvgis_legacy(
        combined,
        weighting_scheme=PvgisLegacyWeightingScheme.ISO,
        yearly_monthly_wind=yearly_monthly_wind,
        long_term_monthly_wind=long_term_monthly_wind,
    )

    assert int(selected.sel(month=month).values) == 0
