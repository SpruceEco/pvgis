"""
Temperature time series
"""

from pathlib import Path

import typer
from numpy import fromstring, full, ndarray
from typer import Context

from pvgis import TemperatureSeries
from pvgis.api.datetime.datetimeindex import generate_datetime_series
from pvgis.cli.rich_help_panel_names import (
    rich_help_panel_meteorological_series,
)
from pvgis.cli.typer.path import validate_path
from pvgis.constants import (
    ARRAY_BACKEND_DEFAULT,
    DATA_TYPE_DEFAULT,
    SYMBOL_UNIT_TEMPERATURE,
    TEMPERATURE_DEFAULT,
)
from pvgis.core.arrays import create_array
from pvgis.algorithms.degree_days.models import TemperatureUnit


def parse_temperature_output_unit(value: str) -> "TemperatureUnit":
    """Parse C/F/K (case-insensitive) to TemperatureUnit. Raises ValueError if invalid."""
    s = str(value).strip().upper() if value else "C"
    if s not in ("C", "F", "K"):
        raise ValueError("Unit must be C, F, or K.")
    return TemperatureUnit(s)


def parse_temperature_series(
    temperature_input: int | str | Path,
) -> int | float | str | Path | ndarray | None:
    """Parse temperature input into appropriate format for temperature series.

    This function handles various input types for temperature data and converts them
    into the appropriate format. It supports numeric values (int/float), file paths, and
    comma-separated string arrays.

    Parameters
    ----------
    temperature_input : int | str | Path
        Temperature input in one of the following formats:
        - int/float: Single temperature value
        - str/Path: File path to temperature data file (if file exists)
        - str: Comma-separated string of temperature values (e.g., "20.5,22.1,25.3")

    Returns
    -------
    int | float | str | Path | ndarray | None
        Parsed temperature data in the appropriate format:
        - int: Returns the input integer value unchanged
        - Path: Returns the file path if it exists
        - ndarray: Returns numpy array of parsed values from comma-separated string
        - None: Returns None if input cannot be parsed

    Raises
    ------
    ValueError
        Raised when the input string cannot be parsed into valid temperature values
        or when any other parsing error occurs.

    Examples
    --------
    >>> parse_temperature_series(25)
    25
    >>> parse_temperature_series(25.5)
    25.5
    >>> parse_temperature_series("20.5,22.1,25.3")
    array([20.5, 22.1, 25.3])
    >>> parse_temperature_series("/path/to/temperature_data.nc")
    PosixPath('/path/to/temperature_data.nc')
    """
    try:
        if isinstance(temperature_input, int | float):
            return temperature_input

        if isinstance(temperature_input, (str, Path)):
            path = Path(temperature_input)
            if path.exists():
                return path

        if isinstance(temperature_input, str):
            temperature_input_array = fromstring(temperature_input, sep=",")
            if temperature_input_array.size > 0:
                return temperature_input_array
            else:
                raise ValueError(
                    f"The input string '{temperature_input}' could not be parsed."
                )

    except ValueError as e:  # NOTE Fallback, conversion failed
        raise ValueError(f"Error parsing input: {e}")


def temperature_series_argument_callback(
    ctx: Context,
    temperature_series: TemperatureSeries,
):
    """ """
    if isinstance(temperature_series, Path):
        return validate_path(temperature_series)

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
            raise ValueError(
                "Both options start and end time or option timestamps must be provided."
            )

    if isinstance(temperature_series, int | float):

        dtype = ctx.params.get("dtype", DATA_TYPE_DEFAULT)
        array_backend = ctx.params.get("array_backend", ARRAY_BACKEND_DEFAULT)
        shape_of_array = timestamps.shape  # Borrow shape from timestamps
        temperature_series = create_array(
            shape_of_array,
            dtype=dtype,
            init_method=TEMPERATURE_DEFAULT,
            backend=array_backend,
        )

    # at this point, temperature_series _should_ be an array !
    if temperature_series.size != len(timestamps):
        # Improve error message with useful hint/s ?
        raise ValueError(
            f"The number of temperature values ({temperature_series.size}) does not match the number of irradiance values ({len(timestamps)})."
        )

    return TemperatureSeries(value=temperature_series, unit=SYMBOL_UNIT_TEMPERATURE)


def temperature_series_option_callback(
    ctx: Context,
    temperature_series: TemperatureSeries,
):
    reference_series = ctx.params.get("irradiance_series")
    if (
        isinstance(temperature_series, int)
        and temperature_series == TEMPERATURE_DEFAULT
    ):
        dtype = ctx.params.get("dtype", DATA_TYPE_DEFAULT)
        temperature_series = full(
            len(reference_series), TEMPERATURE_DEFAULT, dtype=dtype
        )

    if temperature_series.size != len(reference_series):
        raise ValueError(
            f"The number of temperature values ({temperature_series.size}) does not match the number of irradiance values ({len(reference_series)})."
        )

    return TemperatureSeries(value=temperature_series, unit=SYMBOL_UNIT_TEMPERATURE)


temperature_typer_help = "Ambient temperature time series"
typer_argument_temperature_series = typer.Option(
    help=temperature_typer_help,
    # min=TEMPERATURE_MINIMUM,
    # max=TEMPERATURE_MAXIMUM,
    rich_help_panel=rich_help_panel_meteorological_series,
    parser=parse_temperature_series,
    callback=temperature_series_argument_callback,
    show_default=False,
)
typer_option_temperature_series = typer.Option(
    help=temperature_typer_help,
    # min=TEMPERATURE_MINIMUM,
    # max=TEMPERATURE_MAXIMUM,
    rich_help_panel=rich_help_panel_meteorological_series,
    parser=parse_temperature_series,
    callback=temperature_series_option_callback,
)

typer_option_temperature_output_unit = typer.Option(
    help="Temperature output unit (C, F, or K)",
    case_sensitive=False,
    parser=parse_temperature_output_unit,
)
