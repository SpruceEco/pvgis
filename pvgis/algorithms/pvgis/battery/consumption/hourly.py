"""Built-in hourly (within-day) consumption fractions in local civil time."""

from pvgis.algorithms.pvgis.battery.consumption.consumption_profile import (
    consumption_profile_table,
)

# Local civil hours 0–23; fractions are of that day's total consumption.
HOURLY_CONSUMPTION_HOUR = list(range(24))

# NOTE: The PVGIS hourly consumption profile.
HOURLY_CONSUMPTION_FRACTION = [
    0.0505,
    0.0350,
    0.0270,
    0.0250,
    0.0245,
    0.0265,
    0.0345,
    0.0295,
    0.0230,
    0.0180,
    0.0180,
    0.0205,
    0.0265,
    0.0350,
    0.0415,
    0.0505,
    0.0455,
    0.0340,
    0.0250,
    0.0300,
    0.0650,
    0.1095,
    0.1175,
    0.0880,
]

HOURLY_CONSUMPTION_PROFILE = {
    "id": "hourly-default",
    "resolution": "hourly",
    "hour": HOURLY_CONSUMPTION_HOUR,
    "fraction": HOURLY_CONSUMPTION_FRACTION,
}

HOURLY_CONSUMPTION = consumption_profile_table(HOURLY_CONSUMPTION_PROFILE)
