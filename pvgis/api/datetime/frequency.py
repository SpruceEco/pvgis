from __future__ import annotations

import numpy
from pandas import DatetimeIndex, Series, Timedelta, infer_freq as pandas_infer_freq, to_timedelta
from pandas.tseries.frequencies import to_offset

from pvgis.constants import FREQUENCY_COLUMN_NAME
from pvgis.log import logger

TIME_GROUPING_LABELS = {
    "YE": "Yearly",
    "Y": "Yearly",
    "A": "Yearly",
    "YS": "Yearly",
    "S": "Seasonal",
    "QE": "Quarterly",
    "Q": "Quarterly",
    "ME": "Monthly",
    "M": "Monthly",
    "MS": "Monthly",
    "W": "Weekly",
    "D": "Daily",
    "3h": "3-Hourly",
    "3H": "3-Hourly",
    "h": "Hourly",
    "H": "Hourly",
    "min": "Minutely",
    "T": "Minutely",
    "s": "Secondly",
    "S": "Secondly",
    "8min": "8-Minutely",
    "Single": "Single timestamp",
}

_TIMEDELTA_TO_FREQUENCY = {
    Timedelta(seconds=1): "s",
    Timedelta(minutes=1): "min",
    Timedelta(hours=1): "h",
    Timedelta(hours=3): "3h",
    Timedelta(days=1): "D",
    Timedelta(weeks=1): "W",
}

# Pandas 2.2+ rejects legacy uppercase intraday aliases (H, 3H, T, …).
_LEGACY_PANDAS_FREQUENCY_ALIASES = {
    "H": "h",
    "3H": "3h",
    "T": "min",
}

_NANOSECONDS_PER_HOUR = 3_600_000_000_000
_SECONDS_PER_HOUR = 3600.0


def timestamp_interval_hours(timestamps: DatetimeIndex) -> numpy.ndarray:
    """Return the interval in hours between consecutive timestamps."""
    if timestamps is None or len(timestamps) < 2:
        return numpy.array([], dtype=float)

    deltas_seconds = (
        timestamps.to_series()
        .diff()
        .iloc[1:]
        .dt.total_seconds()
        .to_numpy(dtype=float)
    )
    return deltas_seconds / _SECONDS_PER_HOUR


def timestep_hours_per_sample(
    timestamps: DatetimeIndex,
    dictionary: dict | None = None,
) -> numpy.ndarray:
    """Return the integration interval in hours for each flux sample."""
    if timestamps is None or len(timestamps) == 0:
        return numpy.array([])

    if len(timestamps) == 1:
        return numpy.array([resolve_native_timestep_hours(timestamps, dictionary)])

    deltas_hours = timestamp_interval_hours(timestamps)
    return numpy.append(deltas_hours, deltas_hours[-1])


def frequency_label(frequency: str | None) -> str:
    """Return a human-readable label for a pandas/xarray frequency code."""
    if frequency is None:
        return "-"
    if frequency == "Single":
        return TIME_GROUPING_LABELS["Single"]
    return TIME_GROUPING_LABELS.get(str(frequency), str(frequency))


def normalize_frequency_code(frequency: str | Timedelta | numpy.timedelta64) -> str | None:
    if frequency is None:
        return None

    if isinstance(frequency, (Timedelta, numpy.timedelta64)):
        td = to_timedelta(frequency)
        if td in _TIMEDELTA_TO_FREQUENCY:
            return _TIMEDELTA_TO_FREQUENCY[td]
        try:
            return to_offset(td).freqstr
        except (ValueError, TypeError):
            return str(td)

    code = str(frequency).strip()
    if not code:
        return None
    return _LEGACY_PANDAS_FREQUENCY_ALIASES.get(code, code)


def pandas_resample_frequency(frequency: str) -> str:
    """Return a pandas ``resample``-compatible frequency alias."""
    if frequency == "Single":
        return frequency
    normalized = normalize_frequency_code(frequency)
    return normalized if normalized is not None else frequency


def frequency_to_timestep_hours(frequency: str | None) -> float | None:
    """Return the duration of one native sample in hours for a frequency code."""
    if frequency is None or frequency == "Single":
        return None
    try:
        return to_offset(frequency).nanos / 3.6e12
    except (ValueError, TypeError):
        return None


def resolve_timestep_hours_from_timestamps(timestamps: DatetimeIndex) -> float:
    """Return the modal timestep duration in hours."""
    if timestamps is None or len(timestamps) < 2:
        return 1.0

    deltas_hours = timestamp_interval_hours(timestamps)
    if len(deltas_hours) == 0:
        return 1.0

    unique, counts = numpy.unique(deltas_hours, return_counts=True)
    return float(unique[numpy.argmax(counts)])


def _frequency_from_timedelta(delta: numpy.timedelta64 | Timedelta) -> tuple[str, str] | None:
    td = to_timedelta(delta)
    code = normalize_frequency_code(td)
    if code is None:
        return None
    return code, f"Regular intervals of {td}"


def infer_frequency_from_timestamps(timestamps: DatetimeIndex) -> tuple[str | None, str]:
    """Infer the native timestep from regular timestamp intervals."""
    if len(timestamps) == 1:
        return "Single", TIME_GROUPING_LABELS["Single"]

    if timestamps.freqstr:
        code = normalize_frequency_code(timestamps.freqstr)
        logger.debug(
            f"Regular intervals detected: {timestamps.freqstr}",
            alt=f"[bold]Regular intervals detected:[/bold] {timestamps.freqstr}",
        )
        return code, frequency_label(code)

    try:
        time_deltas = numpy.diff(timestamps).astype("timedelta64[ns]")
        unique_deltas, counts = numpy.unique(time_deltas, return_counts=True)
        modal_delta = unique_deltas[numpy.argmax(counts)]
        logger.debug(
            f"Inferred frequency of timestamps: {modal_delta}",
            alt=f"[bold]Inferred frequency of timestamps:[/bold] {modal_delta}",
        )

        total_duration = numpy.timedelta64((timestamps[-1] - timestamps[0]).value, "ns")
        intervals = total_duration / modal_delta
        if numpy.isclose(len(timestamps) - 1, intervals, atol=1e-8):
            resolved = _frequency_from_timedelta(modal_delta)
            if resolved is not None:
                return resolved

    except Exception as error:
        logger.error(f"Error in regular frequency determination: {error}")
        return None, "Error in determining regular frequency"

    return None, "-"


def resolve_frequency_from_data(
    timestamps: DatetimeIndex | None,
    dictionary: dict | None = None,
) -> tuple[str | None, str]:
    """Resolve the native series timestep from metadata and timestamps.

  When external data (e.g. SARAH-3) are used, the data timestep applies and the
  CLI ``--frequency`` option does not override it.
    """
    if dictionary:
        metadata_frequency = dictionary.get(FREQUENCY_COLUMN_NAME)
        if metadata_frequency:
            code = normalize_frequency_code(metadata_frequency)
            return code, frequency_label(code)

    if timestamps is None or len(timestamps) == 0:
        return None, "-"

    if len(timestamps) == 1:
        return "Single", TIME_GROUPING_LABELS["Single"]

    if timestamps.freqstr:
        code = normalize_frequency_code(timestamps.freqstr)
        return code, frequency_label(code)

    try:
        inferred = pandas_infer_freq(timestamps)
        if inferred:
            code = normalize_frequency_code(inferred)
            logger.debug(
                f"Pandas inferred frequency: {inferred}",
                alt=f"[bold]Pandas inferred frequency:[/bold] {inferred}",
            )
            return code, frequency_label(code)
    except ValueError:
        pass

    inferred_freq = getattr(timestamps, "inferred_freq", None)
    if inferred_freq:
        code = normalize_frequency_code(inferred_freq)
        return code, frequency_label(code)

    try:
        from xarray import infer_freq as xarray_infer_freq

        xarray_frequency = xarray_infer_freq(timestamps)
        if xarray_frequency:
            code = normalize_frequency_code(xarray_frequency)
            logger.debug(
                f"xarray inferred frequency: {xarray_frequency}",
                alt=f"[bold]xarray inferred frequency:[/bold] {xarray_frequency}",
            )
            return code, frequency_label(code)
    except (ValueError, TypeError):
        pass

    return infer_frequency_from_timestamps(timestamps)


def resolve_native_timestep_hours(
    timestamps: DatetimeIndex,
    dictionary: dict | None = None,
) -> float:
    """Return the native sample period in hours for flux-to-energy conversion."""
    frequency, _ = resolve_frequency_from_data(timestamps, dictionary)
    period_hours = frequency_to_timestep_hours(frequency)
    if period_hours is not None:
        return period_hours
    return resolve_timestep_hours_from_timestamps(timestamps)


def require_hourly_timestamps(
    timestamps: DatetimeIndex,
    *,
    context: str = "time series",
) -> None:
    """Raise ``ValueError`` unless ``timestamps`` are hourly.

    Parameters
    ----------
    timestamps : DatetimeIndex
        Time axis to validate.
    context : str, optional
        Label included in the error message.

    Raises
    ------
    ValueError
        If fewer than two timestamps are given, or the native timestep is not
        one hour.
    """
    if timestamps is None or len(timestamps) < 2:
        raise ValueError(
            f"Expected multi-year hourly data; {context} has "
            f"{0 if timestamps is None else len(timestamps)} timestamp(s)."
        )

    frequency, label = resolve_frequency_from_data(timestamps, None)
    if frequency == "Single":
        raise ValueError(
            f"Expected multi-year hourly data; {context} has a single timestamp."
        )

    normalized = normalize_frequency_code(frequency) if frequency is not None else None
    if normalized == "h":
        return

    period_hours = frequency_to_timestep_hours(normalized)
    if period_hours is None:
        period_hours = resolve_timestep_hours_from_timestamps(timestamps)

    if numpy.isclose(period_hours, 1.0, atol=1e-6):
        return

    raise ValueError(
        "Expected hourly data "
        f"(native timestep 1 h); {context} has frequency "
        f"{frequency!r} ({label}), about {period_hours:g} h."
    )


def require_at_least_daily_timestamps(
    timestamps: DatetimeIndex,
    *,
    context: str = "time series",
) -> None:
    """Raise ``ValueError`` unless ``timestamps`` are daily or finer.

    TMY month selection aggregates input series to daily statistics. Native
    timesteps coarser than one day (for example weekly) are rejected.

    Parameters
    ----------
    timestamps : DatetimeIndex
        Time axis to validate.
    context : str, optional
        Label included in the error message.

    Raises
    ------
    ValueError
        If fewer than two timestamps are given, or the native timestep exceeds
        one day.
    """
    if timestamps is None or len(timestamps) < 2:
        raise ValueError(
            f"TMY requires multi-year input at daily resolution or finer; "
            f"{context} has "
            f"{0 if timestamps is None else len(timestamps)} timestamp(s)."
        )

    frequency, label = resolve_frequency_from_data(timestamps, None)
    if frequency == "Single":
        raise ValueError(
            f"TMY requires multi-year input at daily resolution or finer; "
            f"{context} has a single timestamp."
        )

    period_hours = resolve_native_timestep_hours(timestamps)
    if period_hours <= 24.0 + 1e-6:
        return

    raise ValueError(
        "TMY requires input at daily resolution or finer "
        f"(native timestep <= 24 h); {context} has frequency "
        f"{frequency!r} ({label}), about {period_hours:g} h."
    )
