"""
Timestamp relevant conversions
"""

from pvgis.log import logger
import time
import typer
from zoneinfo import ZoneInfo
from pandas import DatetimeIndex, Timestamp
from pvgis.api.datetime.timezone import ZONEINFO_UTC


def convert_hours_to_datetime_time(value: float):
    if value < 0 or value > 24:
        raise typer.BadParameter(
            f"Value {value} is out of the expected range [0, 24] hours."
        )

    hours = int(value)
    minutes = int((value - hours) * 60)
    seconds = int(((value - hours) * 60 - minutes) * 60)

    return time(hours, minutes, seconds)


def convert_timestamps_to_utc(
    user_requested_timezone: ZoneInfo | None = None,
    user_requested_timestamps: Timestamp | DatetimeIndex | None = None,
) -> Timestamp | DatetimeIndex:
    """ """
    if user_requested_timestamps is None:
        user_requested_timestamps = Timestamp.now()

    logger.debug(
        f"Input time zone : {user_requested_timezone}",
        alt=f"Input time zone : [code]{user_requested_timezone}[/code]",
    )
    utc_timestamps = user_requested_timestamps  # Fallback if already UTC

    # naive timestamps
    if user_requested_timestamps.tz is None:
        utc_timestamps = user_requested_timestamps.tz_localize(ZONEINFO_UTC)
        logger.debug(
            f"Naive input timestamps\n({user_requested_timestamps})\nlocalized to UTC aware for all internal calculations :\n{utc_timestamps}"
        )

    # timezone aware timestamps
    elif user_requested_timestamps.tz != ZONEINFO_UTC:
        utc_timestamps = user_requested_timestamps.tz_convert(ZONEINFO_UTC)
        logger.debug(
            f"Input zone\n{user_requested_timezone}\n& timestamps :\n{user_requested_timestamps}\n\nconverted for all internal calculations to :\n{utc_timestamps}",
            alt=f"Input zone : [code]{user_requested_timezone}[/code]\n& timestamps :\n{user_requested_timestamps}\n\nconverted for all internal calculations to :\n{utc_timestamps}",
        )

    return utc_timestamps


def convert_utc_timestamps_for_display(
    timestamps: Timestamp | DatetimeIndex | None,
    timezone: ZoneInfo | None = None,
) -> Timestamp | DatetimeIndex | None:
    """Convert UTC (or naive-as-UTC) timestamps to a display timezone.

    Parameters
    ----------
    timestamps : Timestamp or DatetimeIndex or None
        UTC-aware timestamps, or naive timestamps interpreted as UTC.
    timezone : ZoneInfo or None, optional
        Target display timezone. When ``None`` or UTC, naive UTC wall times are
        returned.

    Returns
    -------
    Timestamp or DatetimeIndex or None
        Timestamps converted for display, or ``None`` when ``timestamps`` is
        ``None``.
    """
    if timestamps is None:
        return None

    if isinstance(timestamps, Timestamp):
        utc = (
            timestamps.tz_localize(ZONEINFO_UTC)
            if timestamps.tz is None
            else timestamps.tz_convert(ZONEINFO_UTC)
        )
        if timezone is None or timezone == ZONEINFO_UTC:
            return utc.tz_localize(None)
        return utc.tz_convert(timezone)

    index = DatetimeIndex(timestamps)
    if index.tz is None:
        index = index.tz_localize(ZONEINFO_UTC)
    else:
        index = index.tz_convert(ZONEINFO_UTC)

    if timezone is None or timezone == ZONEINFO_UTC:
        return index.tz_localize(None)
    return index.tz_convert(timezone)
