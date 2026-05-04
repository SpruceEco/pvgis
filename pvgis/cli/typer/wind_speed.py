from pathlib import Path

import typer
from numpy import fromstring, ndarray
from typer import Context

from pvgis import WindSpeedSeries
from pvgis.api.datetime.datetimeindex import generate_datetime_series
from pvgis.cli.rich_help_panel_names import (
    rich_help_panel_meteorological_series,
)
from pvgis.cli.typer.path import validate_path
from pvgis.constants import (
    ARRAY_BACKEND_DEFAULT,
    DATA_TYPE_DEFAULT,
    SYMBOL_UNIT_WIND_SPEED,
    WIND_SPEED_DEFAULT,
)
from pvgis.core.arrays import create_array
from pvgis.log import logger


def parse_wind_speed_series(
    wind_speed_input: int | float | str | Path,
) -> int | str | Path | ndarray | None:
    """Parse wind speed input into appropriate format for wind speed series.

    This function handles various input types for wind speed data and converts them
    into the appropriate format. It supports integer values, file paths, and
    comma-separated string arrays.

    Parameters
    ----------
    wind_speed_input : int | float | str | Path
        Wind speed input in one of the following formats:
        - int/float: Single wind speed value
        - str/Path: File path to wind speed data file (if file exists)
        - str: Comma-separated string of wind speed values (e.g., "1.5,2.3,3.1")

    Returns
    -------
    int | str | Path | ndarray | None
        Parsed wind speed data in the appropriate format:
        - int: Returns the input integer value unchanged
        - Path: Returns the file path if it exists
        - ndarray: Returns numpy array of parsed values from comma-separated string

    Raises
    ------
    ValueError
        Raised when the input string cannot be parsed into valid wind speed values
        or when any other parsing error occurs.

    Examples
    --------
    >>> parse_wind_speed_series(5)
    5
    >>> parse_wind_speed_series("1.5,2.3,3.1")
    array([1.5, 2.3, 3.1])
    >>> parse_wind_speed_series("/path/to/wind_data.nc")
    PosixPath('/path/to/wind_data.nc')
    """
    try:
        if isinstance(wind_speed_input, int):
            return wind_speed_input

        if isinstance(wind_speed_input, (str, Path)):
            path = Path(wind_speed_input)
            if path.exists():
                return path

        if isinstance(wind_speed_input, str):
            wind_speed_input_array = fromstring(wind_speed_input, sep=",")
            if wind_speed_input_array.size > 0:
                return wind_speed_input_array
            else:
                raise ValueError(
                    f"The input string '{wind_speed_input}' could not be parsed."
                )

    except ValueError as e:  # NOTE Fallback, conversion failed
        raise ValueError(f"Error parsing input: {e}")


def wind_speed_series_argument_callback(
    ctx: Context,
    wind_speed_series: WindSpeedSeries,
):
    """Process and validate wind speed series data for CLI arguments.

    This callback function handles wind speed series data processing for Typer CLI
    arguments. It validates file paths, generates timestamps if needed, creates
    default arrays for scalar values, and ensures data consistency.

    Parameters
    ----------
    ctx : Context
        Typer context object containing CLI parameters and configuration
    wind_speed_series : WindSpeedSeries
        Wind speed series data to process. Can be a Path, scalar value, or array

    Returns
    -------
    WindSpeedSeries
        Processed wind speed series with proper unit and validation

    Raises
    ------
    ValueError
        Raised when:
        - Both start_time and end_time are not provided when timestamps are missing
        - Wind speed series size doesn't match the number of timestamps

    Notes
    -----
    - If wind_speed_series is a Path, it validates the path exists
    - If timestamps are missing, generates them from start_time/end_time parameters
    - For scalar wind speed values, creates an array with default values
    - Ensures wind speed data length matches timestamp length
    """

    if isinstance(wind_speed_series, Path):
        return validate_path(wind_speed_series)

    # NOTE Process timestamps if missing, to provide the shape of the array
    timestamps = ctx.params.get("timestamps", None)
    if timestamps is None:
        start_time = ctx.params.get("start_time")
        end_time = ctx.params.get("end_time")
        periods = ctx.params.get("periods", None)
        from pvgis.constants import TIMESTAMPS_FREQUENCY_DEFAULT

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
                timezone=ctx.params.get("timezone"),
                name=ctx.params.get("datetimeindex_name", None),
            )
        else:
            raise ValueError("Both start and end time or timestamps must be provided.")

    if isinstance(wind_speed_series, int | float):
        dtype = ctx.params.get("dtype", DATA_TYPE_DEFAULT)
        array_backend = ctx.params.get("array_backend", ARRAY_BACKEND_DEFAULT)
        shape_of_array = timestamps.shape  # Borrow shape from timestamps
        wind_speed_series = create_array(
            shape_of_array,
            dtype=dtype,
            init_method=WIND_SPEED_DEFAULT,
            backend=array_backend,
        )

    # NOTE Now we are sure this is an array!
    if wind_speed_series.size != len(timestamps):
        # Improve error message with useful hint/s ?
        logger.error(
            f"The number of wind_speed values ({wind_speed_series.size}) does not match the number of timestamps ({len(timestamps)})."
        )
        raise ValueError(
            f"The number of wind_speed values ({wind_speed_series.size}) does not match the number of timestamps ({len(timestamps)})."
        )

    return WindSpeedSeries(value=wind_speed_series, unit=SYMBOL_UNIT_WIND_SPEED)


def wind_speed_series_callback(
    ctx: Context,
    wind_speed_series: WindSpeedSeries,
):
    reference_series = ctx.params.get("irradiance_series")
    if wind_speed_series == WIND_SPEED_DEFAULT:
        from pvgis.core.arrays import create_array

        dtype = ctx.params.get("dtype", DATA_TYPE_DEFAULT)
        array_backend = ctx.params.get("array_backend", ARRAY_BACKEND_DEFAULT)
        shape_of_array = reference_series.shape  # Borrow shape from timestamps
        wind_speed_series = create_array(
            shape_of_array,
            dtype=dtype,
            init_method=WIND_SPEED_DEFAULT,
            backend=array_backend,
        )

    if wind_speed_series.size != len(reference_series):
        raise ValueError(
            f"The number of wind_speed values ({wind_speed_series.size}) does not match the number of irradiance values ({len(reference_series)})."
        )
    return WindSpeedSeries(value=wind_speed_series, unit=SYMBOL_UNIT_WIND_SPEED)


wind_speed_typer_help = "Ambient wind_speed time series"
typer_argument_wind_speed_series = typer.Option(
    help=wind_speed_typer_help,
    # min=WIND_SPEED_MINIMUM, # FIXME
    # max=WIND_SPEED_MAXIMUM, # FIXME
    rich_help_panel=rich_help_panel_meteorological_series,
    parser=parse_wind_speed_series,
    callback=wind_speed_series_argument_callback,
    show_default=False,
)
typer_option_wind_speed_series = typer.Option(
    help=wind_speed_typer_help,
    # min=WIND_SPEED_MINIMUM, # FIXME
    # max=WIND_SPEED_MAXIMUM, # FIXME
    rich_help_panel=rich_help_panel_meteorological_series,
    parser=parse_wind_speed_series,
    callback=wind_speed_series_callback,
)
