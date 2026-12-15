"""Hourly photovoltaic-battery balance for multiple solar surfaces.

Canonical command: ``pvgis power series multiple-surfaces-with-battery``
(energy: ``pvgis energy summary multiple-surfaces-with-battery``).
Sibling of ``series battery`` / ``series multiple-surfaces``.
``--surface-orientation``, ``--surface-tilt``, and
``--peak-power`` are comma-separated lists of equal length; PV is summed
before the battery solve. Default ``--photovoltaic-model`` is ``pvgis``.
Tracking requires pvgis (error with simplified). Bifacial requires pvgis
(simplified warns and ignores it).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Annotated, List, Literal
from zoneinfo import ZoneInfo

import numpy as np
import typer
from pandas import DatetimeIndex, Timestamp
from xarray import DataArray

from pvgis import (
    LinkeTurbidityFactor,
    SpectralFactorSeries,
    TemperatureSeries,
    WindSpeedSeries,
)
from pvgis.api.irradiance.diffuse.horizontal_from_sarah import (
    read_horizontal_irradiance_components_from_sarah,
)
from pvgis.api.irradiance.models import (
    MethodForInexactMatches,
    ModuleTemperatureAlgorithm,
)
from pvgis.api.performance.models import PhotovoltaicModulePerformanceModel
from pvgis.api.position.models import (
    SHADING_STATE_DEFAULT,
    SOLAR_POSITION_ALGORITHM_DEFAULT,
    SOLAR_TIME_ALGORITHM_DEFAULT,
    SUN_HORIZON_POSITION_DEFAULT,
    ShadingModel,
    ShadingState,
    SolarIncidenceModel,
    SolarPositionModel,
    SolarTimeModel,
    SunHorizonPositionModel,
)
from pvgis.api.power.battery import (
    BatteryModel,
    BatteryType,
    ConsumptionAlignment,
    PhotovoltaicModel,
    _hourly_timestamps_covering,
    calculate_multiple_surfaces_battery_performance,
)
from pvgis.api.power.photovoltaic_module import (
    PhotovoltaicModuleModel,
    PhotovoltaicModuleType,
)
from pvgis.api.series.direct_horizontal_irradiance import (
    get_direct_horizontal_irradiance_series,
)
from pvgis.api.series.global_horizontal_irradiance import (
    get_global_horizontal_irradiance_series,
)
from pvgis.api.series.time_series import get_time_series
from pvgis.api.utilities.conversions import convert_float_to_degrees_if_requested
from pvgis.cli.power.photovoltaic_battery import (
    _emit_battery_cli_output,
    _series_from_constant_or_path,
)
from pvgis.cli.print.qr import QuickResponseCode
from pvgis.cli.rich_help_panel_names import rich_help_panel_plotting
from pvgis.cli.typer.albedo import typer_option_albedo
from pvgis.cli.typer.data_processing import (
    typer_option_array_backend,
    typer_option_dtype,
    typer_option_multi_thread,
)
from pvgis.cli.typer.earth_orbit import (
    typer_option_eccentricity_correction_factor,
    typer_option_perigee_offset,
    typer_option_solar_constant,
)
from pvgis.cli.typer.efficiency import (
    typer_option_efficiency,
    typer_option_module_temperature_algorithm,
    typer_option_pv_power_algorithm,
    typer_option_system_efficiency,
)
from pvgis.cli.typer.irradiance import (
    typer_option_apply_reflectivity_factor,
    typer_option_direct_horizontal_irradiance,
    typer_option_global_horizontal_irradiance,
)
from pvgis.cli.typer.linke_turbidity import (
    typer_option_linke_turbidity_factor_series,
)
from pvgis.cli.typer.location import (
    typer_argument_elevation,
    typer_argument_latitude,
    typer_argument_longitude,
)
from pvgis.cli.typer.log import typer_option_log
from pvgis.cli.typer.battery import (
    typer_option_battery_cutoff,
    typer_option_battery_model,
    typer_option_battery_size,
    typer_option_battery_type,
    typer_option_consumption_alignment,
    consumption_from_option,
    resource_group_name,
    typer_option_consumption,
    typer_option_photovoltaic_model,
)
from pvgis.cli.typer.output import (
    typer_option_angle_output_units,
    typer_option_command_metadata,
    typer_option_csv,
    typer_option_fingerprint,
    typer_option_index,
    typer_option_quick_response,
    typer_option_rounding_places,
)
from pvgis.cli.typer.photovoltaic import (
    typer_option_bifacialy_factor,
    typer_option_module_height,
    typer_option_module_length,
    typer_option_photovoltaic_module_model,
    typer_option_photovoltaic_module_peak_power_list,
    typer_option_photovoltaic_module_type,
)
from pvgis.cli.typer.plot import typer_option_uniplot_terminal_width
from pvgis.cli.typer.position import (
    typer_option_solar_incidence_model,
    typer_option_solar_position_model,
    typer_option_sun_horizon_position,
    typer_option_surface_orientation_multi,
    typer_option_surface_tilt_multi,
    typer_option_zero_negative_solar_incidence_angle,
)
from pvgis.cli.typer.refraction import (
    typer_option_apply_atmospheric_refraction,
    typer_option_refracted_solar_zenith,
)
from pvgis.cli.typer.shading import (
    typer_option_horizon_profile,
    typer_option_shading_model,
    typer_option_shading_state,
)
from pvgis.cli.typer.spectral_factor import typer_argument_spectral_factor_series
from pvgis.cli.typer.statistics import (
    typer_option_analysis,
    typer_option_groupby,
    typer_option_statistics,
)
from pvgis.cli.typer.temperature import typer_argument_temperature_series
from pvgis.cli.typer.time_series import (
    typer_option_in_memory,
    typer_option_mask_and_scale,
    typer_option_nearest_neighbor_lookup,
    typer_option_tolerance,
)
from pvgis.cli.typer.timestamps import (
    typer_argument_timestamps,
    typer_option_end_time,
    typer_option_frequency,
    typer_option_periods,
    typer_option_random_timestamps,
    typer_option_start_time,
    typer_option_time_offset_data,
    typer_option_timezone,
)
from pvgis.cli.typer.timing import typer_option_solar_time_model
from pvgis.cli.typer.verbosity import typer_option_quiet, typer_option_verbose
from pvgis.cli.typer.wind_speed import typer_argument_wind_speed_series
from pvgis.constants import (
    PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE,
    ALBEDO_DEFAULT,
    ANALYSIS_FLAG_DEFAULT,
    ARRAY_BACKEND_DEFAULT,
    ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    BIFACIALY_FACTOR_DEFAULT,
    CSV_PATH_DEFAULT,
    DATA_TYPE_DEFAULT,
    DEGREES,
    DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    ECCENTRICITY_CORRECTION_FACTOR,
    EFFICIENCY_FACTOR_DEFAULT,
    FINGERPRINT_FLAG_DEFAULT,
    GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    GROUPBY_DEFAULT,
    INDEX_IN_TABLE_OUTPUT_FLAG_DEFAULT,
    IN_MEMORY_FLAG_DEFAULT,
    LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    LOG_LEVEL_DEFAULT,
    MASK_AND_SCALE_FLAG_DEFAULT,
    METADATA_FLAG_DEFAULT,
    MODULE_HEIGHT_DEFAULT,
    MODULE_LENGTH_DEFAULT,
    MULTI_THREAD_FLAG_DEFAULT,
    NEIGHBOR_LOOKUP_DEFAULT,
    PERIGEE_OFFSET,
    PHOTOVOLTAIC_MODULE_DEFAULT,
    QUIET_FLAG_DEFAULT,
    RADIANS,
    RANDOM_TIMESTAMPS_FLAG_DEFAULT,
    REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    ROUNDING_PLACES_DEFAULT,
    SOLAR_CONSTANT,
    SPECTRAL_FACTOR_DEFAULT,
    STATISTICS_FLAG_DEFAULT,
    SURFACE_ORIENTATION_DEFAULT,
    SURFACE_TILT_DEFAULT,
    SYSTEM_EFFICIENCY_BATTERY_DEFAULT,
    TEMPERATURE_DEFAULT,
    TERMINAL_WIDTH_FRACTION,
    TOLERANCE_DEFAULT,
    UNIPLOT_FLAG_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
    WIND_SPEED_DEFAULT,
    ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
)


def multiple_surfaces_battery(
    ctx: typer.Context,
    longitude: Annotated[float, typer_argument_longitude] = 0.0,
    latitude: Annotated[float, typer_argument_latitude] = 45.0,
    elevation: Annotated[float, typer_argument_elevation] = 100.0,
    surface_orientation: Annotated[
        list | None, typer_option_surface_orientation_multi
    ] = [float(SURFACE_ORIENTATION_DEFAULT)],
    surface_tilt: Annotated[list | None, typer_option_surface_tilt_multi] = [
        float(SURFACE_TILT_DEFAULT)
    ],
    angle_output_units: Annotated[
        str, typer_option_angle_output_units
    ] = RADIANS,
    timestamps: Annotated[DatetimeIndex | None, typer_argument_timestamps] = str(
        Timestamp.now()
    ),
    photovoltaic_model: Annotated[
        PhotovoltaicModel, typer_option_photovoltaic_model
    ] = PhotovoltaicModel.pvgis,
    battery_model: Annotated[
        BatteryModel, typer_option_battery_model
    ] = BatteryModel.simple,
    battery_type: Annotated[
        BatteryType, typer_option_battery_type
    ] = BatteryType.li_ion_12v,
    consumption_alignment: Annotated[
        ConsumptionAlignment, typer_option_consumption_alignment
    ] = ConsumptionAlignment.timezone,
    battery_size: Annotated[float, typer_option_battery_size] = 1000.0,
    battery_cutoff: Annotated[float, typer_option_battery_cutoff] = 0.0,
    consumption: Annotated[str, typer_option_consumption] = "1000",
    timezone: Annotated[ZoneInfo | None, typer_option_timezone] = None,
    start_time: Annotated[datetime | None, typer_option_start_time] = None,
    periods: Annotated[int | None, typer_option_periods] = None,
    frequency: Annotated[str | None, typer_option_frequency] = None,
    end_time: Annotated[datetime | None, typer_option_end_time] = None,
    time_offset_data: Annotated[
        object, typer_option_time_offset_data
    ] = None,  # Used by a callback function
    random_timestamps: Annotated[
        bool, typer_option_random_timestamps
    ] = RANDOM_TIMESTAMPS_FLAG_DEFAULT,
    global_horizontal_irradiance: Annotated[
        Path | None, typer_option_global_horizontal_irradiance
    ] = None,
    direct_horizontal_irradiance: Annotated[
        Path | None, typer_option_direct_horizontal_irradiance
    ] = None,
    spectral_factor_series: Annotated[
        SpectralFactorSeries, typer_argument_spectral_factor_series
    ] = SPECTRAL_FACTOR_DEFAULT,
    temperature_series: Annotated[
        TemperatureSeries, typer_argument_temperature_series
    ] = TEMPERATURE_DEFAULT,
    wind_speed_series: Annotated[
        WindSpeedSeries, typer_argument_wind_speed_series
    ] = WIND_SPEED_DEFAULT,
    neighbor_lookup: Annotated[
        MethodForInexactMatches, typer_option_nearest_neighbor_lookup
    ] = NEIGHBOR_LOOKUP_DEFAULT,
    tolerance: Annotated[float | None, typer_option_tolerance] = TOLERANCE_DEFAULT,
    mask_and_scale: Annotated[
        bool, typer_option_mask_and_scale
    ] = MASK_AND_SCALE_FLAG_DEFAULT,
    in_memory: Annotated[bool, typer_option_in_memory] = IN_MEMORY_FLAG_DEFAULT,
    linke_turbidity_factor_series: Annotated[
        LinkeTurbidityFactor, typer_option_linke_turbidity_factor_series
    ] = LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    apply_atmospheric_refraction: Annotated[
        bool, typer_option_apply_atmospheric_refraction
    ] = ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    refracted_solar_zenith: Annotated[
        float | None, typer_option_refracted_solar_zenith
    ] = REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    albedo: Annotated[float | None, typer_option_albedo] = ALBEDO_DEFAULT,
    apply_reflectivity_factor: Annotated[
        bool | None, typer_option_apply_reflectivity_factor
    ] = None,
    solar_position_model: Annotated[
        SolarPositionModel, typer_option_solar_position_model
    ] = SOLAR_POSITION_ALGORITHM_DEFAULT,
    sun_horizon_position: Annotated[
        List[SunHorizonPositionModel], typer_option_sun_horizon_position
    ] = SUN_HORIZON_POSITION_DEFAULT,
    solar_incidence_model: Annotated[
        SolarIncidenceModel, typer_option_solar_incidence_model
    ] = SolarIncidenceModel.iqbal,
    zero_negative_solar_incidence_angle: Annotated[
        bool, typer_option_zero_negative_solar_incidence_angle
    ] = ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    solar_time_model: Annotated[
        SolarTimeModel, typer_option_solar_time_model
    ] = SOLAR_TIME_ALGORITHM_DEFAULT,
    solar_constant: Annotated[float, typer_option_solar_constant] = SOLAR_CONSTANT,
    perigee_offset: Annotated[float, typer_option_perigee_offset] = PERIGEE_OFFSET,
    eccentricity_correction_factor: Annotated[
        float, typer_option_eccentricity_correction_factor
    ] = ECCENTRICITY_CORRECTION_FACTOR,
    horizon_profile: Annotated[DataArray | None, typer_option_horizon_profile] = None,
    shading_model: Annotated[
        ShadingModel, typer_option_shading_model
    ] = ShadingModel.pvgis,
    shading_states: Annotated[
        List[ShadingState], typer_option_shading_state
    ] = SHADING_STATE_DEFAULT,
    photovoltaic_module: Annotated[
        PhotovoltaicModuleModel, typer_option_photovoltaic_module_model
    ] = PHOTOVOLTAIC_MODULE_DEFAULT,
    photovoltaic_module_type: Annotated[
        PhotovoltaicModuleType, typer_option_photovoltaic_module_type
    ] = PhotovoltaicModuleType.Monofacial,
    module_height: Annotated[float, typer_option_module_height] = MODULE_HEIGHT_DEFAULT,
    module_length: Annotated[float, typer_option_module_length] = MODULE_LENGTH_DEFAULT,
    bifacialy_factor: Annotated[
        float, typer_option_bifacialy_factor
    ] = BIFACIALY_FACTOR_DEFAULT,
    peak_power: Annotated[list, typer_option_photovoltaic_module_peak_power_list] = [
        1.0
    ],
    system_efficiency: Annotated[
        float | None, typer_option_system_efficiency
    ] = SYSTEM_EFFICIENCY_BATTERY_DEFAULT,
    power_model: Annotated[
        PhotovoltaicModulePerformanceModel, typer_option_pv_power_algorithm
    ] = PhotovoltaicModulePerformanceModel.king,
    temperature_model: Annotated[
        ModuleTemperatureAlgorithm, typer_option_module_temperature_algorithm
    ] = ModuleTemperatureAlgorithm.faiman,
    efficiency: Annotated[
        float | None, typer_option_efficiency
    ] = EFFICIENCY_FACTOR_DEFAULT,
    dtype: Annotated[str, typer_option_dtype] = DATA_TYPE_DEFAULT,
    array_backend: Annotated[str, typer_option_array_backend] = ARRAY_BACKEND_DEFAULT,
    multi_thread: Annotated[
        bool, typer_option_multi_thread
    ] = MULTI_THREAD_FLAG_DEFAULT,
    rounding_places: Annotated[
        int, typer_option_rounding_places
    ] = ROUNDING_PLACES_DEFAULT,
    analysis: Annotated[bool, typer_option_analysis] = ANALYSIS_FLAG_DEFAULT,
    statistics: Annotated[bool, typer_option_statistics] = STATISTICS_FLAG_DEFAULT,
    groupby: Annotated[str | None, typer_option_groupby] = GROUPBY_DEFAULT,
    csv: Annotated[Path, typer_option_csv] = CSV_PATH_DEFAULT,
    uniplot: Annotated[
        bool,
        typer.Option(
            "--uniplot/--no-uniplot",
            help=(
                "Plot photovoltaic power, tracked poses (when "
                "--mounting Tracking), and state-of-charge in the terminal"
            ),
            rich_help_panel=rich_help_panel_plotting,
        ),
    ] = UNIPLOT_FLAG_DEFAULT,
    terminal_width_fraction: Annotated[
        float, typer_option_uniplot_terminal_width
    ] = TERMINAL_WIDTH_FRACTION,
    verbose: Annotated[int, typer_option_verbose] = VERBOSE_LEVEL_DEFAULT,
    index: Annotated[bool, typer_option_index] = INDEX_IN_TABLE_OUTPUT_FLAG_DEFAULT,
    quiet: Annotated[bool, typer_option_quiet] = QUIET_FLAG_DEFAULT,
    log: Annotated[int, typer_option_log] = LOG_LEVEL_DEFAULT,
    fingerprint: Annotated[bool, typer_option_fingerprint] = FINGERPRINT_FLAG_DEFAULT,
    metadata: Annotated[bool, typer_option_command_metadata] = METADATA_FLAG_DEFAULT,
    quick_response_code: Annotated[
        QuickResponseCode, typer_option_quick_response
    ] = QuickResponseCode.NoneValue,
):
    """Balance a battery against PV power summed over multiple surfaces.

    Same as ``battery``, except ``--surface-orientation``, ``--surface-tilt``,
    and ``--peak-power`` are comma-separated lists of equal length.
    """
    from click.core import ParameterSource

    from pvgis.api.datetime.time_offset import resolve_time_offset_hours

    if (
        photovoltaic_model == PhotovoltaicModel.simplified
        and battery_model != BatteryModel.coupled_iv
        and (global_horizontal_irradiance is None)
        != (direct_horizontal_irradiance is None)
    ):
        raise typer.BadParameter(
            "Simplified requires both --global-horizontal-irradiance "
            "and --direct-horizontal-irradiance."
        )

    output: Literal["series", "summary"] = (
        "summary" if resource_group_name(ctx) == "energy" else "series"
    )
    if (
        output == "summary"
        and ctx.get_parameter_source("analysis") != ParameterSource.COMMANDLINE
    ):
        analysis = True
    if analysis:
        verbose = max(verbose, PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE)

    irradiance_series = global_horizontal_irradiance
    direct_series = direct_horizontal_irradiance
    if (
        isinstance(global_horizontal_irradiance, (str, Path))
        and isinstance(direct_horizontal_irradiance, (str, Path))
        and Path(global_horizontal_irradiance).exists()
        and Path(direct_horizontal_irradiance).exists()
    ):
        if photovoltaic_model == PhotovoltaicModel.simplified and (
            timestamps is None or len(timestamps) < 24
        ):
            from pvgis.api.series.select import select_time_series

            selected = select_time_series(
                time_series=global_horizontal_irradiance,
                longitude=convert_float_to_degrees_if_requested(longitude, DEGREES),
                latitude=convert_float_to_degrees_if_requested(latitude, DEGREES),
                timestamps=None,
                neighbor_lookup=neighbor_lookup,
                tolerance=tolerance,
                mask_and_scale=mask_and_scale,
                in_memory=in_memory,
                verbose=verbose,
                log=log,
            )
            timestamps = DatetimeIndex(selected.get_index("time"))
        horizontal_irradiance_components = (
            read_horizontal_irradiance_components_from_sarah(
                shortwave=global_horizontal_irradiance,
                direct=direct_horizontal_irradiance,
                longitude=convert_float_to_degrees_if_requested(longitude, DEGREES),
                latitude=convert_float_to_degrees_if_requested(latitude, DEGREES),
                timestamps=timestamps,
                neighbor_lookup=neighbor_lookup,
                tolerance=tolerance,
                mask_and_scale=mask_and_scale,
                in_memory=in_memory,
                multi_thread=multi_thread,
                verbose=verbose,
                log=log,
            )
        )
        irradiance_series = horizontal_irradiance_components[
            GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME
        ]
        direct_series = horizontal_irradiance_components[
            DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME
        ]
    else:
        if isinstance(global_horizontal_irradiance, Path):
            if global_horizontal_irradiance.exists():
                use_full_series = (
                    photovoltaic_model == PhotovoltaicModel.simplified
                    and (timestamps is None or len(timestamps) < 24)
                )
                if use_full_series:
                    from pvgis.api.series.select import select_time_series

                    selected = select_time_series(
                        time_series=global_horizontal_irradiance,
                        longitude=convert_float_to_degrees_if_requested(
                            longitude, DEGREES
                        ),
                        latitude=convert_float_to_degrees_if_requested(
                            latitude, DEGREES
                        ),
                        timestamps=None,
                        neighbor_lookup=neighbor_lookup,
                        tolerance=tolerance,
                        mask_and_scale=mask_and_scale,
                        in_memory=in_memory,
                        verbose=verbose,
                        log=log,
                    )
                    irradiance_series = np.asarray(
                        selected.to_numpy(), dtype=dtype
                    ).reshape(-1)
                    timestamps = DatetimeIndex(selected.get_index("time"))
                else:
                    irradiance_series = get_global_horizontal_irradiance_series(
                        longitude=longitude,
                        latitude=latitude,
                        timestamps=timestamps,
                        global_horizontal_irradiance_series=global_horizontal_irradiance,
                        neighbor_lookup=neighbor_lookup,
                        tolerance=tolerance,
                        mask_and_scale=mask_and_scale,
                        in_memory=in_memory,
                        dtype=dtype,
                        array_backend=array_backend,
                        multi_thread=multi_thread,
                        verbose=verbose,
                        log=log,
                    )
            else:
                # Constant or comma-separated hourly values for the simple model.
                irradiance_series = _series_from_constant_or_path(
                    str(global_horizontal_irradiance)
                )
        if isinstance(direct_horizontal_irradiance, Path) and (
            direct_horizontal_irradiance.exists()
        ):
            direct_series = get_direct_horizontal_irradiance_series(
                longitude=longitude,
                latitude=latitude,
                timestamps=timestamps,
                direct_horizontal_irradiance_series=direct_horizontal_irradiance,
                neighbor_lookup=neighbor_lookup,
                tolerance=tolerance,
                mask_and_scale=mask_and_scale,
                in_memory=in_memory,
                dtype=dtype,
                array_backend=array_backend,
                multi_thread=multi_thread,
                verbose=verbose,
                log=log,
            )
        elif isinstance(direct_horizontal_irradiance, (str, Path)):
            direct_series = _series_from_constant_or_path(
                str(direct_horizontal_irradiance)
            )

    temperature_series, wind_speed_series, spectral_factor_series = get_time_series(
        temperature_series=temperature_series,
        wind_speed_series=wind_speed_series,
        spectral_factor_series=spectral_factor_series,
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        neighbor_lookup=neighbor_lookup,
        tolerance=tolerance,
        mask_and_scale=mask_and_scale,
        in_memory=in_memory,
        dtype=dtype,
        array_backend=array_backend,
        multi_thread=multi_thread,
        verbose=verbose,
        log=log,
    )

    orientation = (
        surface_orientation.value
        if hasattr(surface_orientation, "value")
        else surface_orientation
    )
    tilt = surface_tilt.value if hasattr(surface_tilt, "value") else surface_tilt

    result = calculate_multiple_surfaces_battery_performance(
        photovoltaic_model=photovoltaic_model,
        battery_model=battery_model,
        battery_type=battery_type,
        consumption_alignment=consumption_alignment,
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        surface_orientation=orientation,
        surface_tilt=tilt,
        timestamps=timestamps,
        timezone=timezone,
        global_horizontal_irradiance=irradiance_series,
        direct_horizontal_irradiance=direct_series,
        spectral_factor_series=spectral_factor_series,
        temperature_series=temperature_series,
        wind_speed_series=wind_speed_series,
        linke_turbidity_factor_series=linke_turbidity_factor_series,
        apply_atmospheric_refraction=apply_atmospheric_refraction,
        refracted_solar_zenith=refracted_solar_zenith,
        albedo=albedo,
        apply_reflectivity_factor=apply_reflectivity_factor,
        solar_position_model=solar_position_model,
        sun_horizon_position=sun_horizon_position,
        solar_incidence_model=solar_incidence_model,
        zero_negative_solar_incidence_angle=zero_negative_solar_incidence_angle,
        solar_time_model=solar_time_model,
        solar_constant=solar_constant,
        perigee_offset=perigee_offset,
        eccentricity_correction_factor=eccentricity_correction_factor,
        horizon_profile=horizon_profile,
        shading_model=shading_model,
        shading_states=shading_states,
        angle_output_units=angle_output_units,
        photovoltaic_module_type=photovoltaic_module_type,
        bifacialy_factor=bifacialy_factor,
        module_height=module_height,
        module_length=module_length,
        photovoltaic_module=photovoltaic_module,
        peak_power=peak_power,
        system_efficiency=system_efficiency,
        power_model=power_model,
        temperature_model=temperature_model,
        efficiency=efficiency,
        battery_capacity_wh=battery_size,
        cutoff_percent=battery_cutoff,
        consumption=consumption_from_option(consumption),
        dtype=dtype,
        array_backend=array_backend,
        multi_thread=multi_thread,
        verbose=verbose,
        log=log,
    )
    series_size = int(np.asarray(result.value).size)
    if timestamps is None or len(timestamps) != series_size:
        timestamps = _hourly_timestamps_covering(
            timestamps if timestamps is not None else DatetimeIndex([]),
            series_size,
        )
    plot_orientation = orientation[0] if orientation else orientation
    plot_tilt = tilt[0] if tilt else tilt
    time_offset_hours = resolve_time_offset_hours(
        time_offset_data,
        longitude=longitude,
        latitude=latitude,
    )
    _emit_battery_cli_output(
        ctx=ctx,
        power=result,
        timestamps=timestamps,
        longitude=convert_float_to_degrees_if_requested(
            longitude, angle_output_units
        ),
        latitude=convert_float_to_degrees_if_requested(
            latitude, angle_output_units
        ),
        elevation=elevation,
        surface_orientation=plot_orientation,
        surface_tilt=plot_tilt,
        photovoltaic_model=photovoltaic_model,
        battery_model=battery_model,
        battery_type=battery_type,
        output=output,
        quiet=quiet,
        verbose=verbose,
        rounding_places=rounding_places,
        analysis=analysis,
        statistics=statistics,
        groupby=groupby,
        uniplot=uniplot,
        terminal_width_fraction=terminal_width_fraction,
        fingerprint=fingerprint,
        metadata=metadata,
        quick_response_code=quick_response_code,
        csv=csv,
        index=index,
        timezone=timezone,
        time_offset_hours=time_offset_hours,
        angle_output_units=angle_output_units,
    )
