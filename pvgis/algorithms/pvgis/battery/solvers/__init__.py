"""Battery SOC solvers (legacy C ``-t 0``, ``-t 1``, ``-t 2``)."""

from pvgis.algorithms.pvgis.battery.solvers.balance import simulate_battery_balance
from pvgis.algorithms.pvgis.battery.solvers.coupled_iv import (
    simulate_battery_coupled_iv,
)
from pvgis.algorithms.pvgis.battery.solvers.maximum_power_point import (
    simulate_battery_maximum_power_point,
)

__all__ = [
    "simulate_battery_balance",
    "simulate_battery_coupled_iv",
    "simulate_battery_maximum_power_point",
]
