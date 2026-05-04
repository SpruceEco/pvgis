"""Models for degree days calculations."""

from __future__ import annotations

from enum import StrEnum


class DegreeDaysMode(StrEnum):
    HEATING = "heating"
    COOLING = "cooling"
    ALL = "all"


class PeriodForDegreeDays(StrEnum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    YEARLY = "yearly"


class TemperatureUnit(StrEnum):
    CELSIUS = "C"
    FAHRENHEIT = "F"
    KELVIN = "K"


class TemperatureUnitWithSymbol(StrEnum):
    CELSIUS = "°C"
    FAHRENHEIT = "°F"
    KELVIN = "Kelvin"

    def to_temperature_unit(self) -> TemperatureUnit:
        """Convert to the simple unit enum used by the API."""
        return TemperatureUnit[self.name]
