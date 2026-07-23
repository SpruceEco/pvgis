from __future__ import annotations

import numpy
from pandas import DatetimeIndex, Series

from pvgis.api.datetime.frequency import (
    resolve_timestep_hours_from_timestamps,
    timestep_hours_per_sample,
)

HOURLY_INTEGRATION_PERIOD_HOURS = 1.0


def resolve_timestep_hours(timestamps: DatetimeIndex) -> float:
    """Return the modal timestep duration in hours."""
    return resolve_timestep_hours_from_timestamps(timestamps)


def flux_timestep_hours_per_sample(
    timestamps: DatetimeIndex,
    dictionary: dict | None = None,
) -> numpy.ndarray:
    """Return the integration interval in hours for each flux sample."""
    return timestep_hours_per_sample(timestamps, dictionary)


def flux_irradiation_increment_wh_per_m2(
    series: numpy.ndarray,
    timestamps: DatetimeIndex,
    dictionary: dict | None = None,
) -> numpy.ndarray:
    """Return Wh/m² contributed by each W/m² flux sample over its timestep."""
    series = numpy.asarray(series, dtype=float)
    if series.size == 0:
        return numpy.array([])

    if len(timestamps) != len(series):
        msg = (
            f"Series length ({series.size}) does not match timestamps "
            f"({len(timestamps)})."
        )
        raise ValueError(msg)

    timestep_hours = flux_timestep_hours_per_sample(timestamps, dictionary)
    return series * timestep_hours


def integrate_flux_to_irradiation_wh_per_m2(
    series: numpy.ndarray,
    timestamps: DatetimeIndex,
    dictionary: dict | None = None,
) -> float:
    """Integrate W/m² flux to irradiation (Wh/m²).

    Each sample is treated as a constant flux (W/m²) over the interval until the
    next timestamp. Hourly SARAH-3 data use a 1 h interval; minutely clear-sky
  data use 1 min; monthly data use the span between month stamps, and so on.
    """
    return float(
        numpy.nansum(
            flux_irradiation_increment_wh_per_m2(series, timestamps, dictionary)
        )
    )


def integrate_effective_irradiance_to_energy_wh(
    series: numpy.ndarray,
    timestamps: DatetimeIndex,
    peak_power_kwp: float,
    dictionary: dict | None = None,
) -> float:
    """Convert effective irradiance (W/m²) to energy (Wh) for *peak_power_kwp* (kWp)."""
    series = numpy.asarray(series, dtype=float)
    peak_power_kwp = float(peak_power_kwp)

    if series.size == 0:
        return 0.0

    return (
        integrate_flux_to_irradiation_wh_per_m2(series, timestamps, dictionary)
        * peak_power_kwp
    )


def effective_irradiance_to_energy_wh_per_timestep(
    series: numpy.ndarray,
    timestamps: DatetimeIndex,
    peak_power_kwp: float,
    dictionary: dict | None = None,
) -> numpy.ndarray:
    """Return per-timestep energy increments in Wh on the native time grid."""
    peak_power_kwp = float(peak_power_kwp)
    return (
        flux_irradiation_increment_wh_per_m2(series, timestamps, dictionary)
        * peak_power_kwp
    )


def count_aggregation_periods(timestamps: DatetimeIndex, frequency: str) -> int:
    """Count resampling periods used for mean energy values."""
    if frequency == "Single" or timestamps is None or len(timestamps) <= 1:
        return 1

    placeholder = Series(numpy.zeros(len(timestamps)), index=timestamps)
    return max(1, len(placeholder.resample(frequency).sum()))
