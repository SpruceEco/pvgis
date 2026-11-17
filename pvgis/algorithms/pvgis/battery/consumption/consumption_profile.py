"""Consumption profile helpers for off-grid load shapes.

Each profile is a plain dict with keys:

- ``id`` (str)
- ``resolution`` (str): ``\"hourly\"``, and later ``\"daily\"``, ``\"monthly\"``, …
- ``fraction`` (sequence of non-negative weights for one period)
- for ``resolution=\"hourly\"``: ``hour`` (local civil hours matching ``fraction``)

Built-in profiles are registered as :data:`CONSUMPTION_PROFILES` in the
package ``__init__``. Hourly profiles are defined in **local civil time**;
align them to a series with :func:`fractions_at_timestamps`.
"""

from __future__ import annotations

from typing import Mapping

import numpy as np
import polars as pl

ConsumptionProfile = Mapping[str, object]


def require_consumption_profile_keys(profile: ConsumptionProfile) -> None:
    """Raise ``KeyError`` if a profile dict is missing required keys.

    Parameters
    ----------
    profile : Mapping
        Profile dict. Always requires ``id``, ``resolution``, and
        ``fraction``; hourly profiles also require ``hour``.

    Raises
    ------
    KeyError
        If any required key is absent.
    """
    required = ["id", "resolution", "fraction"]
    if str(profile.get("resolution")) == "hourly":
        required.append("hour")
    missing = [key for key in required if key not in profile]
    if missing:
        raise KeyError(
            "Consumption profile is missing keys: " + ", ".join(missing)
        )


def consumption_profile_table(profile: ConsumptionProfile) -> pl.DataFrame:
    """Return a long-form Polars table for one consumption profile.

    Parameters
    ----------
    profile : Mapping
        Profile dict with ``resolution``, ``fraction``, and (for hourly)
        ``hour`` in local civil time.

    Returns
    -------
    polars.DataFrame
        For ``resolution=\"hourly\"``: columns ``hour``, ``fraction``.
    """
    require_consumption_profile_keys(profile)
    fraction = np.asarray(profile["fraction"], dtype=float).reshape(-1)
    resolution = str(profile["resolution"])
    if resolution == "hourly":
        hour = np.asarray(profile["hour"], dtype=int).reshape(-1)
        if hour.size != fraction.size:
            raise ValueError(
                "Hourly consumption profile hour and fraction lengths differ."
            )
        return pl.DataFrame({"hour": hour, "fraction": fraction})
    raise ValueError(
        f"Unsupported consumption profile resolution {resolution!r}."
    )


def hourly_fraction_by_local_hour(profile: ConsumptionProfile) -> np.ndarray:
    """Return a length-24 array of fractions indexed by local hour 0–23.

    Parameters
    ----------
    profile : Mapping
        Hourly profile with ``hour`` and ``fraction``.

    Returns
    -------
    ndarray
        ``fraction_by_hour[h]`` for local hour ``h``; missing hours are 0.
    """
    table = consumption_profile_table(profile)
    fraction_by_hour = np.zeros(24, dtype=float)
    hours = table.get_column("hour").to_numpy()
    fractions = table.get_column("fraction").to_numpy()
    if np.any(hours < 0) or np.any(hours > 23):
        raise ValueError("Hourly profile hours must be in 0–23.")
    fraction_by_hour[hours] = fractions
    return fraction_by_hour
