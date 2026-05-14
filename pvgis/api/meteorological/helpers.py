from pvgis.algorithms.degree_days.models import (
    TemperatureUnit,
)


def normalize_unit(unit: TemperatureUnit | str | None) -> str:
    """Return "C", "F", or "K". Handles enum or string from CLI."""
    if unit is None:
        return "C"
    if hasattr(unit, "value"):
        raw = unit.value
    else:
        raw = unit
    u = str(raw).strip().upper()
    if u not in ("C", "F", "K"):
        return "C"
    return u
