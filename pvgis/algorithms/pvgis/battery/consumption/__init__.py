"""Consumption profiles and hourly load expansion for off-grid solvers."""

from pvgis.algorithms.pvgis.battery.consumption.expand import (
    expand_consumption_to_hourly_wh,
    fractions_at_timestamps,
    hourly_consumption_matrix,
    shift_consumption_profile,
)
from pvgis.algorithms.pvgis.battery.consumption.hourly import (
    HOURLY_CONSUMPTION,
    HOURLY_CONSUMPTION_FRACTION,
    HOURLY_CONSUMPTION_HOUR,
    HOURLY_CONSUMPTION_PROFILE,
)
from pvgis.algorithms.pvgis.battery.consumption.read import (
    parse_consumption_values,
    read_consumption,
    read_consumption_csv,
    read_consumption_file,
    read_consumption_json,
)
from pvgis.algorithms.pvgis.battery.consumption.series import (
    Consumption,
    consumption_per_step,
    spread_daily_totals,
)
from pvgis.algorithms.pvgis.battery.consumption.consumption_profile import (
    ConsumptionProfile,
    consumption_profile_table,
    hourly_fraction_by_local_hour,
    require_consumption_profile_keys,
)

CONSUMPTION_PROFILES: dict[str, ConsumptionProfile] = {
    HOURLY_CONSUMPTION_PROFILE["id"]: HOURLY_CONSUMPTION_PROFILE,
}


def get_consumption_profile(profile_id: str) -> ConsumptionProfile:
    """Look up a registered consumption profile by id.

    Parameters
    ----------
    profile_id : str
        Identifier such as ``\"hourly-default\"``.

    Returns
    -------
    dict
        Profile mapping with ``id``, ``resolution``, ``hour``, ``fraction``.

    Raises
    ------
    KeyError
        If ``profile_id`` is not registered.
    """
    try:
        profile = CONSUMPTION_PROFILES[profile_id]
    except KeyError as error:
        known = ", ".join(sorted(CONSUMPTION_PROFILES))
        raise KeyError(
            f"Unknown consumption profile {profile_id!r}. Known: {known}."
        ) from error
    require_consumption_profile_keys(profile)
    return profile


__all__ = [
    "CONSUMPTION_PROFILES",
    "Consumption",
    "ConsumptionProfile",
    "HOURLY_CONSUMPTION",
    "HOURLY_CONSUMPTION_FRACTION",
    "HOURLY_CONSUMPTION_HOUR",
    "HOURLY_CONSUMPTION_PROFILE",
    "consumption_per_step",
    "consumption_profile_table",
    "expand_consumption_to_hourly_wh",
    "fractions_at_timestamps",
    "get_consumption_profile",
    "hourly_consumption_matrix",
    "hourly_fraction_by_local_hour",
    "parse_consumption_values",
    "read_consumption",
    "read_consumption_csv",
    "read_consumption_file",
    "read_consumption_json",
    "require_consumption_profile_keys",
    "shift_consumption_profile",
    "spread_daily_totals",
]
