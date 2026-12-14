"""Photovoltaic-battery performance summary from a BatteryPower balance series."""

from pandas import DatetimeIndex

from pvgis import BatteryPower
from pvgis.algorithms.pvgis.battery.performance import (
    battery_annual_summary,
    battery_charge_histogram_summary,
    battery_monthly_summary,
    battery_performance_from_power,
)
from pvgis.api.performance.helpers import value_unit
from pvgis.constants import ENERGY_UNIT, ENERGY_UNIT_PER_DAY


def summarise_battery_performance(
    power: BatteryPower,
    timestamps: DatetimeIndex | None = None,
) -> dict:
    """Summarise the battery balance per year, per calendar month and per charge state.

    Energy quantities use generic keys (no ``_wh`` suffix) and ``{value, unit}``
    pairs. Magnitudes are passed through :func:`~pvgis.api.performance.helpers.kilofy_unit`
    so large Wh totals become kWh (and Wh/day → kWh/day).

    Parameters
    ----------
    power : BatteryPower
        Full-length balance series.
    timestamps : DatetimeIndex or None, optional
        Series timestamps for calendar-month tagging.

    Returns
    -------
    dict
        ``energy_capacity``; ``annual``; ``monthly``; ``charge_histogram``.
        Photovoltaic production totals live under ``photovoltaic_performance.energy``;
        only per-day production averages are kept in the battery block.
    """
    performance = battery_performance_from_power(power, timestamps=timestamps)
    annual_raw = battery_annual_summary(performance).row(0, named=True)
    monthly_raw = battery_monthly_summary(performance).to_dict(as_series=False)
    histogram_raw = battery_charge_histogram_summary(performance).to_dict(
        as_series=False
    )

    annual = {
        "days": int(annual_raw["days"]),
        "days_full": int(annual_raw["days_full"]),
        "days_empty": int(annual_raw["days_empty"]),
        "energy_used": value_unit(annual_raw["energy_used_wh"], ENERGY_UNIT),
        "energy_surplus": value_unit(annual_raw["energy_surplus_wh"], ENERGY_UNIT),
        "energy_deficit": value_unit(annual_raw["energy_deficit_wh"], ENERGY_UNIT),
        "days_full_percentage": float(annual_raw["days_full_percentage"]),
        "days_empty_percentage": float(annual_raw["days_empty_percentage"]),
        "energy_surplus_per_full_day": value_unit(
            annual_raw["energy_surplus_wh_per_full_day"], ENERGY_UNIT_PER_DAY
        ),
        "energy_deficit_per_empty_day": value_unit(
            annual_raw["energy_deficit_wh_per_empty_day"], ENERGY_UNIT_PER_DAY
        ),
        "energy_used_per_day": value_unit(
            annual_raw["energy_used_wh_per_day"], ENERGY_UNIT_PER_DAY
        ),
        "energy_produced_per_day": value_unit(
            annual_raw["energy_produced_wh_per_day"], ENERGY_UNIT_PER_DAY
        ),
        "energy_surplus_percentage_of_production": float(
            annual_raw["energy_surplus_percentage_of_production"]
        ),
    }
    monthly = {
        "month": monthly_raw["month"],
        "days": monthly_raw["days"],
        "days_full": monthly_raw["days_full"],
        "days_empty": monthly_raw["days_empty"],
        "energy_used": value_unit(monthly_raw["energy_used_wh"], ENERGY_UNIT),
        "energy_surplus": value_unit(monthly_raw["energy_surplus_wh"], ENERGY_UNIT),
        "days_full_percentage": monthly_raw["days_full_percentage"],
        "days_empty_percentage": monthly_raw["days_empty_percentage"],
        "energy_produced_per_day": value_unit(
            monthly_raw["energy_produced_wh_per_day"], ENERGY_UNIT_PER_DAY
        ),
        "energy_used_per_day": value_unit(
            monthly_raw["energy_used_wh_per_day"], ENERGY_UNIT_PER_DAY
        ),
        "energy_surplus_per_day": value_unit(
            monthly_raw["energy_surplus_wh_per_day"], ENERGY_UNIT_PER_DAY
        ),
    }
    return {
        "energy_capacity": value_unit(float(power.energy_capacity_wh), ENERGY_UNIT),
        "annual": annual,
        "monthly": monthly,
        "charge_histogram": {
            "state_of_charge_lower_percentage": histogram_raw[
                "state_of_charge_lower_percentage"
            ],
            "state_of_charge_upper_percentage": histogram_raw[
                "state_of_charge_upper_percentage"
            ],
            "hours": value_unit(histogram_raw["hours"], "h"),
        },
    }
