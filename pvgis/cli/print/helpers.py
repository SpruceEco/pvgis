from __future__ import annotations

from pandas import DatetimeIndex

from pvgis.api.datetime.frequency import (
    frequency_label,
    infer_frequency_from_timestamps,
    resolve_frequency_from_data,
)

__all__ = [
    "frequency_label",
    "format_time_frequency_display",
    "infer_frequency_from_timestamps",
    "resolve_frequency_from_data",
    "determine_frequency",
]


def format_time_frequency_display(frequency, frequency_label_text) -> str:
    """Return a human-readable timestep label for the time metadata table."""
    if frequency_label_text and not str(frequency_label_text).startswith("Error"):
        label = str(frequency_label_text)
        if label not in {"Single"}:
            return label
    return frequency_label(frequency if frequency is not None else None)


def determine_frequency(timestamps):
    """Pick a coarse aggregation period from the calendar span of *timestamps*.

    Used where a display aggregation is needed and the native timestep is not
    required. Prefer :func:`resolve_frequency_from_data` when the data timestep
    should be shown or used for resampling.
    """
    if len(timestamps) == 1:
        return "Single", "Single Timestamp"

    if timestamps.year.unique().size > 1:
        frequency = "YE"
    elif timestamps.month.unique().size > 1:
        frequency = "ME"
    elif timestamps.to_period().week.unique().size > 1:
        frequency = "W"
    elif timestamps.day.unique().size > 1:
        frequency = "D"
    elif timestamps.hour.unique().size > 1:
        frequency = "h" if timestamps.hour.unique().size < 17 else "3h"
    elif timestamps.minute.unique().size < 17:
        frequency = "min"
    else:
        frequency = "8min"

    return frequency, frequency_label(frequency)
