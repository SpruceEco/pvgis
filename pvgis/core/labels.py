"""
Human-readable labels for snake_case API and component keys.

PVGIS uses REST-friendly snake_case identifiers everywhere in JSON, component
dictionaries, and Python code (``*_COLUMN_NAME``, statistics keys, etc.).

CSV exports and plain-text tables call :func:`column_display_name` to derive
titles at runtime. CLI tables additionally prepend symbols via
``pvgis.cli.formatting.get_symbolized_column_name``.

Do not add parallel ``*_DISPLAY_NAME`` constants unless a key truly cannot be
labelled by :func:`column_display_name` — register those in
:data:`COLUMN_DISPLAY_NAME_OVERRIDES` instead.
"""

from __future__ import annotations
import re

# Particles kept lowercase when they are not the first word of a label.
_DISPLAY_NAME_PARTICLES = frozenset(
    {"for", "of", "and", "per", "to", "in", "on", "at", "without"}
)
_INDIVIDUAL_SURFACE_COMPONENT_KEY = re.compile(r"^surface_\d+$")
_INDIVIDUAL_SURFACE_SERIES_KEY = re.compile(r"^surface_(\d+)_(.+)$")

# Labels that cannot be inferred from snake_case (abbreviations, symbols, etc.).
# Off-grid keys match STATE_OF_CHARGE_COLUMN_NAME / CONSUMPTION_COLUMN_NAME / …
# in pvgis.constants (string literals here avoid a circular import).
COLUMN_DISPLAY_NAME_OVERRIDES: dict[str, str] = {
    "above_horizon": "Above horizon",
    "active": "Active",
    "air_mass": "Air mass",
    "behind_horizon": "Behind horizon",
    "below_horizon": "Below horizon",
    "consumption_wh": "Consumption",
    "day_of_year": "Day of year",
    "distance_correction": "Distance correction",
    "efficiency_factor": "Efficiency factor",
    "energy_capacity_wh": "Energy capacity",
    "energy_lost_wh": "Surplus dumped",
    "energy_missing_wh": "Energy missing",
    "energy_used_wh": "Energy kept",
    "in_shade": "In shade",
    "incidence_algorithm": "Incidence algorithm",
    "irradiance_data_source": "Irradiance data source",
    "ln_irradiance": "ln(Irradiance )",
    "low_angle": "Low angle",
    "mean_spectral_effect": "Mean Spectral effect",
    "na": "NA",
    "of_horizon": "of horizon",
    "power_model": "Power model",
    "power_without_loss": "Power without Loss",
    "produced_wh": "Produced",
    "radiation_model": "Radiation model",
    "rear_spectral_factor": "Rear Spectral factor",
    "refracted_alt": "Refracted alt.",
    "shading_state": "Shading state",
    "shading_states": "Shading states",
    "solar_constant": "Solar constant",
    "spectral_factor": "Spectral factor",
    "spectral_factor_model": "Spectral factor model",
    "state_of_charge_wh": "State of charge",
    "sun_horizon_position": "Sun-Horizon Position",
    "sun_horizon_positions": "Sun-Horizon Positions",
    "term_n": "term N",
    "title": "Title",
    "total_spectral_effect": "Total Spectral effect",
    "unit_for_energy": "Unit for Energy",
    "unit_for_power": "Unit for Power",
    "unit_for_global": "Unit for Global",
    "unit_for_mean_effect": "Unit for Mean Effect",
    "unit_for_mean_energy": "Unit for Mean Energy",
    "unit_for_mean_power": "Unit for Mean Power",
    "unit_for_mean_global": "Unit for Global",
    "unit_for_mean_spectral_effect": "Unit for Mean Spectral effect",
    "unit_for_rear_mean_power": "Unit for Rear Mean Power",
    "unit_for_total_effect": "Unit for Total Effect",
    "unit_for_total_effect_power": "Unit for Total Effect Power",
    "unit_for_total_spectral_effect": "Unit for Total Spectral effect",
}

# Runtime overrides for dynamically built statistic keys (group-by labels).
_STATISTIC_DISPLAY_NAME_OVERRIDES: dict[str, str] = {}


def parse_individual_surface_series_key(key: str) -> tuple[int, str] | None:
    """Split ``surface_{n}_{quantity}`` into the surface index and quantity."""
    match = _INDIVIDUAL_SURFACE_SERIES_KEY.match(key)
    if match is None:
        return None
    return int(match.group(1)), match.group(2)


def column_display_name(key: str) -> str:
    """Convert a snake_case API/component key to a human-readable title."""
    if key in COLUMN_DISPLAY_NAME_OVERRIDES:
        return COLUMN_DISPLAY_NAME_OVERRIDES[key]
    if key in _STATISTIC_DISPLAY_NAME_OVERRIDES:
        return _STATISTIC_DISPLAY_NAME_OVERRIDES[key]

    parsed_surface_series = parse_individual_surface_series_key(key)
    if parsed_surface_series is not None:
        index, quantity = parsed_surface_series
        return f"Surface {index} {column_display_name(quantity)}"

    words = key.split("_")
    parts: list[str] = []
    for index, word in enumerate(words):
        if not word:
            continue
        if index > 0 and word in _DISPLAY_NAME_PARTICLES:
            parts.append(word)
        else:
            parts.append(word.capitalize())
    return " ".join(parts)


def register_display_name_override(key: str, display_name: str) -> str:
    """Register a display label for a dynamic key (e.g. grouped statistics)."""
    _STATISTIC_DISPLAY_NAME_OVERRIDES[key] = display_name
    return key


def get_display_statistic_name(stat_name: str) -> str:
    """Return the human-readable title for a statistics dict key."""
    return column_display_name(stat_name)


def is_individual_surface_component(component: str) -> bool:
    """Return True for per-surface component keys."""
    return bool(_INDIVIDUAL_SURFACE_COMPONENT_KEY.match(component))
