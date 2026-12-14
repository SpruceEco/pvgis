"""
CLI module to calculate the photovoltaic power output over a
location for a period in time.
"""

from datetime import datetime
from math import pi
from pathlib import Path
from typing import Annotated, List
from zoneinfo import ZoneInfo

import typer
from pandas import DatetimeIndex, Timestamp
from rich import print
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
    SunHorizonPositionModel,
    SolarTimeModel,
)
from pvgis.api.power.photovoltaic import (
    calculate_photovoltaic_power_output_series,
)
from pvgis.api.power.photovoltaic_module import (
    PhotovoltaicModuleType,
    PhotovoltaicModuleModel,
)
from pvgis.api.series.time_series import get_time_series
from pvgis.api.utilities.conversions import (
    convert_float_to_degrees_if_requested,
    round_float_values,
)
from pvgis.cli.print.qr import QuickResponseCode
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
    typer_option_photovoltaic_module_type,
    typer_option_photovoltaic_module_model,
    typer_option_photovoltaic_module_peak_power,
    typer_option_module_height,
    typer_option_module_length,
    typer_option_bifacialy_factor,
)
from pvgis.cli.typer.plot import (
    typer_option_uniplot,
    typer_option_uniplot_terminal_width,
)
from pvgis.api.surface.mounting import MountingType, TrackingType
from pvgis.api.surface.parameter_models import (
    SurfacePositionOptimizerMethod,
    SurfacePositionOptimizerMode,
)
from pvgis.api.surface.resolve import resolve_surface_geometry
from pvgis.cli.typer.mounting import (
    MOUNTING_DEFAULT,
    OPTIMISE_DEFAULT,
    OPTIMISER_METHOD_DEFAULT,
    TRACKING_TYPE_DEFAULT,
    typer_option_mounting,
    typer_option_optimise,
    typer_option_optimiser_method,
    typer_option_tracking_type,
)
from pvgis.cli.typer.position import (
    typer_argument_surface_orientation,
    typer_argument_surface_tilt,
    typer_option_solar_incidence_model,
    typer_option_solar_position_model,
    typer_option_sun_horizon_position,
    typer_option_zero_negative_solar_incidence_angle,
)
from pvgis.cli.typer.shading import (
    typer_option_horizon_profile,
    typer_option_shading_model,
    typer_option_shading_state,
)
from pvgis.cli.typer.profiling import typer_option_profiling
from pvgis.cli.typer.refraction import (
    typer_option_apply_atmospheric_refraction,
    typer_option_refracted_solar_zenith,
)
from pvgis.cli.typer.spectral_factor import (
    typer_argument_spectral_factor_series,
)
from pvgis.cli.typer.statistics import (
    typer_option_groupby,
    typer_option_nomenclature,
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
    typer_option_time_offset_data,
    typer_option_frequency,
    typer_option_periods,
    typer_option_random_timestamps,
    typer_option_start_time,
    typer_option_timezone,
)
from pvgis.cli.typer.timing import typer_option_solar_time_model
from pvgis.cli.typer.verbosity import typer_option_quiet, typer_option_verbose
from pvgis.cli.typer.wind_speed import typer_argument_wind_speed_series
from pvgis.cli.typer.validate_output import typer_option_validate_output
from pvgis.constants import (
    ALBEDO_DEFAULT,
    ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
    ARRAY_BACKEND_DEFAULT,
    ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    CSV_PATH_DEFAULT,
    DATA_TYPE_DEFAULT,
    DEGREES,
    DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    DO_NOT_ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    ECCENTRICITY_CORRECTION_FACTOR,
    EFFICIENCY_FACTOR_DEFAULT,
    FINGERPRINT_FLAG_DEFAULT,
    GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    GROUPBY_DEFAULT,
    IN_MEMORY_FLAG_DEFAULT,
    INDEX_IN_TABLE_OUTPUT_FLAG_DEFAULT,
    LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    LOG_LEVEL_DEFAULT,
    MASK_AND_SCALE_FLAG_DEFAULT,
    METADATA_FLAG_DEFAULT,
    MULTI_THREAD_FLAG_DEFAULT,
    NEIGHBOR_LOOKUP_DEFAULT,
    NOMENCLATURE_FLAG_DEFAULT,
    PERIGEE_OFFSET,
    PHOTOVOLTAIC_MODULE_DEFAULT,
    PHOTOVOLTAIC_MODULE_TYPE_NAME,
    PHOTOVOLTAIC_POWER_NAME,
    POWER_UNIT,
    QUIET_FLAG_DEFAULT,
    RADIANS,
    RANDOM_TIMESTAMPS_FLAG_DEFAULT,
    REAR_SIDE_EFFICIENCY_FACTOR_DEFAULT,
    REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    ROUNDING_PLACES_DEFAULT,
    SOLAR_CONSTANT,
    SPECTRAL_FACTOR_DEFAULT,
    STATISTICS_FLAG_DEFAULT,
    SURFACE_ORIENTATION_DEFAULT,
    SURFACE_TILT_DEFAULT,
    SYSTEM_EFFICIENCY_DEFAULT,
    TEMPERATURE_DEFAULT,
    TERMINAL_WIDTH_FRACTION,
    TITLE_KEY_NAME,
    TOLERANCE_DEFAULT,
    UNIPLOT_FLAG_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
    WIND_SPEED_DEFAULT,
    ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    cPROFILE_FLAG_DEFAULT,
    VALIDATE_OUTPUT_DEFAULT,
    BIFACIALY_FACTOR_DEFAULT,
    MODULE_HEIGHT_DEFAULT,
    MODULE_LENGTH_DEFAULT,
    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
)
from pvgis.log import log_function_call, logger


@log_function_call
def photovoltaic_power_output_series(
    ctx: typer.Context,
    longitude: Annotated[float, typer_argument_longitude],
    latitude: Annotated[float, typer_argument_latitude],
    elevation: Annotated[float, typer_argument_elevation],
    surface_orientation: Annotated[
        float, typer_argument_surface_orientation
    ] = SURFACE_ORIENTATION_DEFAULT,
    surface_tilt: Annotated[float, typer_argument_surface_tilt] = SURFACE_TILT_DEFAULT,
    mounting: Annotated[MountingType, typer_option_mounting] = MOUNTING_DEFAULT,
    tracking_type: Annotated[
        TrackingType | None, typer_option_tracking_type
    ] = TRACKING_TYPE_DEFAULT,
    optimise: Annotated[
        SurfacePositionOptimizerMode | None, typer_option_optimise
    ] = OPTIMISE_DEFAULT,
    optimiser_method: Annotated[
        SurfacePositionOptimizerMethod, typer_option_optimiser_method
    ] = OPTIMISER_METHOD_DEFAULT,
    timestamps: Annotated[DatetimeIndex | None, typer_argument_timestamps] = str(
        Timestamp.now()
    ),
    timezone: Annotated[ZoneInfo | None, typer_option_timezone] = None,
    start_time: Annotated[
        datetime | None, typer_option_start_time
    ] = None,  # Used by a callback function
    periods: Annotated[
        int | None, typer_option_periods
    ] = None,  # Used by a callback function
    frequency: Annotated[
        str | None, typer_option_frequency
    ] = None,  # Used by a callback function
    end_time: Annotated[
        datetime | None, typer_option_end_time
    ] = None,  # Used by a callback function
    time_offset_data: Annotated[object, typer_option_time_offset_data] = None,  # Used by a callback function
    random_timestamps: Annotated[
        bool, typer_option_random_timestamps
    ] = RANDOM_TIMESTAMPS_FLAG_DEFAULT,  # Used by a callback function
    global_horizontal_irradiance: Annotated[
        Path | None, typer_option_global_horizontal_irradiance
    ] = None,
    direct_horizontal_irradiance: Annotated[
        Path | None, typer_option_direct_horizontal_irradiance
    ] = None,
    spectral_factor_series: Annotated[
        SpectralFactorSeries, typer_argument_spectral_factor_series
    ] = SPECTRAL_FACTOR_DEFAULT,  # Accept also list of float values ?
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
        bool, typer_option_apply_reflectivity_factor
    ] = ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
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
    ] = ShadingModel.pvgis,  # for performance analysis : should be one !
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
    peak_power: Annotated[float, typer_option_photovoltaic_module_peak_power] = 1,
    system_efficiency: Annotated[
        float | None, typer_option_system_efficiency
    ] = SYSTEM_EFFICIENCY_DEFAULT,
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
    angle_output_units: Annotated[str, typer_option_angle_output_units] = RADIANS,
    rounding_places: Annotated[
        int, typer_option_rounding_places
    ] = ROUNDING_PLACES_DEFAULT,
    statistics: Annotated[bool, typer_option_statistics] = STATISTICS_FLAG_DEFAULT,
    groupby: Annotated[str | None, typer_option_groupby] = GROUPBY_DEFAULT,
    nomenclature: Annotated[
        bool, typer_option_nomenclature
    ] = NOMENCLATURE_FLAG_DEFAULT,
    csv: Annotated[Path, typer_option_csv] = CSV_PATH_DEFAULT,
    uniplot: Annotated[bool, typer_option_uniplot] = UNIPLOT_FLAG_DEFAULT,
    terminal_width_fraction: Annotated[
        float, typer_option_uniplot_terminal_width
    ] = TERMINAL_WIDTH_FRACTION,
    resample_large_series: Annotated[bool, "Resample large time series?"] = False,
    validate_output: Annotated[
        bool, typer_option_validate_output
    ] = VALIDATE_OUTPUT_DEFAULT,
    verbose: Annotated[int, typer_option_verbose] = VERBOSE_LEVEL_DEFAULT,
    index: Annotated[bool, typer_option_index] = INDEX_IN_TABLE_OUTPUT_FLAG_DEFAULT,
    quiet: Annotated[bool, typer_option_quiet] = QUIET_FLAG_DEFAULT,
    log: Annotated[int, typer_option_log] = LOG_LEVEL_DEFAULT,
    fingerprint: Annotated[bool, typer_option_fingerprint] = FINGERPRINT_FLAG_DEFAULT,
    metadata: Annotated[bool, typer_option_command_metadata] = METADATA_FLAG_DEFAULT,
    quick_response_code: Annotated[
        QuickResponseCode, typer_option_quick_response
    ] = QuickResponseCode.NoneValue,
    profile: Annotated[bool, typer_option_profiling] = cPROFILE_FLAG_DEFAULT,
):
    """Estimate the photovoltaic power output for a location and a moment or period
    in time.

    Estimate the photovoltaic power over a time series or an arbitrarily
    aggregated energy production of a PV system connected to the electricity
    grid (without battery storage) based on broadband solar irradiance, ambient
    temperature and wind speed.

    Notes
    -----
    The optional input parameters `global_horizontal_irradiance` and
    `direct_horizontal_irradiance` accept any Xarray-support data file format
    and mean the global and direct irradiance on the horizontal plane.

    Inside the API, however, and for legibility, the same parameters in the
    functions that calculate the diffuse and direct components, are defined as
    `global_horizontal_component` and `direct_horizontal_component`. This is to
    avoid confusion at the function level. For example, the function
    `calculate_diffuse_inclined_irradiance_series()` can read the direct
    horizontal component (thus the name of it `direct_horizontal_component` as
    well as simulate it.  The point is to make it clear that if the
    `direct_horizontal_component` parameter is True (which means the user has
    provided an external dataset), then read it using the
    `select_time_series()` function.

    """
    if isinstance(global_horizontal_irradiance, (str, Path)) and isinstance(
        direct_horizontal_irradiance, (str, Path)
    ):  # NOTE This is in the case everything is pathlike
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
        global_horizontal_irradiance = horizontal_irradiance_components[
            GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME
        ]
        direct_horizontal_irradiance = horizontal_irradiance_components[
            DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME
        ]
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
    try:
        resolved_surface = resolve_surface_geometry(
            mounting=mounting,
            tracking_type=tracking_type,
            optimise=optimise,
            optimiser_method=optimiser_method,
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=surface_orientation.value,
            surface_tilt=surface_tilt.value,
            timestamps=timestamps,
            timezone=timezone,
            global_horizontal_irradiance=global_horizontal_irradiance,
            direct_horizontal_irradiance=direct_horizontal_irradiance,
            spectral_factor_series=spectral_factor_series,
            temperature_series=temperature_series,
            wind_speed_series=wind_speed_series,
            linke_turbidity_factor_series=linke_turbidity_factor_series,
            horizon_profile=horizon_profile,
            shading_model=shading_model,
            shading_states=shading_states,
            photovoltaic_module=photovoltaic_module,
            photovoltaic_module_type=photovoltaic_module_type,
            module_height=module_height,
            module_length=module_length,
            bifacialy_factor=bifacialy_factor,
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
            peak_power=peak_power,
            system_efficiency=system_efficiency,
            power_model=power_model,
            temperature_model=temperature_model,
            efficiency=efficiency,
            verbose=verbose,
            log=log,
        )
    except (ValueError, NotImplementedError) as error:
        raise typer.BadParameter(str(error)) from error
    photovoltaic_power_output_series = calculate_photovoltaic_power_output_series(
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        surface_orientation=resolved_surface.surface_orientation,
        surface_tilt=resolved_surface.surface_tilt,
        mounting=resolved_surface.mounting,
        tracking_type=resolved_surface.tracking_type,
        timestamps=timestamps,
        timezone=timezone,
        global_horizontal_irradiance=global_horizontal_irradiance,
        direct_horizontal_irradiance=direct_horizontal_irradiance,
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
        dtype=dtype,
        array_backend=array_backend,
        verbose=verbose,
        log=log,
        fingerprint=fingerprint,
        profile=profile,
        validate_output=validate_output,
    )

    title = photovoltaic_power_output_series.components[TITLE_KEY_NAME]
    if photovoltaic_module_type == PhotovoltaicModuleType.Bifacial:
        title = (
            "Bi-Facial " + photovoltaic_power_output_series.components[TITLE_KEY_NAME]
        )
        photovoltaic_power_output_series.components = (
            photovoltaic_power_output_series.components
            | {PHOTOVOLTAIC_MODULE_TYPE_NAME: photovoltaic_module_type}
        )

    longitude = convert_float_to_degrees_if_requested(longitude, angle_output_units)
    latitude = convert_float_to_degrees_if_requested(latitude, angle_output_units)
    if quick_response_code.value != QuickResponseCode.NoneValue:
        from pvgis.cli.print.qr import print_quick_response_code

        print_quick_response_code(
            dictionary=photovoltaic_power_output_series.components,
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=True,
            surface_tilt=True,
            timestamps=timestamps,
            rounding_places=rounding_places,
            output_type=quick_response_code,
        )
        return
    if not quiet:
        if verbose > 0:
            from pvgis.cli.print.irradiance import print_irradiance_table_2

            print_irradiance_table_2(
                longitude=longitude,
                latitude=latitude,
                timestamps=timestamps,
                timezone=timezone,
                dictionary=photovoltaic_power_output_series.components,
                title=title + f" series [{POWER_UNIT}]",
                rounding_places=rounding_places,
                index=index,
                surface_orientation=True,
                surface_tilt=True,
                angle_output_units=angle_output_units,
                verbose=verbose,
            )
        else:
            print(
                ",".join(
                    round_float_values(
                        photovoltaic_power_output_series.value.flatten(),
                        rounding_places,
                    ).astype(str)
                    # photovoltaic_power_output_series.value.flatten().astype(str)
                )
            )
    if statistics:
        from pvgis.cli.print.series import print_series_statistics

        print_series_statistics(
            data_array=photovoltaic_power_output_series.value,
            irradiance_array=(
                (
                    photovoltaic_power_output_series.components[
                        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME
                    ]
                    + photovoltaic_power_output_series.components[
                        REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME
                    ]
                    if photovoltaic_module_type == PhotovoltaicModuleType.Bifacial
                    else photovoltaic_power_output_series.components[
                        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME
                    ]
                )
                if verbose > 5
                else None
            ),
            timestamps=timestamps,
            groupby=groupby,
            title=title,
            rounding_places=rounding_places,
        )
    if uniplot:
        from pvgis.api.plot import uniplot_data_array_series

        # extra_data_array = (
        #    [rear_side_photovoltaic_power_output_series.value]
        #    if "rear_side_photovoltaic_power_output_series" in locals()
        #    # and rear_side_photovoltaic_power_output_series.value is not None
        #    and rear_side_photovoltaic_power_output_series is not None
        #    else []
        # )
        # orientation = (
        #    [surface_orientation, rear_side_surface_orientation]
        #    if "rear_side_surface_orientation" in locals()
        #    else [surface_orientation]
        # )
        # tilt = (
        #    [surface_tilt, rear_side_surface_tilt]
        #    if "rear_side_surface_tilt" in locals()
        #    else [surface_tilt]
        # )
        # Power series only — do not reuse the verbose table title
        # (e.g. "PV Power & effective components").
        uniplot_title = PHOTOVOLTAIC_POWER_NAME
        if photovoltaic_module_type == PhotovoltaicModuleType.Bifacial:
            uniplot_title = "Bi-Facial " + PHOTOVOLTAIC_POWER_NAME
        uniplot_data_array_series(
            data_array=photovoltaic_power_output_series.value,
            # list_extra_data_arrays=extra_data_array,
            longitude=longitude,
            latitude=latitude,
            orientation=resolved_surface.surface_orientation,
            tilt=resolved_surface.surface_tilt,
            timestamps=timestamps,
            resample_large_series=resample_large_series,
            lines=True,
            supertitle="Photovoltaic Power Output Series",
            title=uniplot_title,
            label="Photovoltaic Power",
            # extra_legend_labels=["Rear-side Photovoltaic Power"],
            unit=POWER_UNIT,
            terminal_width_fraction=terminal_width_fraction,
        )
        from pvgis.api.plot import uniplot_tracked_poses_from_components

        uniplot_tracked_poses_from_components(
            photovoltaic_power_output_series.components,
            timestamps,
            angle_output_units=angle_output_units,
            terminal_width_fraction=terminal_width_fraction,
            resample_large_series=resample_large_series,
        )
    if metadata:

        from pvgis.cli.print.metadata import print_command_metadata

        print_command_metadata(context=ctx)
    if fingerprint:
        from pvgis.cli.print.fingerprint import print_finger_hash

        print_finger_hash(dictionary=photovoltaic_power_output_series.components)
    # Call write_irradiance_csv() last : it modifies the input dictionary !
    if csv:
        from pvgis.cli.write import write_irradiance_csv

        write_irradiance_csv(
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            dictionary=photovoltaic_power_output_series.components,
            filename=csv,
            index=index,
        )
