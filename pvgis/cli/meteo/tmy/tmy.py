from rich import print
from rich.progress import Progress, SpinnerColumn, TextColumn
import typer
from typing_extensions import Annotated
from pathlib import Path
from pandas import DatetimeIndex, Timestamp
from datetime import datetime
from zoneinfo import ZoneInfo

from pvgis.algorithms.tmy.assemble import (
    name_tmy_series,
    smooth_tmy_statistics_by_variable,
)
from pvgis.algorithms.tmy.models import (
    TMYStatisticModel,
    select_tmy_models,
)
from pvgis.algorithms.tmy.month_selection import selection_variables_for_scheme
from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    coerce_pvgis_legacy_weighting_scheme,
    selection_variables_for_pvgis_legacy_scheme,
)
from pvgis.algorithms.tmy.weighting_scheme_model import (
    coerce_typical_meteorological_month_weighting_scheme,
    MeteorologicalVariable,
    TypicalMeteorologicalMonthWeightingScheme,
    TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT,
    get_typical_meteorological_month_weighting_scheme,
)
from pvgis.algorithms.tmy.models import (
    FINKELSTEIN_SCHAEFER_METHOD_DEFAULT,
    FinkelsteinSchaferMethod,
)
from pvgis.api.tmy.pvgis_legacy.tmy import (
    LEGACY_OUTPUT_VARIABLE,
    calculate_pvgis_legacy_tmy,
)
from pvgis.api.quick_response_code import QuickResponseCode
from pvgis.api.utilities.conversions import convert_float_to_degrees_if_requested
from pvgis.api.datetime.conversion import convert_timestamps_to_utc
from pvgis.api.datetime.time_offset import resolve_time_offset_hours
from pvgis.api.tmy.time_offset import (
    calculate_standard_timezone_offset_from_location,
)
from pvgis.api.tmy.tmy import calculate_tmy
from pvgis.api.series.models import MethodForInexactMatches
from pvgis.api.datetime.now import now_datetime
from pvgis.cli.meteo.tmy.helpers.legacy_inputs import (
    build_pvgis_legacy_meteorological_time_series_inputs,
    materialize_pvgis_legacy_meteorological_time_series,
)
from pvgis.api.tmy.fixed_output import (
    assemble_on_typical_months,
    attach_fixed_tmy_output,
)
from pvgis.cli.meteo.tmy.helpers.inputs import (
    build_meteorological_time_series_inputs,
    materialize_meteorological_time_series,
    resolve_fixed_tmy_sources,
)
from pvgis.cli.meteo.tmy.helpers.output import (
    build_epw_input_hourly_series,
    plot_tmy_statistic_results,
    plot_tmy_year_results,
    print_tmy_location_and_time,
    print_tmy_summary,
    print_tmy_verbose,
    SOLAR_ALTITUDE_VERBOSITY,
    tmy_hourly_series_for_verbosity,
    tmy_series_for_verbosity,
    tmy_source_year_timestamps,
    tmy_variable_unit,
    _tmy_hourly_series_display_name,
    uniplot_tmy_series,
    write_tmy_csv,
    write_tmy_epw,
)
from pvgis.cli.typer.meteorological_series import (
    typer_option_temperature_series,
    typer_option_dew_point_temperature_series,
    typer_option_relative_humidity_series,
    typer_option_global_horizontal_irradiance_series,
    typer_option_direct_horizontal_irradiance_series,
    typer_option_wind_speed_series,
    typer_option_wind_direction_series,
    typer_option_surface_thermal_radiation_series,
    typer_option_surface_pressure_series,
)
from pvgis.cli.typer.location import typer_argument_longitude
from pvgis.cli.typer.location import typer_argument_latitude
from pvgis.cli.typer.location import typer_option_elevation
from pvgis.cli.typer.timestamps import typer_option_timestamps
from pvgis.cli.typer.timestamps import typer_option_start_time
from pvgis.cli.typer.timestamps import typer_option_periods
from pvgis.cli.typer.timestamps import typer_option_frequency
from pvgis.cli.typer.timestamps import typer_option_end_time
from pvgis.cli.typer.timestamps import typer_option_time_offset_data
from pvgis.cli.typer.timestamps import typer_option_timezone
from pvgis.cli.typer.time_series import typer_option_nearest_neighbor_lookup
from pvgis.cli.typer.time_series import typer_option_tolerance
from pvgis.cli.typer.time_series import typer_option_mask_and_scale
from pvgis.cli.typer.time_series import typer_option_in_memory
from pvgis.cli.typer.statistics import typer_option_statistics
from pvgis.cli.typer.statistics import typer_option_groupby
from pvgis.cli.typer.output import typer_option_rounding_places
from pvgis.cli.typer.output import typer_option_csv
from pvgis.cli.typer.output import typer_option_epw
from pvgis.cli.typer.output import typer_option_angle_output_units
from pvgis.cli.typer.output import typer_option_command_metadata
from pvgis.cli.typer.output import typer_option_fingerprint
from pvgis.cli.typer.output import typer_option_index
from pvgis.cli.typer.output import typer_option_quick_response
from pvgis.cli.typer.plot import typer_option_uniplot
from pvgis.cli.typer.plot import typer_option_uniplot_terminal_width
from pvgis.cli.typer.tmy import (
    TMY_PLOT_OUTPUT_DIR_DEFAULT,
    typer_option_finkelstein_schafer_method,
    typer_option_limit_x_axis_to_tmy_extent,
    typer_option_plot_output_dir,
    typer_option_plot_statistic,
    typer_option_show_input_series,
    typer_option_show_legend,
    typer_option_weighting_scheme,
)
from pvgis.cli.typer.verbosity import typer_option_quiet, typer_option_verbose
from pvgis.cli.typer.log import typer_option_log
from pvgis.log import logger
from pvgis.constants import (
    TMY_COLUMN_NAME,
    DEGREES,
    ELEVATION_DEFAULT,
    FINGERPRINT_FLAG_DEFAULT,
    INDEX_IN_TABLE_OUTPUT_FLAG_DEFAULT,
    LOG_LEVEL_DEFAULT,
    NEIGHBOR_LOOKUP_DEFAULT,
    QUIET_FLAG_DEFAULT,
    RADIANS,
    SOURCE_YEARS_COLUMN_NAME,
    TYPICAL_MONTHS_COLUMN_NAME,
    TERMINAL_WIDTH_FRACTION,
    TIMEZONE_DEFAULT,
    UNIPLOT_FLAG_DEFAULT,
    TOLERANCE_DEFAULT,
    MASK_AND_SCALE_FLAG_DEFAULT,
    IN_MEMORY_FLAG_DEFAULT,
    STATISTICS_FLAG_DEFAULT,
    GROUPBY_DEFAULT,
    ROUNDING_PLACES_DEFAULT,
    CSV_PATH_DEFAULT,
    EPW_PATH_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
)


def tmy(
    ctx: typer.Context,
    longitude: Annotated[float, typer_argument_longitude],
    latitude: Annotated[float, typer_argument_latitude],
    elevation: Annotated[float, typer_option_elevation] = ELEVATION_DEFAULT,
    timestamps: Annotated[DatetimeIndex | None, typer_option_timestamps] = None,
    start_time: Annotated[datetime | None, typer_option_start_time] = None,
    periods: Annotated[int | None, typer_option_periods] = None,
    frequency: Annotated[str | None, typer_option_frequency] = None,
    end_time: Annotated[datetime | None, typer_option_end_time] = None,
    timezone: Annotated[ZoneInfo | None, typer_option_timezone] = TIMEZONE_DEFAULT,
    temperature_series: Annotated[object, typer_option_temperature_series] = None,
    dew_point_temperature_series: Annotated[
        object, typer_option_dew_point_temperature_series
    ] = None,
    relative_humidity_series: Annotated[
        object, typer_option_relative_humidity_series
    ] = None,
    global_horizontal_irradiance_series: Annotated[
        Path | None, typer_option_global_horizontal_irradiance_series
    ] = None,
    direct_horizontal_irradiance_series: Annotated[
        Path | None, typer_option_direct_horizontal_irradiance_series
    ] = None,
    wind_speed_series: Annotated[object, typer_option_wind_speed_series] = None,
    wind_direction_series: Annotated[
        Path | None, typer_option_wind_direction_series
    ] = None,
    surface_thermal_radiation_series: Annotated[
        Path | None, typer_option_surface_thermal_radiation_series
    ] = None,
    surface_pressure_series: Annotated[
        Path | None, typer_option_surface_pressure_series
    ] = None,
    neighbor_lookup: Annotated[
        MethodForInexactMatches, typer_option_nearest_neighbor_lookup
    ] = NEIGHBOR_LOOKUP_DEFAULT,
    tolerance: Annotated[float | None, typer_option_tolerance] = TOLERANCE_DEFAULT,
    mask_and_scale: Annotated[
        bool, typer_option_mask_and_scale
    ] = MASK_AND_SCALE_FLAG_DEFAULT,
    in_memory: Annotated[bool, typer_option_in_memory] = IN_MEMORY_FLAG_DEFAULT,
    statistics: Annotated[bool, typer_option_statistics] = STATISTICS_FLAG_DEFAULT,
    groupby: Annotated[str | None, typer_option_groupby] = GROUPBY_DEFAULT,
    csv: Annotated[Path | None, typer_option_csv] = CSV_PATH_DEFAULT,
    epw: Annotated[Path | None, typer_option_epw] = EPW_PATH_DEFAULT,
    time_offset_data: Annotated[object, typer_option_time_offset_data] = None,
    angle_output_units: Annotated[str, typer_option_angle_output_units] = RADIANS,
    rounding_places: Annotated[
        int | None, typer_option_rounding_places
    ] = ROUNDING_PLACES_DEFAULT,
    weighting_scheme: Annotated[
        str,
        typer_option_weighting_scheme,
    ] = TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT.value,
    finkelstein_schafer_method: Annotated[
        FinkelsteinSchaferMethod, typer_option_finkelstein_schafer_method
    ] = FINKELSTEIN_SCHAEFER_METHOD_DEFAULT,
    plot_statistic: Annotated[
        list[TMYStatisticModel] | None, typer_option_plot_statistic
    ] = None,
    limit_x_axis_to_tmy_extent: Annotated[
        bool, typer_option_limit_x_axis_to_tmy_extent
    ] = False,
    show_input_series: Annotated[bool, typer_option_show_input_series] = True,
    show_legend: Annotated[bool, typer_option_show_legend] = False,
    plot_output_dir: Annotated[
        Path, typer_option_plot_output_dir
    ] = TMY_PLOT_OUTPUT_DIR_DEFAULT,
    uniplot: Annotated[bool, typer_option_uniplot] = UNIPLOT_FLAG_DEFAULT,
    resample_large_series: Annotated[bool, "Resample large time series?"] = False,
    terminal_width_fraction: Annotated[
        float, typer_option_uniplot_terminal_width
    ] = TERMINAL_WIDTH_FRACTION,
    verbose: Annotated[int, typer_option_verbose] = VERBOSE_LEVEL_DEFAULT,
    index: Annotated[bool, typer_option_index] = INDEX_IN_TABLE_OUTPUT_FLAG_DEFAULT,
    quiet: Annotated[bool, typer_option_quiet] = QUIET_FLAG_DEFAULT,
    log: Annotated[int, typer_option_log] = LOG_LEVEL_DEFAULT,
    fingerprint: Annotated[bool, typer_option_fingerprint] = FINGERPRINT_FLAG_DEFAULT,
    quick_response_code: Annotated[
        QuickResponseCode, typer_option_quick_response
    ] = QuickResponseCode.NoneValue,
    metadata: Annotated[bool, typer_option_command_metadata] = False,
):
    """Generate the Typical Meteorological Year (TMY).

    Example (single file):

        pvgis meteo tmy 8.6 45.8 \\
            --temperature-series data/sample_era5landplus_t2m_over_esti.nc \\
            --start-time 2014-01-01 --end-time 2016-12-31

    Example (variables from separate NetCDF files on the same grid):

        pvgis meteo tmy 8.6 45.8 \\
            --temperature-series data/sample_era5landplus_t2m_over_esti.nc \\
            --start-time 2014-01-01 --end-time 2016-12-31 \\
            --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc

    Every meteorological input is passed through its own ``--*-series`` option,
    including temperature via ``--temperature-series``, which normally doubles as
    the reference grid/time axis used to expand any constant values.

    Input resolution (same logic as the other commands):

    - ``--temperature-series`` / ``--dew-point-temperature-series`` /
      ``--relative-humidity-series`` / ``--wind-speed-series`` accept a NetCDF
      file, array-like values (e.g. ``2,3,2,1``) or a constant. When neither a
      file nor a value is given, the per-variable default constant is used and a
      warning is logged.
    - ``--global-horizontal-irradiance-series`` and
      ``--direct-horizontal-irradiance-series`` fall back to the PVGIS clear-sky
      model (using ``--elevation``) when no file is provided.
    - ``--wind-direction-series`` is optional. When given, it is copied onto
      the selected months and written to the EPW wind-direction field.
      Otherwise that field is 999.

    The table, CSV, and EPW file always include global horizontal irradiance
    (GHI), direct horizontal irradiance (BHI), diffuse horizontal irradiance
    (DHI, ``max(GHI − BHI, 0)``), direct normal irradiance (BNI, from BHI with
    the PVGIS solar geometry), temperature, wind speed, surface pressure, and
    surface thermal radiation downwards, whether or not the weighting scheme
    used them to choose the months. Wind direction is included when a file is
    given. Join smoothing always follows ISO 15927-4 stage (b): after the
    months are selected and the hourly series are assembled, the last eight
    hours of each month and the first eight of the next (including
    December→January) are adjusted by interpolation. Solar irradiance is the
    only exception (left unsmoothed; Huld et al., 2018 / PVGIS). This is not
    optional. Verbosity adds the same series to the terminal, the series CSV,
    and ``--uniplot``:

    - no ``-v``: monthly means of the fixed series in the terminal. The series
      CSV and uniplot, when requested, hold the same fixed series.
    - ``-v``: the terminal also prints the hourly table of the fixed series.
      The monthly summary, the series CSV, and the uniplot stay on that
      fixed set.
    - ``-vv``: the monthly summary also includes scored series that are not in
      the fixed set (for example relative humidity for ``ISO-TMY``). The hourly
      table, series CSV, and uniplot get those too.
    - ``-vvv``: same as ``-vv``, and also appends solar altitude (solar
      position) last on the hourly table, series CSV, and uniplot. Altitude
      units follow ``--angle-output-units`` / ``-aou``.

    The month-to-year CSV and the EPW file do not change with ``-v``.

    Every file is assumed to hold a single data variable, which is selected
    automatically. When temperature is a constant (no file), the reference grid
    is generated from ``--start-time``/``--end-time`` at ``--frequency``
    (default hourly). Input must be at daily resolution or finer; coarser
    series (for example weekly) raise an error. EPW export requires hourly
    data. Longitude and latitude must be valid for every file (within
    nearest-neighbour tolerance).
    """
    use_legacy = (
        finkelstein_schafer_method == FinkelsteinSchaferMethod.PVGIS_LEGACY_SORTED
    )
    if use_legacy:
        legacy_scheme = coerce_pvgis_legacy_weighting_scheme(weighting_scheme)
        legacy_variables = selection_variables_for_pvgis_legacy_scheme(legacy_scheme)
        meteorological_variables = [
            LEGACY_OUTPUT_VARIABLE[variable] for variable in legacy_variables
        ]
        logger.debug(
            f"Using PVGIS legacy weighting scheme {legacy_scheme.value} with "
            f"variables: {[v.value for v in meteorological_variables]}"
        )
    else:
        iso_scheme = coerce_typical_meteorological_month_weighting_scheme(
            weighting_scheme
        )
        meteorological_variables = selection_variables_for_scheme(iso_scheme)
        logger.debug(
            f"Using weighting scheme {iso_scheme.value} with meteorological "
            f"variables: {[v.value for v in meteorological_variables]}"
        )
        for meteorological_variable in meteorological_variables:
            weight = get_typical_meteorological_month_weighting_scheme(
                weighting_scheme=iso_scheme,
                meteorological_variable=meteorological_variable,
            )
            logger.debug(f"  {meteorological_variable.value}: weight={weight}")

    if timestamps is None:
        timestamps = DatetimeIndex([now_datetime()])
    timestamps = convert_timestamps_to_utc(
        user_requested_timezone=timezone,
        user_requested_timestamps=timestamps,
    )
    # NetCDF selection uses naive UTC axes (same as --start-time/--end-time callbacks).
    if getattr(timestamps, "tz", None) is not None:
        timestamps = timestamps.tz_convert("UTC").tz_localize(None)

    longitude_degrees = convert_float_to_degrees_if_requested(longitude, DEGREES)
    latitude_degrees = convert_float_to_degrees_if_requested(latitude, DEGREES)

    if use_legacy:
        include_wind_for_tiebreak = (
            legacy_scheme == PvgisLegacyWeightingScheme.ISO
            and wind_speed_series is not None
        )
        meteorological_time_series, data_variables = (
            build_pvgis_legacy_meteorological_time_series_inputs(
                temperature_series=temperature_series,
                relative_humidity_series=relative_humidity_series,
                global_horizontal_irradiance_series=global_horizontal_irradiance_series,
                direct_horizontal_irradiance_series=direct_horizontal_irradiance_series,
                wind_speed_series=wind_speed_series,
                weighting_scheme=legacy_scheme,
                include_wind_for_tiebreak=include_wind_for_tiebreak,
            )
        )
        meteorological_time_series = (
            materialize_pvgis_legacy_meteorological_time_series(
                meteorological_time_series,
                reference_time_series=temperature_series,
                global_horizontal_irradiance_series=global_horizontal_irradiance_series,
                direct_horizontal_irradiance_series=direct_horizontal_irradiance_series,
                longitude=longitude_degrees,
                latitude=latitude_degrees,
                elevation=elevation,
                timestamps=timestamps,
                start_time=None,
                end_time=None,
                neighbor_lookup=neighbor_lookup,
                tolerance=tolerance,
                mask_and_scale=mask_and_scale,
                in_memory=in_memory,
                verbose=verbose,
                frequency=frequency,
                log=log,
            )
        )
    else:
        include_wind_for_tiebreak = (
            coerce_typical_meteorological_month_weighting_scheme(weighting_scheme)
            == TypicalMeteorologicalMonthWeightingScheme.ISO_15927_4
            and MeteorologicalVariable.MEAN_WIND_SPEED not in meteorological_variables
            and wind_speed_series is not None
        )
        meteorological_time_series, data_variables = (
            build_meteorological_time_series_inputs(
                temperature_series=temperature_series,
                dew_point_temperature_series=dew_point_temperature_series,
                relative_humidity_series=relative_humidity_series,
                global_horizontal_irradiance_series=global_horizontal_irradiance_series,
                direct_horizontal_irradiance_series=direct_horizontal_irradiance_series,
                wind_speed_series=wind_speed_series,
                meteorological_variables=meteorological_variables,
                include_wind_for_tiebreak=include_wind_for_tiebreak,
            )
        )
        meteorological_time_series = materialize_meteorological_time_series(
            meteorological_time_series,
            reference_time_series=temperature_series,
            longitude=longitude_degrees,
            latitude=latitude_degrees,
            elevation=elevation,
            timestamps=timestamps,
            start_time=None,
            end_time=None,
            neighbor_lookup=neighbor_lookup,
            tolerance=tolerance,
            mask_and_scale=mask_and_scale,
            in_memory=in_memory,
            verbose=verbose,
            frequency=frequency,
            log=log,
        )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        progress.add_task(description="Calculating the TMY...", total=None)
        if use_legacy:
            tmy_results = calculate_pvgis_legacy_tmy(
                meteorological_variables=legacy_variables,
                longitude=longitude_degrees,
                latitude=latitude_degrees,
                timestamps=timestamps,
                start_time=None,
                end_time=None,
                neighbor_lookup=neighbor_lookup,
                tolerance=tolerance,
                mask_and_scale=mask_and_scale,
                in_memory=in_memory,
                weighting_scheme=legacy_scheme,
                meteorological_time_series=meteorological_time_series,
                data_variables=data_variables,
                verbose=verbose,
            )
        else:
            tmy_results = calculate_tmy(
                meteorological_variables=meteorological_variables,
                longitude=longitude_degrees,
                latitude=latitude_degrees,
                timestamps=timestamps,
                start_time=None,
                periods=periods,
                frequency=frequency,
                end_time=None,
                neighbor_lookup=neighbor_lookup,
                tolerance=tolerance,
                mask_and_scale=mask_and_scale,
                in_memory=in_memory,
                weighting_scheme=coerce_typical_meteorological_month_weighting_scheme(
                    weighting_scheme
                ),
                finkelstein_schafer_method=finkelstein_schafer_method,
                meteorological_time_series=meteorological_time_series,
                data_variables=data_variables,
                verbose=verbose,
            )

    fixed_sources = resolve_fixed_tmy_sources(
        meteorological_time_series,
        temperature_series=temperature_series,
        relative_humidity_series=relative_humidity_series,
        dew_point_temperature_series=dew_point_temperature_series,
        global_horizontal_irradiance_series=global_horizontal_irradiance_series,
        direct_horizontal_irradiance_series=direct_horizontal_irradiance_series,
        wind_speed_series=wind_speed_series,
        wind_direction_series=wind_direction_series,
        surface_pressure_series=surface_pressure_series,
        surface_thermal_radiation_series=surface_thermal_radiation_series,
        longitude=longitude_degrees,
        latitude=latitude_degrees,
        elevation=elevation,
        timestamps=timestamps,
        start_time=None,
        end_time=None,
        neighbor_lookup=neighbor_lookup,
        tolerance=tolerance,
        mask_and_scale=mask_and_scale,
        in_memory=in_memory,
        verbose=verbose,
        frequency=frequency,
        log=log,
    )
    selection_results = tmy_results
    published, dni_conversion_details, solar_altitude_radians = attach_fixed_tmy_output(
        selection_results,
        fixed_sources,
        longitude=longitude_degrees,
        latitude=latitude_degrees,
        elevation=elevation,
    )
    epw_results = dict(selection_results)
    epw_results.update(published)
    humidity = MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY
    if humidity not in epw_results and humidity in fixed_sources:
        template = next(iter(selection_results.values()))
        epw_results[humidity] = {
            TMY_COLUMN_NAME: name_tmy_series(
                assemble_on_typical_months(fixed_sources[humidity], template),
                humidity.value,
            ),
            TYPICAL_MONTHS_COLUMN_NAME: template[TYPICAL_MONTHS_COLUMN_NAME],
            SOURCE_YEARS_COLUMN_NAME: template[SOURCE_YEARS_COLUMN_NAME],
        }
    # Always: ISO 15927-4 stage (b) join smoothing (8 h + 8 h). Solar skipped.
    epw_results = smooth_tmy_statistics_by_variable(epw_results)
    published = {
        variable: epw_results[variable]
        for variable in published
        if variable in epw_results
    }
    selection_results = {
        variable: epw_results[variable]
        for variable in selection_results
        if variable in epw_results
    }
    tmy_results = published
    summary_results = tmy_series_for_verbosity(
        verbose,
        published,
        selection_results,
    )
    hourly_results = tmy_hourly_series_for_verbosity(
        verbose,
        published,
        selection_results,
        dni_conversion_details=dni_conversion_details,
    )
    hourly_solar_altitude = (
        solar_altitude_radians if verbose >= SOLAR_ALTITUDE_VERBOSITY else None
    )

    longitude = convert_float_to_degrees_if_requested(longitude, angle_output_units)
    latitude = convert_float_to_degrees_if_requested(latitude, angle_output_units)

    resolved_irradiance_time_offset = resolve_time_offset_hours(
        time_offset_data,
        longitude=longitude_degrees,
        latitude=latitude_degrees,
    )

    if quick_response_code.value != QuickResponseCode.NoneValue:
        from pvgis.cli.print.qr import print_quick_response_code_tmy
        from pvgis.core.hashing import generate_hash

        reference_statistics = next(iter(tmy_results.values()))
        source_years = reference_statistics[SOURCE_YEARS_COLUMN_NAME]
        qr_fingerprint = generate_hash(
            {
                meteorological_variable.value: (
                    tmy_results[meteorological_variable][TMY_COLUMN_NAME].to_dict()
                )
                for meteorological_variable in tmy_results
            }
        )

        print_quick_response_code_tmy(
            source_years=source_years,
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            weighting_scheme=weighting_scheme,
            algorithm=finkelstein_schafer_method.value,
            fingerprint=qr_fingerprint,
            rounding_places=(
                rounding_places
                if rounding_places is not None
                else ROUNDING_PLACES_DEFAULT
            ),
            output_type=quick_response_code,
        )
        return

    if not quiet:
        print_tmy_location_and_time(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            rounding_places=rounding_places,
            start_time=start_time,
            end_time=end_time,
            timestamps=timestamps,
            irradiance_time_offset=resolved_irradiance_time_offset,
            weighting_scheme=weighting_scheme,
            finkelstein_schafer_method=finkelstein_schafer_method.value,
            meteorological_variables=meteorological_variables,
            timezone=timezone,
            statistics_by_variable=tmy_results,
        )
        print_tmy_summary(
            summary_results,
            rounding_places=rounding_places,
        )
        if verbose > 0:
            print_tmy_verbose(
                hourly_results,
                longitude=longitude,
                latitude=latitude,
                rounding_places=rounding_places,
                index=index,
                timezone=timezone,
                solar_altitude_radians=hourly_solar_altitude,
                angle_output_units=angle_output_units,
            )

    if statistics:
        from rich.columns import Columns
        from rich.console import Console

        from pvgis.cli.print.series import print_series_statistics

        statistics_panels = []
        for meteorological_variable in tmy_results:
            tmy_series = tmy_results[meteorological_variable][TMY_COLUMN_NAME]
            statistics_panels.append(
                print_series_statistics(
                    data_array=tmy_series.values,
                    timestamps=tmy_source_year_timestamps(tmy_series),
                    data_units=tmy_variable_unit(meteorological_variable),
                    groupby=groupby,
                    title=(
                        "Typical Meteorological Year "
                        f"({_tmy_hourly_series_display_name(meteorological_variable)})"
                    ),
                    rounding_places=rounding_places,
                    return_panel=True,
                )
            )
        Console().print(Columns(statistics_panels))

    if uniplot:
        uniplot_tmy_series(
            hourly_results,
            terminal_width_fraction=terminal_width_fraction,
            solar_altitude_radians=hourly_solar_altitude,
            angle_output_units=angle_output_units,
        )

    if plot_statistic:
        selected_statistics = select_tmy_models(
            enum_type=TMYStatisticModel,
            models=plot_statistic,
        )
        if TMYStatisticModel.tmy in selected_statistics:
            plot_tmy_year_results(
                tmy_results,
                weighting_scheme=weighting_scheme,
                limit_x_axis_to_tmy_extent=limit_x_axis_to_tmy_extent,
                show_input_series=show_input_series,
                show_legend=show_legend,
                plot_output_dir=plot_output_dir,
                quiet=quiet,
            )

        additional_statistics = [
            statistic
            for statistic in selected_statistics
            if statistic != TMYStatisticModel.tmy
        ]
        if additional_statistics:
            plot_tmy_statistic_results(
                {
                    meteorological_variable: selection_results[meteorological_variable]
                    for meteorological_variable in meteorological_variables
                    if meteorological_variable in selection_results
                },
                additional_statistics,
                weighting_scheme=weighting_scheme,
                plot_output_dir=plot_output_dir,
                quiet=quiet,
            )

    if fingerprint:
        from pvgis.cli.print.fingerprint import print_finger_hash
        from pvgis.constants import FINGERPRINT_COLUMN_NAME
        from pvgis.core.hashing import generate_hash

        print_finger_hash(
            dictionary={
                FINGERPRINT_COLUMN_NAME: generate_hash(
                    {
                        meteorological_variable.value: (
                            tmy_results[meteorological_variable][
                                TMY_COLUMN_NAME
                            ].to_dict()
                        )
                        for meteorological_variable in tmy_results
                    }
                ),
            }
        )

    if metadata:
        from pvgis.cli.print.metadata import print_command_metadata

        print_command_metadata(context=ctx)

    if csv:
        selection_path, series_path = write_tmy_csv(
            hourly_results,
            csv,
            rounding_places=rounding_places,
            timezone=timezone,
            time_offset_hours=resolved_irradiance_time_offset,
            solar_altitude_radians=hourly_solar_altitude,
            angle_output_units=angle_output_units,
        )
        if not quiet:
            print(f"Wrote TMY [bold]{selection_path.resolve()}[/bold]")
            print(f"Wrote TMY time series [bold]{series_path.resolve()}[/bold]")

    if epw:
        dew_point_series_path = (
            dew_point_temperature_series
            if isinstance(dew_point_temperature_series, Path)
            else None
        )
        epw_input_series = build_epw_input_hourly_series(
            meteorological_time_series=meteorological_time_series,
            global_horizontal_irradiance_series=global_horizontal_irradiance_series,
            direct_horizontal_irradiance_series=direct_horizontal_irradiance_series,
            dew_point_temperature_series=dew_point_series_path,
            surface_thermal_radiation_series=surface_thermal_radiation_series,
            surface_pressure_series=surface_pressure_series,
            longitude=longitude_degrees,
            latitude=latitude_degrees,
            elevation=elevation,
            timestamps=timestamps,
            start_time=None,
            end_time=None,
            neighbor_lookup=neighbor_lookup,
            tolerance=tolerance,
            mask_and_scale=mask_and_scale,
            in_memory=in_memory,
            verbose=verbose,
            log=log,
        )
        # EPW always uses the location local standard-time zone.
        epw_timezone_offset = calculate_standard_timezone_offset_from_location(
            longitude=longitude_degrees,
            latitude=latitude_degrees,
            reference_year=(
                int(Timestamp(start_time).year)
                if start_time is not None
                else int(timestamps[0].year)
            ),
        )
        epw_path = write_tmy_epw(
            epw_results,
            epw,
            longitude=longitude_degrees,
            latitude=latitude_degrees,
            elevation=elevation,
            timezone_offset=epw_timezone_offset,
            irradiance_time_offset=resolved_irradiance_time_offset,
            solar_time_includes_offset=True,
            legacy_beam_is_horizontal=False,
            input_hourly_series=epw_input_series,
        )
        if not quiet:
            print(f"Wrote TMY EPW [bold]{epw_path.resolve()}[/bold]")
