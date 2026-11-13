"""Tests for legacy PVGIS wind tiebreak behaviour."""

import numpy as np
from xarray import DataArray

from pvgis.algorithms.tmy.pvgis_legacy.month_selection import (
    _legacy_top_rank_slots,
    _legacy_wind_tiebreak_year,
    select_typical_months_pvgis_legacy,
)
from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme


def test_top_rank_slots_returns_lowest_slots_in_order():
    slots = _legacy_top_rank_slots(np.array([12.0, 15.0, 16.0, 40.0]), top_n=3)
    assert slots == [0, 1, 2]


def test_wind_tiebreak_reads_the_candidate_year_for_that_month():
    # June is month index 5. The flat layout stores it at year_index * 12 + 5.
    monthly_wind = np.zeros(36, dtype=float)
    monthly_wind[0 * 12 + 5] = 2.0
    monthly_wind[1 * 12 + 5] = 7.0
    monthly_wind[2 * 12 + 5] = 4.5
    chosen = _legacy_wind_tiebreak_year(
        [0, 1, 2],
        month_index=5,
        monthly_wind=monthly_wind,
        long_term_wind=4.5,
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

    # April winds are 0.7, 0.8 and 0.9. The long-term April wind is 0.8.
    assert int(selected.sel(month=month).values) == 1
