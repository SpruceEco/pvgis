"""Off-grid photovoltaic performance summary from an BatteryPower balance series."""

from pandas import DatetimeIndex

from pvgis import BatteryPower
from pvgis.algorithms.pvgis.battery.performance import (
    battery_annual_summary,
    battery_charge_histogram_summary,
    battery_monthly_summary,
    battery_performance_from_power,
)


def summarise_battery_performance(
    power: BatteryPower,
    timestamps: DatetimeIndex | None = None,
) -> dict:
    """Summarise the off-grid battery balance per year, per calendar month and per charge state.

    Parameters
    ----------
    power : BatteryPower
        Full-length balance series.
    timestamps : DatetimeIndex or None, optional
        Series timestamps for calendar-month tagging.

    Returns
    -------
    dict
        ``energy_capacity_wh``; ``annual`` (one value per column of
        :func:`battery_annual_summary`); ``monthly`` and ``charge_histogram``
        (one list per column of :func:`battery_monthly_summary` and
        :func:`battery_charge_histogram_summary`).
    """
    performance = battery_performance_from_power(power, timestamps=timestamps)
    return {
        "energy_capacity_wh": float(power.energy_capacity_wh),
        "annual": battery_annual_summary(performance).row(0, named=True),
        "monthly": battery_monthly_summary(performance).to_dict(as_series=False),
        "charge_histogram": battery_charge_histogram_summary(performance).to_dict(
            as_series=False
        ),
    }
