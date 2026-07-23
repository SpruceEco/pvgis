from zoneinfo import ZoneInfo
from pandas import DatetimeIndex, Timestamp
from pvgis.constants import (
    LATITUDE_COLUMN_NAME,
    LONGITUDE_COLUMN_NAME,
    MEAN_PHOTOVOLTAIC_POWER_NAME,
    NOT_AVAILABLE,
    SURFACE_ORIENTATION_NAME,
    SURFACE_TILT_NAME,
    TIME_ALGORITHM_NAME,
    UNIT_NAME,
    UNITLESS,
    ROUNDING_PLACES_DEFAULT,
)


def format_timezone_caption(
    timezone: ZoneInfo | None = None,
    user_requested_timezone: ZoneInfo | None = None,
    timestamps: Timestamp | DatetimeIndex | None = None,
) -> str:
    """Return a caption fragment describing the active time zone.

    PVGIS performs internal calculations in UTC unless the user requests a
    local zone via ``--timezone``. Naive timestamps are treated as UTC.
    """
    effective_timezone = timezone
    if effective_timezone is None and timestamps is not None:
        if isinstance(timestamps, DatetimeIndex):
            effective_timezone = timestamps.tz
        elif getattr(timestamps, "tzinfo", None) is not None:
            effective_timezone = timestamps.tzinfo
    if effective_timezone is None:
        effective_timezone = ZoneInfo("UTC")

    if (
        user_requested_timezone is not None
        and user_requested_timezone != ZoneInfo("UTC")
    ):
        return f"Local Zone : [bold]{user_requested_timezone}[/bold], "

    return f"Zone : [bold]{effective_timezone}[/bold], "


def build_simple_caption(
    longitude,
    latitude,
    rounded_table,
    timezone,
    user_requested_timezone,
    minimum_value=None,
    maximum_value=None,
    rounding_places=ROUNDING_PLACES_DEFAULT,
):
    """
    Notes
    -----
    Add the surface orientation and tilt only if they exist in the input
    `rounded_table` !

    """
    caption = (
        f"[underline]Position[/underline]  "
        + (
            f"Orientation : [bold blue]{round(rounded_table.get(SURFACE_ORIENTATION_NAME).value, rounding_places)}[/bold blue], "
            if rounded_table.get(SURFACE_ORIENTATION_NAME) is not None
            else ""
        )
        + (
            f"Tilt : [bold blue]{round(rounded_table.get(SURFACE_TILT_NAME).value, rounding_places)}[/bold blue] "
            if rounded_table.get(SURFACE_TILT_NAME) is not None
            else ""
        )
        + f"\n[underline]Location[/underline]  "
        + (
            f"{LONGITUDE_COLUMN_NAME}, {LATITUDE_COLUMN_NAME} = [bold]{round(longitude, rounding_places)}[/bold], [bold]{round(latitude, rounding_places)}[/bold], "
        )
        + f"[dim]{rounded_table.get(UNIT_NAME, UNITLESS)}[/dim]"
        f"\n[underline]{MEAN_PHOTOVOLTAIC_POWER_NAME}[/underline]  "
        + f"[bold blue]{round(rounded_table.get(MEAN_PHOTOVOLTAIC_POWER_NAME).item(), rounding_places)}[/bold blue] "
        f"\n[underline]Algorithms[/underline]  "  # ---------------------------
        f"Timing : [bold]{rounded_table.get(TIME_ALGORITHM_NAME, NOT_AVAILABLE)}[/bold], "
    )
    # f"Positioning: {rounded_table[first_model].get(POSITIONING_ALGORITHM_NAME, NOT_AVAILABLE)}, "
    # f"Incidence: {rounded_table[first_model].get(INCIDENCE_ALGORITHM_NAME, NOT_AVAILABLE)}\n"
    # f"[underline]Definitions[/underline]  "
    # f"Azimuth origin: {rounded_table[first_model].get(AZIMUTH_ORIGIN_NAME, NOT_AVAILABLE)}, "
    # f"Incidence angle: {rounded_table[first_model].get(INCIDENCE_DEFINITION, NOT_AVAILABLE)}\n"

    caption += format_timezone_caption(
        timezone=timezone,
        user_requested_timezone=user_requested_timezone,
    )

    if minimum_value:
        caption += f"Minimum : {minimum_value}"

    if maximum_value:
        caption += f"Minimum : {maximum_value}"

    return caption


def build_caption(
    longitude,
    latitude,
    rounded_table,
    timezone,
    user_requested_timezone,
    minimum_value=None,
    maximum_value=None,
):
    """Build the Reference panel caption.

    Sections are emitted only when there is something meaningful to show:
    the ``Position`` line is omitted when no longitude/latitude (or surface
    orientation/tilt) is provided, and the ``Algorithms`` line drops
    ``Timing`` when the model didn't record a time algorithm. This keeps the
    Reference panel honest for parameters such as the solar declination,
    which are independent of location and timing.
    """
    first_model_key = next(iter(rounded_table))
    first_model = rounded_table[first_model_key]
    orientation = first_model.get(SURFACE_ORIENTATION_NAME)
    tilt = first_model.get(SURFACE_TILT_NAME)
    has_location = longitude is not None and latitude is not None
    has_surface = orientation is not None or tilt is not None

    caption_sections = []
    if has_location or has_surface:
        position_parts = [f"[underline]Position[/underline]  "]
        if has_location:
            position_parts.append(
                f"{LONGITUDE_COLUMN_NAME}, {LATITUDE_COLUMN_NAME} = "
                f"[bold]{longitude}[/bold], [bold]{latitude}[/bold], "
            )
        if orientation is not None:
            position_parts.append(
                f"Orientation : [bold blue]{orientation}[/bold blue], "
            )
        if tilt is not None:
            position_parts.append(f"Tilt : [bold blue]{tilt}[/bold blue] ")
        position_parts.append(
            f"[dim]{first_model.get(UNIT_NAME, UNITLESS)}[/dim]"
        )
        caption_sections.append("".join(position_parts))

    algorithms_parts = ["[underline]Algorithms[/underline]  "]
    timing = first_model.get(TIME_ALGORITHM_NAME)
    if timing is not None and timing != NOT_AVAILABLE:
        algorithms_parts.append(f"Timing : [bold]{timing}[/bold], ")

    algorithms_caption = "".join(algorithms_parts)
    algorithms_caption += format_timezone_caption(
        timezone=timezone,
        user_requested_timezone=user_requested_timezone,
    )

    if minimum_value:
        algorithms_caption += f"Minimum : {minimum_value}"

    if maximum_value:
        algorithms_caption += f"Maximum : {maximum_value}"

    caption_sections.append(algorithms_caption)

    return "\n".join(caption_sections)
