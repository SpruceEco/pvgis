"""
Timestamps

Parameters that relate to the question "When ?".
"""

from pathlib import Path
from zoneinfo import ZoneInfo

import typer
from pandas import DatetimeIndex, Timestamp, Timedelta

from pvgis.api.datetime.datetimeindex import (
    generate_datetime_series,
    generate_timestamps,
)
from pvgis.api.datetime.now import now_local_datetimezone
from pvgis.api.datetime.timezone import (
    callback_generate_a_timezone,
    callback_generate_a_timezone,
    parse_timezone,
)
from pvgis.cli.rich_help_panel_names import rich_help_panel_time_series
from pvgis.constants import (
    NEIGHBOR_LOOKUP_DEFAULT,
    TIMESTAMPS_FREQUENCY_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
)
from pvgis.log import logger

timestamp_typer_help = "Quoted date-time string of data to extract from series, example: [yellow]'2112-12-21 21:12:12'[/yellow]'"
timestamps_typer_help = "Quoted date-time strings of data to extract from series, example: [yellow]'2112-12-21, 2112-12-21 12:21:21, 2112-12-21 21:12:12'[/yellow]'"


def print_context(
    ctx: typer.Context,
) -> None:
    """ """
    context = f"Sub/Command name : {ctx.command.name}"
    # context += f"\ninfo_name : {ctx.info_name}"
    context += f"\nPath to sub/command : {ctx.command_path}"
    context += f"\nparent : {ctx.parent}"
    # context += f"\ninvoked_subcommand : {ctx.invoked_subcommand}"
    # context += f"\nget_parameter_source() : {ctx.get_parameter_source('temperature_series')}"
    # context += f"\nget_usage() : {ctx.get_usage()}"
    # context += f"\nmeta : {ctx.meta}"
    # context += f"\nobj : {ctx.obj}"
    # context += f"\nparams : {ctx.params}"

    # print(context)
    logger.debug(context)


def parse_timestamp(
    timestamp: str,
) -> Timestamp | None:
    """Parse a string meant to be a single datetime stamp and convert it to a
    Pandas Timestamp [1]_.
    """
    if not timestamp:
        return None  # Review me and make me work with NaTType !

    else:
        context_message = f"> Executing parser function : parse_timestamp()"
        # context_message += f'\ni Callback parameter : {typer.CallbackParam}'
        context_message += f"\n  - Parameter input : {type(timestamp)} : {timestamp}"
        # context_message += f'\ni Context : {ctx.params}'

        context_message_alternative = f"[yellow]>[/yellow] Executing [underline]parser function[/underline] : parse_timestamp()"
        # context_message_alternative += f'\n[yellow]i[/yellow] Callback parameter : {typer.CallbackParam}'
        context_message_alternative += (
            f"\n  - Parameter input : {type(timestamp)} : {timestamp}"
        )
        # context_message_alternative += f'\n  [yellow]i[/yellow] Context: {ctx.params}'

        timestamp = Timestamp(timestamp)
        context_message += f"\n  < Returning object : {type(timestamp)} : {timestamp}"
        context_message_alternative += (
            f"\n  < Returning object : {type(timestamp)} : {timestamp}"
        )

        logger.debug(context_message, alt=context_message_alternative)

        return timestamp


def callback_generate_a_datetime(
    ctx: typer.Context,
    timestamp: Timestamp | None,
) -> Timestamp | None:
    """ """
    if not timestamp:
        return None  # Review me and make me work with NaTType !

    else:
        # print_context(ctx)

        context_message = (
            f"> Executing callback function : callback_generate_a_datetime()"
        )
        # context_message += f'\ni Callback parameter : {typer.CallbackParam}'
        context_message += f"\n  - Parameter input : {type(timestamp)} : {timestamp}"
        # context_message += f'\n  i Context : {ctx.params}'

        context_message_alternative = f"[yellow]>[/yellow] Executing [underline]callback function[/underline] : callback_generate_a_datetime()"
        # context_message_alternative += f'\n[yellow]i[/yellow] Callback parameter : {typer.CallbackParam}'
        context_message_alternative += (
            f"\n  - Parameter input : {type(timestamp)} : {timestamp}"
        )
        context_message_alternative += (
            f"\n  [yellow]i[/yellow] [bold]Context[/bold] : {ctx.params}"
        )

        logger.debug(context_message, alt=context_message_alternative)

        timezone = ctx.params.get("timezone")
        if timezone:
            logger.debug(
                f"  ~ Converting timezone-aware Pandas Timestamp {timestamp} to UTC",
                alt=f"  [bold]~[/bold] Converting timezone-aware Pandas Timestamp {timestamp} to UTC",
            )
            timestamp = (
                Timestamp(timestamp, tz=timezone)
                .tz_convert(ZoneInfo("UTC"))
                .tz_localize(None)
            )
        else:
            timestamp = Timestamp(timestamp)

        logger.debug(
            f"  < Returning nonetheless a naive timestamp : {type(timestamp)} : {timestamp}",
            alt=f"  < Returning nonetheless a [bold]naive[/bold] timestamp : {type(timestamp)} : {timestamp}",
        )
        return timestamp


def parse_timestamp_series(
    timestamps: str,
) -> "DatetimeIndex | Timestamp | None":
    """
    Parse an input of type string and generate a Pandas Timestamp or
    DatetimeIndex [1]_.

    either `str`ings or `datetime.datetime` objects and generate a NumPy
    datetime64 array [1]_

    Parameters
    ----------
    timestamps : `str`
            A single `str`ing (i.e. '2111-11-11' or '2121-12-12 12:12:12')

    Returns
    -------
    timestamps :
        Pandas Timestamp or DatetimeIndex

    Notes
    -----
    .. [1] https://pandas.pydata.org/pandas-docs/stable/reference/api/pandas.Timestamp.html#pandas-timestamp
    .. [2] https://pandas.pydata.org/pandas-docs/stable/reference/api/pandas.DatetimeIndex.html
    """
    from pandas import to_datetime

    if isinstance(timestamps, str):
        # return to_datetime(timestamps.split(','), format='mixed', utc=True)
        return to_datetime(timestamps.split(","), format="mixed")
    else:
        raise ValueError(
            "The `timestamps` input must be a string of datetime or datetimes separated by comma as expected by Pandas `to_datetime()` function"
        )


def callback_generate_datetime_series(
    ctx: typer.Context,
    timestamps: DatetimeIndex,
):
    """ """
    # print_context(ctx)

    context_message = (
        f"> Executing callback function : callback_generate_datetime_series()"
    )
    # context_message += f'\ni Callback parameter : {typer.CallbackParam}'
    context_message += f"\n  - Parameter input : {type(timestamps)}\n{timestamps}"
    # context_message += f'\n  i Context : {ctx.params}'

    context_message_alternative = f"[yellow]>[/yellow] Executing [underline]callback function[/underline] : callback_generate_datetime_series()"
    # context_message_alternative += f'\n[yellow]i[/yellow] Callback parameter : {typer.CallbackParam}'
    context_message_alternative += (
        f"\n  - Parameter input : {type(timestamps)}\n{timestamps}"
    )
    context_message_alternative += f"\n  [yellow]i[/yellow] Context : {ctx.params}"

    logger.debug(context_message, alt=context_message_alternative)

    start_time = ctx.params.get("start_time")
    end_time = ctx.params.get("end_time")
    if start_time == end_time:
        logger.warning(
            f"The start {start_time} and end time {end_time} are the same and will generate a single time stamp!",
            alt=f"[yellow bold]The start {start_time} and end time {end_time} are the same and will generate a single time stamp![/yellow bold]",
        )
    periods = ctx.params.get("periods", None)
    frequency = (
        ctx.params.get("frequency", TIMESTAMPS_FREQUENCY_DEFAULT)
        if not periods
        else None
    )

    # Input space-time data files ?
    # global_horizontal_irradiance = ctx.params.get("global_horizontal_irradiance")
    # shortwave = ctx.params.get("shortwave")
    # direct_horizontal_irradiance = ctx.params.get("direct_horizontal_irradiance")
    # direct = ctx.params.get("direct")
    # spectral_factor_series = ctx.params.get("spectral_factor_series")
    # time_series = ctx.params.get("time_series")
    # irradiance = ctx.params.get("irradiance")

    # Irradiance files first, same order as the broadband commands. The
    # ``*_series`` names are the TMY options for those same sources.
    data_file = next(
        (
            ctx.params.get(name)
            for name in (
                "global_horizontal_irradiance",
                "global_horizontal_irradiance_series",
                "shortwave",
                "direct_horizontal_irradiance",
                "direct_horizontal_irradiance_series",
                "direct",
                "spectral_factor_series",
                "time_series",
                "irradiance",
            )
            if ctx.params.get(name)
        ),
        None,
    )

    # else:
    #     from pathlib import Path
    #     data_file = None
    if start_time is not None or end_time is not None or periods is not None:
        start_time = Timestamp(start_time)
        end_time = Timestamp(end_time)
        # A date-only TMY end, such as 2016-12-31, means that calendar day.
        if ctx.info_name == "tmy" and end_time is not None and end_time == end_time:
            from pvgis.api.series.select import _inclusive_hourly_end_time

            end_time = Timestamp(_inclusive_hourly_end_time(end_time.to_pydatetime()))
        time_offset = _resolved_time_offset(ctx)

        timestamps = generate_timestamps(
            data_file=data_file,
            time_offset=time_offset,
            start_time=start_time,
            end_time=end_time,
            periods=periods,
            frequency=frequency,
            timezone=ctx.params.get("timezone"),
            name=ctx.params.get("datetimeindex_name", None),
        )

    logger.debug(
        f"The callback function callback_generate_datetime_series() returns the DatetimeIndex : \n{timestamps}",
        alt=f"[bold]The callback function callback_generate_datetime_series() returns the [yellow]DatetimeIndex[/yellow][/bold]: \n{timestamps}",
    )

    return timestamps


def callback_generate_naive_datetime_series(
    ctx: typer.Context,
    timestamps: str,
):
    start_time = ctx.params.get("start_time")
    end_time = ctx.params.get("end_time")
    periods = ctx.params.get("periods", None)
    frequency = (
        ctx.params.get("frequency", TIMESTAMPS_FREQUENCY_DEFAULT)
        if not periods
        else None
    )
    if start_time is not None and end_time is not None:
        timestamps = generate_datetime_series(
            start_time=start_time,
            end_time=end_time,
            periods=periods,
            frequency=frequency,
            timezone=None,
            name=ctx.params.get("datetimeindex_name", None),
        )
    return timestamps


def parse_time_offset_data(
    time_offset_data: str | float | Path | None,
) -> float | Path | None:
    """Accept a numeric offset in hours or a NetCDF path with the offset map."""
    if time_offset_data is None:
        return None
    if isinstance(time_offset_data, (int, float)):
        return _parse_time_offset_hours(float(time_offset_data))
    if isinstance(time_offset_data, Path):
        return time_offset_data

    text = str(time_offset_data).strip()
    try:
        return _parse_time_offset_hours(float(text))
    except ValueError:
        path = Path(text)
        if path.exists():
            return path
        raise typer.BadParameter(
            "Expected a float (hours) or an existing NetCDF path for "
            f"the time offset; got {time_offset_data!r}."
        )


def _parse_time_offset_hours(hours: float) -> float:
    from pvgis.api.datetime.time_offset import require_time_offset_within_limit

    try:
        return require_time_offset_within_limit(hours)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from error


def _resolved_time_offset(ctx: typer.Context) -> Timedelta | None:
    """Turn the parsed ``--time-offset`` into a timedelta once coordinates exist."""
    time_offset_data = ctx.params.get("time_offset_data")
    if time_offset_data is None or isinstance(time_offset_data, Timedelta):
        return time_offset_data or None

    from pvgis.api.datetime.time_offset import resolve_time_offset_hours

    try:
        hours = resolve_time_offset_hours(
            time_offset_data,
            longitude=ctx.params.get("longitude"),
            latitude=ctx.params.get("latitude"),
            variable=ctx.params.get("time_offset_variable"),
            neighbor_lookup=ctx.params.get("neighbor_lookup", NEIGHBOR_LOOKUP_DEFAULT),
            verbose=ctx.params.get("verbose", VERBOSE_LEVEL_DEFAULT),
        )
    except ValueError as error:
        raise typer.BadParameter(str(error)) from error
    if not hours:
        return None
    return Timedelta(hours=hours)


def callback_generate_time_offset(
    ctx: typer.Context,
    time_offset_data: float | Path | None,
) -> float | Path | None:
    """Keep the parsed offset. Sampling waits until coordinates are known."""
    del ctx
    return time_offset_data


typer_option_timezone = typer.Option(
    "--timezone",
    "--tz",
    "--zone",
    help="Timezone (e.g., 'Europe/Athens'). Use the system's time zone via the `--local` option.",
    rich_help_panel=rich_help_panel_time_series,
    is_eager=True,
    parser=parse_timezone,
    callback=callback_generate_a_timezone,
)

warning_overrides_timestamps = "[yellow]Overrides the `timestamps` parameter![/yellow]"
typer_option_start_time = typer.Option(
    "--start-time",
    "--st",
    help=f"Start timestamp of the period. {warning_overrides_timestamps}",
    rich_help_panel=rich_help_panel_time_series,
    # is_eager=True,
    parser=parse_timestamp,
    callback=callback_generate_a_datetime,
)
typer_option_periods = typer.Option(
    help="Number of timestamps to generate",
    rich_help_panel=rich_help_panel_time_series,
    # is_eager=True,
)
typer_option_frequency = typer.Option(
    # https://pandas.pydata.org/pandas-docs/stable/user_guide/timeseries.html#timeseries-offset-aliases
    help="A common date/time frequency unit optionally with a multiples number, such as [code]H[/code](hourly), [code]min[/code](utely), [code]S[/code](econdly), [code]D[/code](aily), [code]W[/code](eekly), [code]M[/code](onth end), [code]Y[/code](early) or [code]30min[/code]. See Pandas time series offset aliases.",
    rich_help_panel=rich_help_panel_time_series,
    # is_eager=True,
)
typer_option_end_time = typer.Option(
    "--end-time",
    "--et",
    help=f"End timestamp of the period. {warning_overrides_timestamps}",
    rich_help_panel=rich_help_panel_time_series,
    # is_eager=True,
    parser=parse_timestamp,
    callback=callback_generate_a_datetime,
)
typer_option_local_time = typer.Option(
    help="Use the system's local time zone",
    rich_help_panel=rich_help_panel_time_series,
    callback=now_local_datetimezone,
)
typer_argument_timestamps = typer.Argument(
    help=timestamps_typer_help,
    rich_help_panel=rich_help_panel_time_series,
    # is_eager=True,
    parser=parse_timestamp_series,
    callback=callback_generate_datetime_series,
    # default_factory=now_utc_datetimezone,
    show_default=False,
)
typer_argument_naive_timestamps = typer.Argument(
    help=timestamps_typer_help,
    rich_help_panel=rich_help_panel_time_series,
    # is_eager=True,
    parser=parse_timestamp_series,
    callback=callback_generate_naive_datetime_series,
    # default_factory=now_utc_datetimezone,
    show_default=False,
)
typer_option_timestamps = typer.Option(
    help="Timestamps",
    rich_help_panel=rich_help_panel_time_series,
    # is_eager=True,
    parser=parse_timestamp_series,
    callback=callback_generate_datetime_series,
    #     default_factory=now_utc_datetimezone_series,
)
typer_option_time_offset_data = typer.Option(
    "--time-offset",
    help=(
        "Hours added once to the generated timestamp index, or a NetCDF path "
        "with a spatial offset map. Must be within ±59:59 (mm:ss)."
    ),
    metavar="HOURS|PATH",
    rich_help_panel=rich_help_panel_time_series,
    is_eager=True,
    parser=parse_time_offset_data,
    callback=callback_generate_time_offset,
)
typer_option_time_offset_variable = typer.Option(
    help="Variable name of the time offset (difference) data",
    rich_help_panel=rich_help_panel_time_series,
    is_eager=True,
)

typer_option_random_day = typer.Option(
    help="Generate a random day to demonstrate calculation",
    rich_help_panel=rich_help_panel_time_series,
)
typer_option_random_days = typer.Option(
    help="Generate random days to demonstrate calculation",
    rich_help_panel=rich_help_panel_time_series,
)
typer_option_random_time = typer.Option(
    help="Generate a random date, time and timezone to demonstrate calculation",
    rich_help_panel=rich_help_panel_time_series,
)
typer_option_random_timestamps = typer.Option(
    help="Generate a random date, time and timezone to demonstrate calculation",
    rich_help_panel=rich_help_panel_time_series,
    # show_default=False,
    show_choices=False,
)
