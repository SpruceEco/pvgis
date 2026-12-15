from pathlib import Path
from typing import List
from zoneinfo import ZoneInfo

import numpy
from numpy import ndarray
from devtools import debug
from pandas import DatetimeIndex, Timestamp
from rich import print
from xarray import DataArray

from pvgis import (
    LinkeTurbidityFactor,
    PhotovoltaicPower,
    SpectralFactorSeries,
    SurfaceOrientation,
    SurfaceTilt,
    TemperatureSeries,
    WindSpeedSeries,
)
from pvgis.api.datetime.frequency import resolve_frequency_from_data
from pvgis.api.irradiance.diffuse.inclined import (
    calculate_diffuse_inclined_irradiance_series,
)
from pvgis.api.irradiance.direct.inclined import (
    calculate_direct_inclined_irradiance_series,
)
from pvgis.api.irradiance.limits import (
    MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM,
)
from pvgis.api.irradiance.models import (
    MethodForInexactMatches,
    ModuleTemperatureAlgorithm,
)
from pvgis.api.irradiance.ground_reflected import (
    calculate_ground_reflected_inclined_irradiance_series,
)
from pvgis.api.performance.models import PhotovoltaicModulePerformanceModel
from pvgis.api.position.altitude import model_solar_altitude_series
from pvgis.api.position.azimuth import model_solar_azimuth_series
from pvgis.api.position.hour_angle import model_solar_hour_angle_series
from pvgis.api.position.incidence import model_solar_incidence_series
from pvgis.api.position.models import (
    SOLAR_POSITION_ALGORITHM_DEFAULT,
    SOLAR_TIME_ALGORITHM_DEFAULT,
    SUN_HORIZON_POSITION_DEFAULT,
    ShadingModel,
    ShadingState,
    SolarIncidenceModel,
    SolarPositionModel,
    SolarTimeModel,
    SunHorizonPositionModel,
    select_models,
)
from pvgis.api.surface.mounting import MountingType, TrackingType
from pvgis.api.surface.tracking import calculate_tracked_surface_position_series
from pvgis.api.position.shading import model_surface_in_shade_series
from pvgis.api.position.output import (
    generate_dictionary_of_surface_in_shade_series,
)
from pvgis.api.power.efficiency import (
    calculate_pv_efficiency_series,
    calculate_spectrally_corrected_effective_irradiance,
)
from pvgis.api.power.photovoltaic_module import (
    PhotovoltaicModuleModel,
    PhotovoltaicModuleType,
)
from pvgis.api.utilities.conversions import (
    convert_angles_to_degrees_if_requested,
    convert_float_to_degrees_if_requested,
)
from pvgis.constants import (
    PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE,
    ALBEDO_DEFAULT,
    ALTITUDE_COLUMN_NAME,
    ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
    ARRAY_BACKEND_DEFAULT,
    ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    AZIMUTH_COLUMN_NAME,
    AZIMUTH_ORIGIN_COLUMN_NAME,
    DATA_TYPE_DEFAULT,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    ECCENTRICITY_CORRECTION_FACTOR,
    ECCENTRICITY_CORRECTION_FACTOR_COLUMN_NAME,
    EFFECTIVE_DIFFUSE_IRRADIANCE_COLUMN_NAME,
    EFFECTIVE_DIRECT_IRRADIANCE_COLUMN_NAME,
    EFFECTIVE_GLOBAL_IRRADIANCE_COLUMN_NAME,
    EFFECTIVE_GROUND_REFLECTED_IRRADIANCE_COLUMN_NAME,
    EFFICIENCY_COLUMN_NAME,
    EFFICIENCY_FACTOR_DEFAULT,
    FINGERPRINT_COLUMN_NAME,
    FINGERPRINT_FLAG_DEFAULT,
    FREQUENCY_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME,
    HASH_AFTER_THIS_VERBOSITY_LEVEL,
    IN_MEMORY_FLAG_DEFAULT,
    INCIDENCE_ALGORITHM_COLUMN_NAME,
    INCIDENCE_COLUMN_NAME,
    INCIDENCE_DEFINITION,
    INCIDENCE_DEFINITION_COLUMN_NAME,
    LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    LOG_LEVEL_DEFAULT,
    LOW_ANGLE_COLUMN_NAME,
    MASK_AND_SCALE_FLAG_DEFAULT,
    MULTI_THREAD_FLAG_DEFAULT,
    NEIGHBOR_LOOKUP_DEFAULT,
    NOT_AVAILABLE,
    PEAK_POWER_COLUMN_NAME,
    PEAK_POWER_DEFAULT,
    PEAK_POWER_UNIT_COLUMN_NAME,
    PEAK_POWER_UNIT_NAME,
    PEAK_POWER_UNIT,
    PERIGEE_OFFSET,
    PERIGEE_OFFSET_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_NAME,
    PHOTOVOLTAIC_POWER_UNIT,
    PHOTOVOLTAIC_MODULE_TYPE_NAME,
    PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    POSITION_ALGORITHM_COLUMN_NAME,
    POWER_MODEL_COLUMN_NAME,
    RADIANS,
    RADIATION_CUTOFF_THRESHHOLD,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REFLECTIVITY_COLUMN_NAME,
    REFLECTIVITY_EFFECT_COLUMN_NAME,
    REFLECTIVITY_FACTOR_COLUMN_NAME,
    REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    SUN_HORIZON_POSITIONS_NAME,  # Requested Sun-Horizon Positions (In)
    SUN_HORIZON_POSITION_COLUMN_NAME,  # Sun-Horizon Position Series (Out)
    SURFACE_IN_SHADE_COLUMN_NAME,
    SHADING_ALGORITHM_COLUMN_NAME,
    SHADING_STATES_COLUMN_NAME,
    SOLAR_CONSTANT,
    SOLAR_CONSTANT_COLUMN_NAME,
    SPECTRAL_EFFECT_COLUMN_NAME,
    SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME,
    SPECTRAL_FACTOR_COLUMN_NAME,
    SPECTRAL_FACTOR_DEFAULT,
    SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_ORIENTATION_DEFAULT,
    SURFACE_ORIENTATION_DEFAULT_IN_RADIANS,
    SURFACE_TILT_COLUMN_NAME,
    SURFACE_TILT_DEFAULT,
    SURFACE_TILT_DEFAULT_IN_RADIANS,
    MOUNTING_COLUMN_NAME,
    TRACKING_TYPE_COLUMN_NAME,
    AXIS_TILT_COLUMN_NAME,
    TRACKED_SURFACE_ORIENTATION_COLUMN_NAME,
    TRACKED_SURFACE_TILT_COLUMN_NAME,
    TRACKED_POSE_SOLAR_ALTITUDE_COLUMN_NAME,
    SYSTEM_EFFICIENCY_COLUMN_NAME,
    SYSTEM_EFFICIENCY_DEFAULT,
    TECHNOLOGY_COLUMN_NAME,
    TEMPERATURE_COLUMN_NAME,
    TEMPERATURE_DEFAULT,
    TIME_ALGORITHM_COLUMN_NAME,
    TITLE_KEY_NAME,
    TOLERANCE_DEFAULT,
    UNITS_COLUMN_NAME,
    VERBOSE_LEVEL_DEFAULT,
    WIND_SPEED_COLUMN_NAME,
    WIND_SPEED_DEFAULT,
    ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    cPROFILE_FLAG_DEFAULT,
    VALIDATE_OUTPUT_DEFAULT,
    BIFACIALY_FACTOR_DEFAULT,
    MODULE_HEIGHT_DEFAULT,
    MODULE_LENGTH_DEFAULT,
    REAR_SIDE_DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_DIFFUSE_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_GLOBAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_GROUND_REFLECTED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFICIENCY_COLUMN_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_PHOTOVOLTAIC_POWER_COLUMN_NAME,
    REAR_SIDE_PHOTOVOLTAIC_POWER_NAME,
    REAR_SIDE_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REAR_SIDE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_EFFECT_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_FACTOR_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    TEMPERATURE_AT_STANDARD_TEST_CONDITIONS,
)
from pvgis.log import log_data_fingerprint, log_function_call, logger
from pvgis.core.arrays import create_array
from pvgis.core.hashing import generate_hash


@log_function_call
def calculate_photovoltaic_power_output_series(
    longitude: float,
    latitude: float,
    elevation: float,
    surface_orientation: float = SURFACE_ORIENTATION_DEFAULT_IN_RADIANS,
    surface_tilt: float = SURFACE_TILT_DEFAULT_IN_RADIANS,
    mounting: MountingType = MountingType.fixed,
    tracking_type: TrackingType | None = None,
    timestamps: DatetimeIndex | None = DatetimeIndex([Timestamp.now(tz="UTC")]),
    timezone: ZoneInfo | None = ZoneInfo("UTC"),
    global_horizontal_irradiance: ndarray | None = None,
    direct_horizontal_irradiance: ndarray | None = None,
    spectral_factor_series: SpectralFactorSeries = SpectralFactorSeries(
        value=SPECTRAL_FACTOR_DEFAULT
    ),
    temperature_series: TemperatureSeries = TemperatureSeries(
        value=TEMPERATURE_DEFAULT
    ),
    wind_speed_series: WindSpeedSeries = WindSpeedSeries(value=WIND_SPEED_DEFAULT),
    linke_turbidity_factor_series: LinkeTurbidityFactor = LinkeTurbidityFactor(
        value=LINKE_TURBIDITY_TIME_SERIES_DEFAULT
    ),
    apply_atmospheric_refraction: bool = ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    refracted_solar_zenith: float | None = REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    albedo: float | None = ALBEDO_DEFAULT,
    apply_reflectivity_factor: bool = ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
    solar_position_model: SolarPositionModel = SOLAR_POSITION_ALGORITHM_DEFAULT,
    sun_horizon_position: List[SunHorizonPositionModel] = SUN_HORIZON_POSITION_DEFAULT,
    solar_incidence_model: SolarIncidenceModel = SolarIncidenceModel.iqbal,
    zero_negative_solar_incidence_angle: bool = ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    horizon_profile: DataArray | None = None,
    shading_model: ShadingModel = ShadingModel.pvgis,
    shading_states: List[ShadingState] = [ShadingState.all],
    solar_time_model: SolarTimeModel = SOLAR_TIME_ALGORITHM_DEFAULT,
    solar_constant: float = SOLAR_CONSTANT,
    perigee_offset: float = PERIGEE_OFFSET,
    eccentricity_correction_factor: float = ECCENTRICITY_CORRECTION_FACTOR,
    angle_output_units: str = RADIANS,
    photovoltaic_module_type: PhotovoltaicModuleType = PhotovoltaicModuleType.Monofacial,
    bifacialy_factor: float = BIFACIALY_FACTOR_DEFAULT,
    module_height: float = MODULE_HEIGHT_DEFAULT,
    module_length: float = MODULE_LENGTH_DEFAULT,
    photovoltaic_module: PhotovoltaicModuleModel = PhotovoltaicModuleModel.CSI_FREE_STANDING_2025,
    peak_power: float = PEAK_POWER_DEFAULT,
    system_efficiency: float | None = SYSTEM_EFFICIENCY_DEFAULT,
    power_model: PhotovoltaicModulePerformanceModel = PhotovoltaicModulePerformanceModel.king,
    radiation_cutoff_threshold: float = RADIATION_CUTOFF_THRESHHOLD,
    temperature_model: ModuleTemperatureAlgorithm = ModuleTemperatureAlgorithm.faiman,
    efficiency: float | None = EFFICIENCY_FACTOR_DEFAULT,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    validate_output: bool = VALIDATE_OUTPUT_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    fingerprint: bool = FINGERPRINT_FLAG_DEFAULT,
    profile: bool = cPROFILE_FLAG_DEFAULT,
):
    """
    Estimate the photovoltaic power over a time series or an arbitrarily
    aggregated energy production of a PV system based on the effective solar
    irradiance incident on a solar surface, the ambient temperature and
    optionally wind speed.

    Parameters
    ----------
    longitude : float
        The longitude of the location for which the energy production is calculated.
    latitude : float
        The latitude of the location.
    elevation : float
        Elevation of the location in meters.
    timestamps : DatetimeIndex, optional
        Specific timestamps for which to calculate the irradiance. Default is None.
    timezone : str | None, optional
        Timezone of the location. Default is None.
    global_horizontal_component : Path | None, optional
        Path to data file for global horizontal irradiance. Default is None.
    direct_horizontal_component : Path | None, optional
        Path to data file for direct horizontal irradiance. Default is None.
    temperature_series : TemperatureSeries
        Series of temperature values. Default is TEMPERATURE_DEFAULT.
    wind_speed_series : WindSpeedSeries
        Series of wind speed values. Default is WIND_SPEED_DEFAULT.
    mask_and_scale : bool, default False
        If True, applies masking and scaling to the input data.

    # ... other parameters ...

    Returns
    -------
    photovoltaic_power_output_series : ndarray
        Array of photovoltaic power values after peak-power scaling.
    results : dict
        Dictionary containing detailed results of the calculation.
    title : str
        Title of the output data.

    Examples
    --------
    >>> calculate_photovoltaic_power_output_series(10.0, 20.0, 100.0)
    # This will return the effective irradiance series, results, and title for the specified parameters.

    Notes
    -----
    This function is part of the Typer-based CLI for the new PVGIS
    implementation in Python. It provides an interface for estimating the
    energy production of a photovoltaic system, taking into account various
    environmental and system parameters.

    """
    if profile:
        import cProfile

        pr = cProfile.Profile()
        pr.enable()

    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        logger.debug(
            "i Modelling the solar altitude for the given timestamps ..",
            alt="i [bold]Modelling[/bold] the [magenta]solar altitude[/magenta] for the given timestamps ..",
        )
    solar_altitude_series = model_solar_altitude_series(
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        timezone=timezone,
        solar_position_model=solar_position_model,
        apply_atmospheric_refraction=apply_atmospheric_refraction,
        dtype=dtype,
        array_backend=array_backend,
        validate_output=validate_output,
        verbose=verbose,
        log=log,
    )
    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        logger.debug(
            "i Modelling the solar azimuth for the given timestamps ..",
            alt="i [bold]Modelling[/bold] the [magenta]solar azimuth[/magenta] for the given timestamps ..",
        )
    solar_azimuth_series = model_solar_azimuth_series(
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        timezone=timezone,
        solar_position_model=solar_position_model,
        apply_atmospheric_refraction=apply_atmospheric_refraction,
        refracted_solar_zenith=refracted_solar_zenith,
        dtype=dtype,
        array_backend=array_backend,
        verbose=0,
        log=log,
        validate_output=validate_output,
    )

    # Representative scalars for metadata (axis tilt / placeholder orientation).
    surface_orientation_metadata = surface_orientation
    surface_tilt_metadata = surface_tilt
    tracked_surface_orientation_series = None
    tracked_surface_tilt_series = None
    if mounting == MountingType.tracking:
        if tracking_type is None:
            raise ValueError(
                "tracking_type is required when mounting is MountingType.tracking"
            )
        # horizontal-ns uses hour angle for morning/afternoon aspect (5.3 timeAngle).
        solar_hour_angle = None
        if tracking_type == TrackingType.horizontal_ns:
            solar_hour_angle_series = model_solar_hour_angle_series(
                longitude=longitude,
                timestamps=timestamps,
                timezone=timezone,
                solar_position_model=solar_position_model,
                solar_time_model=solar_time_model,
                dtype=dtype,
                array_backend=array_backend,
                verbose=0,
                log=log,
                validate_output=validate_output,
            )
            if solar_hour_angle_series is not None:
                solar_hour_angle = solar_hour_angle_series.radians
        tracked = calculate_tracked_surface_position_series(
            solar_altitude=solar_altitude_series.radians,
            solar_azimuth=solar_azimuth_series.radians,
            tracking_type=tracking_type,
            axis_tilt=float(surface_tilt),
            solar_hour_angle=solar_hour_angle,
        )
        surface_orientation = tracked.surface_orientation
        surface_tilt = tracked.surface_tilt
        tracked_surface_orientation_series = tracked.surface_orientation
        tracked_surface_tilt_series = tracked.surface_tilt

    # Generate series of moments in-shade
    surface_in_shade_series = model_surface_in_shade_series(
        horizon_profile=horizon_profile,
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        timezone=timezone,
        solar_time_model=solar_time_model,
        solar_position_model=solar_position_model,
        shading_model=shading_model,
        apply_atmospheric_refraction=apply_atmospheric_refraction,
        refracted_solar_zenith=refracted_solar_zenith,
        perigee_offset=perigee_offset,
        eccentricity_correction_factor=eccentricity_correction_factor,
        dtype=dtype,
        array_backend=array_backend,
        verbose=verbose,
        log=log,
        validate_output=validate_output,
    )

    # In order to avoid unbound errors we pre-define `_series` objects
    array_parameters = {
        "shape": timestamps.shape,
        "dtype": dtype,
        "init_method": "zeros",
        "backend": array_backend,
    }  # Borrow shape from timestamps

    # direct
    direct_horizontal_irradiance_series = create_array(**array_parameters)
    direct_inclined_irradiance_series = create_array(**array_parameters)
    calculated_direct_inclined_irradiance_series = (
        {}
    )  # no-values without direct sunlight

    # diffuse (== sky-reflected)
    diffuse_horizontal_irradiance_series = create_array(**array_parameters)
    diffuse_inclined_irradiance_series = create_array(**array_parameters)

    # ground-reflected diffuse
    # there is no ground-reflected horizontal component as such !
    ground_reflected_inclined_irradiance_series = create_array(**array_parameters)

    # before reflectivity
    direct_inclined_irradiance_before_reflectivity_series = create_array(
        **array_parameters
    )
    diffuse_inclined_irradiance_before_reflectivity_series = create_array(
        **array_parameters
    )
    ground_reflected_inclined_irradiance_before_reflectivity_series = create_array(
        **array_parameters
    )

    # reflectivity factors (Martin & Ruiz, dimensionless retention)
    direct_inclined_reflectivity_factor_series = create_array(**array_parameters)
    diffuse_inclined_reflectivity_factor_series = create_array(**array_parameters)
    ground_reflected_inclined_reflectivity_factor_series = create_array(
        **array_parameters
    )

    # reflectivity effects / losses (W/m²)
    direct_inclined_reflectivity_series = create_array(**array_parameters)
    diffuse_inclined_reflectivity_series = create_array(**array_parameters)
    ground_reflected_inclined_reflectivity_series = create_array(**array_parameters)

    # Select which solar positions related to the horizon to process
    sun_horizon_positions = select_models(
        SunHorizonPositionModel, sun_horizon_position
    )  # Using a callback fails!
    # and keep track of the position of the sun relative to the horizon
    sun_horizon_position_series = create_array(
        timestamps.shape, dtype="object", init_method="none", backend=array_backend
    )

    # Following, create masks based on the solar altitude series --------

    # For sun below the horizon
    if SunHorizonPositionModel.below in sun_horizon_positions:
        mask_below_horizon = solar_altitude_series.value < 0
        sun_horizon_position_series[mask_below_horizon] = (
            SunHorizonPositionModel.below.value
        )
        if numpy.any(mask_below_horizon):
            logger.debug(
                f"Positions of the sun below horizon :\n{sun_horizon_position_series}",
                alt=f"Positions of the sun [bold gray50]below horizon[/bold gray50] :\n{sun_horizon_position_series}",
            )
            direct_inclined_irradiance_series[mask_below_horizon] = 0
            diffuse_inclined_irradiance_series[mask_below_horizon] = 0
            ground_reflected_inclined_irradiance_series[mask_below_horizon] = 0

    # For very low sun angles
    if SunHorizonPositionModel.low_angle in sun_horizon_positions:
        mask_low_angle = numpy.logical_and(
            solar_altitude_series.value >= 0,
            solar_altitude_series.value
            < MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM,
            sun_horizon_position_series == None,  # operate only on unset elements
        )
        sun_horizon_position_series[mask_low_angle] = (
            SunHorizonPositionModel.low_angle.value
        )
        direct_inclined_irradiance_series[mask_low_angle] = (
            0  # Direct radiation is negligible
        )

    if SunHorizonPositionModel.above in sun_horizon_positions:
        mask_above_horizon = numpy.logical_and(
            solar_altitude_series.value > 0,
            sun_horizon_position_series == None,  # operate only on unset elements
        )
        sun_horizon_position_series[mask_above_horizon] = (
            SunHorizonPositionModel.above.value
        )

        # For sun above horizon and not in shade
        mask_not_in_shade = ~surface_in_shade_series.value
        mask_above_horizon_not_in_shade = numpy.logical_and(
            mask_above_horizon,
            mask_not_in_shade,
        )
        if numpy.any(mask_above_horizon_not_in_shade):
            # sun_horizon_position_series[mask_above_horizon_not_in_shade] = [SunHorizonPositionModel.above.name]
            logger.debug(
                f"Including positions of the sun above horizon and not in shade :\n{sun_horizon_position_series}",
                alt=f"Including positions of the sun [bold yellow]above horizon[/bold yellow] and [bold red]not in shade[/bold red] :\n{sun_horizon_position_series}",
            )
            if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
                logger.debug(
                    "i [bold]Calculating[/bold] the [magenta]direct inclined irradiance[/magenta] for moments not in shade .."
                )
            calculated_direct_inclined_irradiance_series = calculate_direct_inclined_irradiance_series(
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                surface_orientation=surface_orientation,
                surface_tilt=surface_tilt,
                timestamps=timestamps,
                timezone=timezone,
                direct_horizontal_irradiance=direct_horizontal_irradiance,
                linke_turbidity_factor_series=linke_turbidity_factor_series,
                apply_atmospheric_refraction=apply_atmospheric_refraction,
                refracted_solar_zenith=refracted_solar_zenith,
                apply_reflectivity_factor=apply_reflectivity_factor,
                solar_position_model=solar_position_model,
                solar_incidence_model=solar_incidence_model,
                zero_negative_solar_incidence_angle=zero_negative_solar_incidence_angle,
                horizon_profile=horizon_profile,
                shading_model=shading_model,
                solar_time_model=solar_time_model,
                solar_constant=solar_constant,
                perigee_offset=perigee_offset,
                eccentricity_correction_factor=eccentricity_correction_factor,
                angle_output_units=angle_output_units,
                dtype=dtype,
                array_backend=array_backend,
                verbose=verbose,
                log=log,
                fingerprint=fingerprint,
            )
            direct_horizontal_irradiance_series = (
                calculated_direct_inclined_irradiance_series.components.get(
                    DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
                    direct_horizontal_irradiance_series,
                )
            )
            direct_inclined_irradiance_series[mask_above_horizon_not_in_shade] = (
                calculated_direct_inclined_irradiance_series.value[
                    mask_above_horizon_not_in_shade
                ]
            )  # .value is the direct inclined irradiance series
            direct_inclined_irradiance_before_reflectivity_series = (
                calculated_direct_inclined_irradiance_series.components.get(
                    DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                    direct_inclined_irradiance_before_reflectivity_series,
                )
            )
            direct_inclined_reflectivity_factor_series = (
                calculated_direct_inclined_irradiance_series.components.get(
                    REFLECTIVITY_FACTOR_COLUMN_NAME,
                    direct_inclined_reflectivity_factor_series,
                )
            )
            direct_inclined_reflectivity_series = (
                calculated_direct_inclined_irradiance_series.components.get(
                    REFLECTIVITY_EFFECT_COLUMN_NAME, direct_inclined_reflectivity_series
                )
            )

        # Calculate diffuse and reflected irradiance for sun above horizon
        if not numpy.any(mask_above_horizon):
            logger.debug(
                "i [yellow bold]Apparently there is no moment of the sun above the horizon in the requested time series![/yellow bold] "
            )
        else:
            if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
                logger.debug(
                    "i [bold]Calculating[/bold] the [magenta]diffuse inclined irradiance[/magenta] for daylight moments .."
                )
            calculated_diffuse_inclined_irradiance_series = calculate_diffuse_inclined_irradiance_series(
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                surface_orientation=surface_orientation,
                surface_tilt=surface_tilt,
                timestamps=timestamps,
                timezone=timezone,
                linke_turbidity_factor_series=linke_turbidity_factor_series,
                apply_atmospheric_refraction=apply_atmospheric_refraction,
                refracted_solar_zenith=refracted_solar_zenith,
                global_horizontal_irradiance=global_horizontal_irradiance,  # time series optional
                direct_horizontal_irradiance=direct_horizontal_irradiance,  # time series, optional
                apply_reflectivity_factor=apply_reflectivity_factor,
                solar_position_model=solar_position_model,
                solar_incidence_model=solar_incidence_model,
                zero_negative_solar_incidence_angle=zero_negative_solar_incidence_angle,
                horizon_profile=horizon_profile,
                shading_model=shading_model,
                shading_states=shading_states,
                solar_time_model=solar_time_model,
                solar_constant=solar_constant,
                perigee_offset=perigee_offset,
                eccentricity_correction_factor=eccentricity_correction_factor,
                angle_output_units=angle_output_units,
                dtype=dtype,
                array_backend=array_backend,
                validate_output=validate_output,
                verbose=verbose,
                log=log,
                fingerprint=fingerprint,
            )
            diffuse_horizontal_irradiance_series = (
                calculated_diffuse_inclined_irradiance_series.components.get(
                    DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
                    diffuse_horizontal_irradiance_series,
                )
            )
            diffuse_inclined_irradiance_series[mask_above_horizon] = (
                calculated_diffuse_inclined_irradiance_series.value[mask_above_horizon]
            )  # .value is the diffuse irradiance series
            diffuse_inclined_irradiance_before_reflectivity_series = (
                calculated_diffuse_inclined_irradiance_series.components.get(
                    DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                    diffuse_inclined_irradiance_before_reflectivity_series,
                )
            )
            diffuse_inclined_reflectivity_factor_series = (
                calculated_diffuse_inclined_irradiance_series.components.get(
                    REFLECTIVITY_FACTOR_COLUMN_NAME,
                    diffuse_inclined_reflectivity_factor_series,
                )
            )
            diffuse_inclined_reflectivity_series = (
                calculated_diffuse_inclined_irradiance_series.components.get(
                    REFLECTIVITY_EFFECT_COLUMN_NAME,
                    diffuse_inclined_reflectivity_series,
                )
            )

            if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
                logger.debug(
                    "i [bold]Calculating[/bold] the [magenta]reflected inclined irradiance[/magenta] for daylight moments .."
                )
            calculated_ground_reflected_inclined_irradiance_series = calculate_ground_reflected_inclined_irradiance_series(
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                surface_orientation=surface_orientation,
                surface_tilt=surface_tilt,
                timestamps=timestamps,
                timezone=timezone,
                global_horizontal_irradiance=global_horizontal_irradiance,  # optional
                linke_turbidity_factor_series=linke_turbidity_factor_series,
                apply_atmospheric_refraction=apply_atmospheric_refraction,
                refracted_solar_zenith=refracted_solar_zenith,
                albedo=albedo,
                apply_reflectivity_factor=apply_reflectivity_factor,
                solar_position_model=solar_position_model,
                solar_time_model=solar_time_model,
                solar_constant=solar_constant,
                perigee_offset=perigee_offset,
                eccentricity_correction_factor=eccentricity_correction_factor,
                angle_output_units=angle_output_units,
                dtype=dtype,
                array_backend=array_backend,
                verbose=verbose,
                log=log,
                fingerprint=fingerprint,
            )
            ground_reflected_inclined_irradiance_series[mask_above_horizon] = (
                calculated_ground_reflected_inclined_irradiance_series.value[
                    mask_above_horizon
                ]
            )  # .value is the ground reflected irradiance series
            ground_reflected_inclined_irradiance_before_reflectivity_series = calculated_ground_reflected_inclined_irradiance_series.components.get(
                GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                ground_reflected_inclined_irradiance_before_reflectivity_series,
            )
            ground_reflected_inclined_reflectivity_factor_series = (
                calculated_ground_reflected_inclined_irradiance_series.components.get(
                    REFLECTIVITY_FACTOR_COLUMN_NAME,
                    ground_reflected_inclined_reflectivity_factor_series,
                )
            )
            ground_reflected_inclined_reflectivity_series = (
                calculated_ground_reflected_inclined_irradiance_series.components.get(
                    REFLECTIVITY_EFFECT_COLUMN_NAME,
                    ground_reflected_inclined_reflectivity_series,
                )
            )

    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        logger.debug(
            "\ni [bold]Calculating[/bold] the [magenta]global inclined irradiance[/magenta] .."
        )
    global_inclined_irradiance_before_reflectivity_series = (
        direct_inclined_irradiance_before_reflectivity_series
        + diffuse_inclined_irradiance_before_reflectivity_series
        + ground_reflected_inclined_irradiance_before_reflectivity_series
    )
    global_inclined_irradiance_series = (
        direct_inclined_irradiance_series
        + diffuse_inclined_irradiance_series
        + ground_reflected_inclined_irradiance_series
    )

    global_inclined_reflectivity_series = (
        direct_inclined_reflectivity_series
        + diffuse_inclined_reflectivity_series
        + ground_reflected_inclined_reflectivity_series
    )

    if photovoltaic_module_type == PhotovoltaicModuleType.Bifacial:
        from pvgis.api.surface.bifacial import (
            calculate_rear_side_surface_position,
        )
        from pvgis.api.irradiance.ground_reflected import (
            calculate_rear_side_ground_reflected_inclined_irradiance_series,
        )

        logger.debug(
            "i [bold]Calculating[/bold] the [magenta]rear side inclined irradiances[/magenta]..."
        )

        if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
            logger.debug(
                "i Calculating the rear side surface position ..",
                alt="i [bold]Calculating[/bold] the [magenta]rear side surface position[/magenta]...",
            )
        rear_side_surface_orientation, rear_side_surface_tilt = (
            calculate_rear_side_surface_position(
                surface_orientation=surface_orientation,
                surface_tilt=surface_tilt,
            )
        )
        # direct
        rear_side_direct_horizontal_irradiance_series = create_array(**array_parameters)
        rear_side_direct_inclined_irradiance_series = create_array(**array_parameters)

        # diffuse (== sky-reflected)
        rear_side_diffuse_horizontal_irradiance_series = create_array(
            **array_parameters
        )
        rear_side_diffuse_inclined_irradiance_series = create_array(**array_parameters)

        # ground-reflected
        # there is no ground-reflected horizontal component as such !
        rear_side_ground_reflected_inclined_irradiance_series = create_array(
            **array_parameters
        )

        # before reflectivity
        rear_side_direct_inclined_irradiance_before_reflectivity_series = create_array(
            **array_parameters
        )
        rear_side_diffuse_inclined_irradiance_before_reflectivity_series = create_array(
            **array_parameters
        )
        rear_side_ground_reflected_inclined_irradiance_before_reflectivity_series = (
            create_array(**array_parameters)
        )

        # reflectivity effect factor/s
        rear_side_direct_inclined_reflectivity_factor_series = create_array(
            **array_parameters
        )
        rear_side_diffuse_inclined_reflectivity_factor_series = create_array(
            **array_parameters
        )
        rear_side_ground_reflected_inclined_reflectivity_factor_series = create_array(
            **array_parameters
        )

        # after reflectivity effect
        rear_side_direct_inclined_reflectivity_series = create_array(**array_parameters)
        rear_side_diffuse_inclined_reflectivity_series = create_array(
            **array_parameters
        )
        rear_side_ground_reflected_inclined_reflectivity_series = create_array(
            **array_parameters
        )

        # Select which solar positions related to the horizon to process
        sun_horizon_positions = select_models(
            SunHorizonPositionModel, sun_horizon_position
        )  # Using a callback fails!
        # Fresh series for rear-side masks (must not reuse front-side labels)
        rear_side_sun_horizon_position_series = create_array(
            timestamps.shape, dtype="object", init_method="none", backend=array_backend
        )

        # For sun below the horizon
        if SunHorizonPositionModel.below in sun_horizon_positions:
            mask_below_horizon = solar_altitude_series.value < 0
            rear_side_sun_horizon_position_series[mask_below_horizon] = (
                SunHorizonPositionModel.below.value
            )
            if numpy.any(mask_below_horizon):
                logger.debug(
                    f"Positions of the sun below horizon :\n{sun_horizon_position_series}",
                    alt=f"Positions of the sun [bold gray50]below horizon[/bold gray50] :\n{sun_horizon_position_series}",
                )
                rear_side_direct_inclined_irradiance_series[mask_below_horizon] = 0
                rear_side_diffuse_inclined_irradiance_series[mask_below_horizon] = 0
                rear_side_ground_reflected_inclined_irradiance_series[
                    mask_below_horizon
                ] = 0

        # For very low sun angles
        if SunHorizonPositionModel.low_angle in sun_horizon_positions:
            mask_low_angle = numpy.logical_and(
                solar_altitude_series.value >= 0,
                solar_altitude_series.value
                < MINIMUM_SOLAR_ALTITUDE_RADIANS_FOR_DIRECT_BEAM,
                rear_side_sun_horizon_position_series
                == None,  # operate only on unset elements
            )
            rear_side_sun_horizon_position_series[mask_low_angle] = (
                SunHorizonPositionModel.low_angle.value
            )
            rear_side_direct_inclined_irradiance_series[mask_low_angle] = (
                0  # Direct radiation is negligible
            )

        if SunHorizonPositionModel.above in sun_horizon_positions:
            mask_above_horizon = numpy.logical_and(
                solar_altitude_series.value > 0,
                rear_side_sun_horizon_position_series
                == None,  # operate only on unset elements
            )
            rear_side_sun_horizon_position_series[mask_above_horizon] = (
                SunHorizonPositionModel.above.value
            )

            # For sun above horizon and not in shade
            mask_not_in_shade = ~surface_in_shade_series.value
            mask_above_horizon_not_in_shade = numpy.logical_and(
                mask_above_horizon,
                mask_not_in_shade,
            )
            if numpy.any(mask_above_horizon_not_in_shade):
                # sun_horizon_position_series[mask_above_horizon_not_in_shade] = [SunHorizonPositionModel.above.name]
                logger.debug(
                    f"Including positions of the sun above horizon and not in shade :\n{sun_horizon_position_series}",
                    alt=f"Including positions of the sun [bold yellow]above horizon[/bold yellow] and [bold red]not in shade[/bold red] :\n{sun_horizon_position_series}",
                )

                if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
                    logger.debug(
                        "i [bold]Calculating[/bold] the [magenta]direct inclined irradiance[/magenta] for moments not in shade .."
                    )
                rear_side_calculated_direct_inclined_irradiance_series = calculate_direct_inclined_irradiance_series(
                    longitude=longitude,
                    latitude=latitude,
                    elevation=elevation,
                    timestamps=timestamps,
                    timezone=timezone,
                    direct_horizontal_irradiance=direct_horizontal_irradiance,
                    surface_tilt=rear_side_surface_tilt,
                    surface_orientation=rear_side_surface_orientation,
                    linke_turbidity_factor_series=linke_turbidity_factor_series,
                    apply_atmospheric_refraction=apply_atmospheric_refraction,
                    refracted_solar_zenith=refracted_solar_zenith,
                    apply_reflectivity_factor=apply_reflectivity_factor,
                    solar_position_model=solar_position_model,
                    solar_incidence_model=solar_incidence_model,
                    zero_negative_solar_incidence_angle=zero_negative_solar_incidence_angle,
                    horizon_profile=horizon_profile,
                    shading_model=shading_model,
                    solar_time_model=solar_time_model,
                    solar_constant=solar_constant,
                    perigee_offset=perigee_offset,
                    eccentricity_correction_factor=eccentricity_correction_factor,
                    angle_output_units=angle_output_units,
                    dtype=dtype,
                    array_backend=array_backend,
                    verbose=max(verbose, PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE),
                    log=log,
                )
                rear_side_direct_horizontal_irradiance_series = rear_side_calculated_direct_inclined_irradiance_series.components.get(
                    DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
                    numpy.array([]),
                )
                rear_side_direct_inclined_irradiance_series[
                    mask_above_horizon_not_in_shade
                ] = rear_side_calculated_direct_inclined_irradiance_series.value[
                    mask_above_horizon_not_in_shade
                ]  # .value is the direct inclined irradiance series
                rear_side_direct_inclined_irradiance_before_reflectivity_series = rear_side_calculated_direct_inclined_irradiance_series.components.get(
                    DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                    numpy.array([]),
                )
                rear_side_direct_inclined_reflectivity_factor_series = rear_side_calculated_direct_inclined_irradiance_series.components.get(
                    REFLECTIVITY_FACTOR_COLUMN_NAME, numpy.array([])
                )
                rear_side_direct_inclined_reflectivity_series = rear_side_calculated_direct_inclined_irradiance_series.components.get(
                    REFLECTIVITY_EFFECT_COLUMN_NAME, numpy.array([])
                )

            # Calculate diffuse and reflected irradiance for sun above horizon
            if not numpy.any(mask_above_horizon):
                logger.debug(
                    "i [yellow bold]Apparently there is no moment of the sun above the horizon in the requested time series![/yellow bold] "
                )
            else:
                if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
                    logger.debug(
                        "i [bold]Calculating[/bold] the [magenta]diffuse inclined irradiance[/magenta] for daylight moments .."
                    )
                rear_side_calculated_diffuse_inclined_irradiance_series = calculate_diffuse_inclined_irradiance_series(
                    longitude=longitude,
                    latitude=latitude,
                    elevation=elevation,
                    timestamps=timestamps,
                    timezone=timezone,
                    surface_tilt=rear_side_surface_tilt,
                    surface_orientation=rear_side_surface_orientation,
                    linke_turbidity_factor_series=linke_turbidity_factor_series,
                    apply_atmospheric_refraction=apply_atmospheric_refraction,
                    refracted_solar_zenith=refracted_solar_zenith,
                    global_horizontal_irradiance=global_horizontal_irradiance,  # time series optional
                    direct_horizontal_irradiance=direct_horizontal_irradiance,  # time series, optional
                    apply_reflectivity_factor=apply_reflectivity_factor,
                    solar_position_model=solar_position_model,
                    solar_incidence_model=solar_incidence_model,
                    zero_negative_solar_incidence_angle=zero_negative_solar_incidence_angle,
                    horizon_profile=horizon_profile,
                    shading_model=shading_model,
                    shading_states=shading_states,
                    solar_time_model=solar_time_model,
                    solar_constant=solar_constant,
                    perigee_offset=perigee_offset,
                    eccentricity_correction_factor=eccentricity_correction_factor,
                    angle_output_units=angle_output_units,
                    dtype=dtype,
                    array_backend=array_backend,
                    verbose=max(verbose, PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE),
                    log=log,
                )
                rear_side_diffuse_horizontal_irradiance_series = rear_side_calculated_diffuse_inclined_irradiance_series.components.get(
                    DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
                    numpy.array([]),
                )
                rear_side_diffuse_inclined_irradiance_series[mask_above_horizon] = (
                    rear_side_calculated_diffuse_inclined_irradiance_series.value[
                        mask_above_horizon
                    ]
                )  # .value is the diffuse irradiance series
                rear_side_diffuse_inclined_irradiance_before_reflectivity_series = rear_side_calculated_diffuse_inclined_irradiance_series.components.get(
                    DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                    numpy.array([]),
                )
                rear_side_diffuse_inclined_reflectivity_factor_series = rear_side_calculated_diffuse_inclined_irradiance_series.components.get(
                    REFLECTIVITY_FACTOR_COLUMN_NAME, numpy.array([])
                )
                rear_side_diffuse_inclined_reflectivity_series = rear_side_calculated_diffuse_inclined_irradiance_series.components.get(
                    REFLECTIVITY_EFFECT_COLUMN_NAME, numpy.array([])
                )

                if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
                    logger.debug(
                        "i [bold]Calculating[/bold] the [magenta]reflected inclined irradiance[/magenta] for daylight moments using Vogt et al. (2023)..."
                    )
                rear_side_calculated_ground_reflected_inclined_irradiance_series = calculate_rear_side_ground_reflected_inclined_irradiance_series(
                    longitude=longitude,
                    latitude=latitude,
                    elevation=elevation,
                    surface_orientation=surface_orientation,
                    surface_tilt=surface_tilt,
                    timestamps=timestamps,
                    timezone=timezone,
                    global_horizontal_irradiance_series=global_horizontal_irradiance,
                    direct_horizontal_irradiance_series=direct_horizontal_irradiance,
                    module_height=module_height,
                    module_length=module_length,
                    linke_turbidity_factor_series=linke_turbidity_factor_series,
                    apply_atmospheric_refraction=apply_atmospheric_refraction,
                    refracted_solar_zenith=refracted_solar_zenith,
                    albedo=albedo,
                    apply_reflectivity_factor=apply_reflectivity_factor,
                    solar_position_model=solar_position_model,
                    solar_time_model=solar_time_model,
                    solar_constant=solar_constant,
                    solar_altitude=solar_altitude_series.value,
                    solar_azimuth=solar_azimuth_series.value,
                    perigee_offset=perigee_offset,
                    eccentricity_correction_factor=eccentricity_correction_factor,
                    angle_output_units=angle_output_units,
                    dtype=dtype,
                    array_backend=array_backend,
                    verbose=max(verbose, PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE),
                    log=log,
                    fingerprint=fingerprint,
                )
                rear_side_ground_reflected_inclined_irradiance_series[
                    mask_above_horizon
                ] = rear_side_calculated_ground_reflected_inclined_irradiance_series.value[
                    mask_above_horizon
                ]  # .value is the ground reflected irradiance series
                rear_side_ground_reflected_inclined_irradiance_before_reflectivity_series = rear_side_calculated_ground_reflected_inclined_irradiance_series.components.get(
                    GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                    numpy.array([]),
                )
                rear_side_ground_reflected_inclined_reflectivity_factor_series = rear_side_calculated_ground_reflected_inclined_irradiance_series.components.get(
                    REFLECTIVITY_FACTOR_COLUMN_NAME,
                    numpy.array([]),
                )
                rear_side_ground_reflected_inclined_reflectivity_series = rear_side_calculated_ground_reflected_inclined_irradiance_series.components.get(
                    REFLECTIVITY_EFFECT_COLUMN_NAME,
                    numpy.array([]),
                )

        # sum components
        if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
            logger.debug(
                "\ni [bold]Calculating[/bold] the [magenta]global inclined irradiance[/magenta] .."
            )
        rear_side_global_inclined_irradiance_before_reflectivity_series = (  # Initial irradiance
            rear_side_direct_inclined_irradiance_before_reflectivity_series
            + rear_side_diffuse_inclined_irradiance_before_reflectivity_series
            + rear_side_ground_reflected_inclined_irradiance_before_reflectivity_series
        )
        rear_side_global_inclined_irradiance_series = (  # Results (after angular loss corrections)
            rear_side_direct_inclined_irradiance_series
            + rear_side_diffuse_inclined_irradiance_series
            + rear_side_ground_reflected_inclined_irradiance_series
        )
        rear_side_global_inclined_reflectivity_series = (  # Constant values
            rear_side_direct_inclined_reflectivity_series
            + rear_side_diffuse_inclined_reflectivity_series
            + rear_side_ground_reflected_inclined_reflectivity_series
        )

    if not power_model:
        if not efficiency:
            efficiency_factor_series = system_efficiency
        else:
            efficiency_factor_series = efficiency

    else:
        if photovoltaic_module_type == PhotovoltaicModuleType.Monofacial:
            effective_global_irradiance_series = calculate_spectrally_corrected_effective_irradiance(
                irradiance_series=global_inclined_irradiance_before_reflectivity_series,
                spectral_factor_series=spectral_factor_series,
                dtype=dtype,
                array_backend=array_backend,
                verbose=verbose,
                log=log,
                fingerprint=fingerprint,
            )
        else:
            effective_global_irradiance_series = calculate_spectrally_corrected_effective_irradiance(
                irradiance_series=global_inclined_irradiance_before_reflectivity_series
                + bifacialy_factor
                * rear_side_global_inclined_irradiance_before_reflectivity_series,
                spectral_factor_series=spectral_factor_series,
                dtype=dtype,
                array_backend=array_backend,
                verbose=verbose,
                log=log,
                fingerprint=fingerprint,
            )
        if efficiency:
            efficiency_factor_series = efficiency
        else:
            if photovoltaic_module_type == PhotovoltaicModuleType.Monofacial:
                efficiency_series = calculate_pv_efficiency_series(
                    front_side_irradiance_series=global_inclined_irradiance_series,
                    rear_side_irradiance_series=0,
                    photovoltaic_module=photovoltaic_module,
                    power_model=power_model,
                    temperature_model=temperature_model,
                    spectral_factor_series=spectral_factor_series,  # required for the Power model !
                    temperature_series=temperature_series,
                    standard_test_temperature=TEMPERATURE_AT_STANDARD_TEST_CONDITIONS,
                    wind_speed_series=wind_speed_series,
                    radiation_cutoff_threshold=radiation_cutoff_threshold,
                    dtype=dtype,
                    array_backend=array_backend,
                    verbose=verbose,
                    log=log,
                )
                efficiency_factor_series = efficiency_series.value
            else:
                efficiency_series = calculate_pv_efficiency_series(
                    front_side_irradiance_series=global_inclined_irradiance_series,
                    rear_side_irradiance_series=rear_side_global_inclined_irradiance_series,
                    photovoltaic_module=photovoltaic_module,
                    power_model=power_model,
                    temperature_model=temperature_model,
                    spectral_factor_series=spectral_factor_series,  # required for the Power model !
                    temperature_series=temperature_series,
                    standard_test_temperature=TEMPERATURE_AT_STANDARD_TEST_CONDITIONS,
                    wind_speed_series=wind_speed_series,
                    radiation_cutoff_threshold=radiation_cutoff_threshold,
                    dtype=dtype,
                    array_backend=array_backend,
                    verbose=verbose,
                    log=log,
                )
                efficiency_factor_series = efficiency_series.value

    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        logger.debug(
            "i [bold]Applying[/bold] [magenta]efficiency coefficients[/magenta] on the global inclined irradiance .."
        )
    # Power Model efficiency coefficients include temperature and low irradiance effect !
    if photovoltaic_module_type == PhotovoltaicModuleType.Monofacial:
        effective_global_inclined_irradiance_series = (
            global_inclined_irradiance_series * efficiency_factor_series
        )
        effective_direct_inclined_irradiance_series = (
            direct_inclined_irradiance_series * efficiency_factor_series
        )
        effective_diffuse_inclined_irradiance_series = (
            diffuse_inclined_irradiance_series * efficiency_factor_series
        )
        effective_ground_reflected_inclined_irradiance_series = (
            ground_reflected_inclined_irradiance_series * efficiency_factor_series
        )
        photovoltaic_power_output_without_system_loss_series = effective_global_inclined_irradiance_series  # Safer to deepcopy the efficiency_series which are modified _afer_ this point ?

    else:
        effective_global_inclined_irradiance_series = (
            global_inclined_irradiance_series
            + bifacialy_factor * rear_side_global_inclined_irradiance_series
        ) * efficiency_factor_series

        effective_direct_inclined_irradiance_series = (
            direct_inclined_irradiance_series
            + bifacialy_factor * rear_side_direct_inclined_irradiance_series
        ) * efficiency_factor_series

        effective_diffuse_inclined_irradiance_series = (
            diffuse_inclined_irradiance_series
            + bifacialy_factor * rear_side_diffuse_inclined_irradiance_series
        ) * efficiency_factor_series

        effective_ground_reflected_inclined_irradiance_series = (
            ground_reflected_inclined_irradiance_series
            + bifacialy_factor * rear_side_ground_reflected_inclined_irradiance_series
        ) * efficiency_factor_series

        photovoltaic_power_output_without_system_loss_series = (
            effective_global_inclined_irradiance_series
        )

    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        logger.debug(
            "i [bold]Applying[/bold] [magenta]system loss[/magenta] on the effective photovoltaic power .."
        )
    photovoltaic_power_output_series = (
        photovoltaic_power_output_without_system_loss_series
        * system_efficiency
        * peak_power
    )

    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        logger.debug("i [bold]Building the output[/bold] ..")

    # Keep incidence metadata available even when direct irradiance modelling was skipped
    # (e.g. all timesteps are shaded), so API keys don't degrade to NOT_AVAILABLE.
    incidence_series_for_output = NOT_AVAILABLE
    incidence_algorithm_for_output = NOT_AVAILABLE
    incidence_definition_for_output = NOT_AVAILABLE
    if hasattr(calculated_direct_inclined_irradiance_series, "components"):
        incidence_series_for_output = (
            calculated_direct_inclined_irradiance_series.components.get(
                INCIDENCE_COLUMN_NAME,
                NOT_AVAILABLE,
            )
        )
        incidence_algorithm_for_output = (
            calculated_direct_inclined_irradiance_series.components.get(
                INCIDENCE_ALGORITHM_COLUMN_NAME,
                NOT_AVAILABLE,
            )
        )
        incidence_definition_for_output = (
            calculated_direct_inclined_irradiance_series.components.get(
                INCIDENCE_DEFINITION,
                NOT_AVAILABLE,
            )
        )
    else:
        fallback_solar_incidence_series = model_solar_incidence_series(
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            timezone=timezone,
            surface_orientation=surface_orientation,
            surface_tilt=surface_tilt,
            solar_position_model=solar_position_model,
            solar_incidence_model=solar_incidence_model,
            horizon_profile=horizon_profile,
            shading_model=shading_model,
            solar_time_model=solar_time_model,
            apply_atmospheric_refraction=apply_atmospheric_refraction,
            refracted_solar_zenith=refracted_solar_zenith,
            zero_negative_solar_incidence_angle=zero_negative_solar_incidence_angle,
            perigee_offset=perigee_offset,
            eccentricity_correction_factor=eccentricity_correction_factor,
            dtype=dtype,
            array_backend=array_backend,
            validate_output=validate_output,
            verbose=0,
            log=log,
        )
        incidence_series_for_output = getattr(
            fallback_solar_incidence_series,
            angle_output_units,
            NOT_AVAILABLE,
        )
        incidence_algorithm_for_output = getattr(
            fallback_solar_incidence_series,
            "incidence_algorithm",
            NOT_AVAILABLE,
        )
        incidence_definition_for_output = getattr(
            fallback_solar_incidence_series,
            "definition",
            NOT_AVAILABLE,
        )

    components_container = {
        PHOTOVOLTAIC_POWER_NAME: lambda: {
            TITLE_KEY_NAME: PHOTOVOLTAIC_POWER_NAME,
            PHOTOVOLTAIC_POWER_COLUMN_NAME: photovoltaic_power_output_series,
            PEAK_POWER_COLUMN_NAME: peak_power,
            PEAK_POWER_UNIT_COLUMN_NAME: PEAK_POWER_UNIT,
            PHOTOVOLTAIC_MODULE_TYPE_NAME: photovoltaic_module_type.value,
            TECHNOLOGY_COLUMN_NAME: photovoltaic_module.value,
            POWER_MODEL_COLUMN_NAME: (
                power_model.value if power_model else NOT_AVAILABLE
            ),
        },
        "Power extended": lambda: (
            {
                PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: photovoltaic_power_output_without_system_loss_series,
            }
            if verbose > 1
            else {}
        ),
        "System loss": lambda: (
            {
                EFFICIENCY_COLUMN_NAME: efficiency_factor_series,
                SYSTEM_EFFICIENCY_COLUMN_NAME: system_efficiency,
            }
            if verbose > 2
            else {}
        ),
        "Effective irradiance": lambda: (
            {
                TITLE_KEY_NAME: PHOTOVOLTAIC_POWER_NAME + " & effective components",
                EFFECTIVE_GLOBAL_IRRADIANCE_COLUMN_NAME: effective_global_inclined_irradiance_series,
                EFFECTIVE_DIRECT_IRRADIANCE_COLUMN_NAME: effective_direct_inclined_irradiance_series,
                EFFECTIVE_DIFFUSE_IRRADIANCE_COLUMN_NAME: effective_diffuse_inclined_irradiance_series,
                EFFECTIVE_GROUND_REFLECTED_IRRADIANCE_COLUMN_NAME: effective_ground_reflected_inclined_irradiance_series,
                SPECTRAL_EFFECT_COLUMN_NAME: effective_global_irradiance_series.components.get(
                    SPECTRAL_EFFECT_COLUMN_NAME, numpy.array([])
                ),
                SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME: effective_global_irradiance_series.components.get(
                    SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME, numpy.array([])
                ),
                SPECTRAL_FACTOR_COLUMN_NAME: effective_global_irradiance_series.components.get(
                    SPECTRAL_FACTOR_COLUMN_NAME, numpy.array([])
                ),
            }
            if verbose > 3
            else {}
        ),
        "Inclined irradiance components after reflectivity": lambda: (
            {
                GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME: global_inclined_irradiance_series,
                DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME: direct_inclined_irradiance_series,
                DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME: diffuse_inclined_irradiance_series,
                GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME: ground_reflected_inclined_irradiance_series,
            }
            if verbose > 4
            else {}
        ),
        # NOTE ADDING METADATA FOR BI-FACIAL MODULES IF USER ASKED FOR IT
        "Rear side inclined irradiance components after reflectivity": lambda: (
            {
                REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME: rear_side_global_inclined_irradiance_series,
                REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME: rear_side_direct_inclined_irradiance_series,
                REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME: rear_side_diffuse_inclined_irradiance_series,
                REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME: rear_side_ground_reflected_inclined_irradiance_series,
            }
            if verbose > 4
            and photovoltaic_module_type == PhotovoltaicModuleType.Bifacial
            else {}
        ),
        # Keep reflectivity with the before-reflectivity block (verbose > 5) so
        # energy analysis can run at the same verbosity without bumping to 9.
        "Reflectivity": lambda: (
            {
                REFLECTIVITY_COLUMN_NAME: global_inclined_reflectivity_series,
                DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME: direct_inclined_reflectivity_series,
                DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME: diffuse_inclined_reflectivity_series,
                GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME: ground_reflected_inclined_reflectivity_series,
                DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME: direct_inclined_reflectivity_factor_series,
                DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME: diffuse_inclined_reflectivity_factor_series,
                GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME: ground_reflected_inclined_reflectivity_factor_series,
            }
            if verbose > 5 and apply_reflectivity_factor
            else {}
        ),
        # NOTE ADDING METADATA FOR BI-FACIAL MODULES IF USER ASKED FOR IT
        "Rear side reflectivity": lambda: (
            {
                REAR_SIDE_REFLECTIVITY_COLUMN_NAME: rear_side_global_inclined_reflectivity_series,
                REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME: rear_side_direct_inclined_reflectivity_series,
                REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME: rear_side_diffuse_inclined_reflectivity_series,
                REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME: rear_side_ground_reflected_inclined_reflectivity_series,
                REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME: rear_side_direct_inclined_reflectivity_factor_series,
                REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME: rear_side_diffuse_inclined_reflectivity_factor_series,
                REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME: rear_side_ground_reflected_inclined_reflectivity_factor_series,
            }
            if verbose > 5
            and apply_reflectivity_factor
            and photovoltaic_module_type == PhotovoltaicModuleType.Bifacial
            else {}
        ),
        "Inclined irradiance before reflectivity": lambda: (
            {
                GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: global_inclined_irradiance_before_reflectivity_series,
                DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: direct_inclined_irradiance_before_reflectivity_series,
                DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: diffuse_inclined_irradiance_before_reflectivity_series,
                GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: ground_reflected_inclined_irradiance_before_reflectivity_series,
            }
            if verbose > 5 and apply_reflectivity_factor
            else {}
        ),
        # NOTE ADDING METADATA FOR BI-FACIAL MODULES IF USER ASKED FOR IT
        "Rear side inclined irradiance before reflectivity": lambda: (
            {
                REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: rear_side_global_inclined_irradiance_before_reflectivity_series,
                REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: rear_side_direct_inclined_irradiance_before_reflectivity_series,
                REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: rear_side_diffuse_inclined_irradiance_before_reflectivity_series,
                REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: rear_side_ground_reflected_inclined_irradiance_before_reflectivity_series,
            }
            if verbose > 5
            and apply_reflectivity_factor
            and photovoltaic_module_type == PhotovoltaicModuleType.Bifacial
            else {}
        ),
        "Horizontal irradiance components": lambda: (
            {
                DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME: direct_horizontal_irradiance_series,
                DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME: diffuse_horizontal_irradiance_series,
                # Ground-Reflected Horizontal Irradiance is zero for horizontal surfaces !
            }
            if verbose > 6
            else {}
        ),
        "Rear side horizontal irradiance components": lambda: (
            {
                REAR_SIDE_DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME: rear_side_direct_horizontal_irradiance_series,
                REAR_SIDE_DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME: rear_side_diffuse_horizontal_irradiance_series,
            }
            if verbose > 6
            and photovoltaic_module_type == PhotovoltaicModuleType.Bifacial
            else {}
        ),
        "Meteorological variables": lambda: (
            {
                TEMPERATURE_COLUMN_NAME: temperature_series.value,
                WIND_SPEED_COLUMN_NAME: wind_speed_series.value,
            }
            if verbose > 6
            else {}
        ),
        "Solar position": lambda: (
            {
                INCIDENCE_COLUMN_NAME: incidence_series_for_output,
                ALTITUDE_COLUMN_NAME: getattr(
                    solar_altitude_series, angle_output_units
                ),
                AZIMUTH_COLUMN_NAME: getattr(solar_azimuth_series, angle_output_units),
                **generate_dictionary_of_surface_in_shade_series(
                    surface_in_shade_series,
                    angle_output_units,
                ),
            }
            if verbose > 9
            else {}
        ),
        "Surface Position Metadata": lambda: (
            {
                # Face pose: scalar for Fixed, hourly series for Tracking.
                SURFACE_ORIENTATION_COLUMN_NAME: convert_angles_to_degrees_if_requested(
                    (
                        tracked_surface_orientation_series
                        if mounting == MountingType.tracking
                        else surface_orientation_metadata
                    ),
                    angle_output_units,
                ),
                SURFACE_TILT_COLUMN_NAME: convert_angles_to_degrees_if_requested(
                    (
                        tracked_surface_tilt_series
                        if mounting == MountingType.tracking
                        else surface_tilt_metadata
                    ),
                    angle_output_units,
                ),
                MOUNTING_COLUMN_NAME: mounting.value,
                **(
                    {TRACKING_TYPE_COLUMN_NAME: tracking_type.value}
                    if tracking_type is not None
                    else {}
                ),
                **(
                    {
                        AXIS_TILT_COLUMN_NAME: convert_float_to_degrees_if_requested(
                            surface_tilt_metadata, angle_output_units
                        )
                    }
                    if tracking_type
                    in (TrackingType.vertical, TrackingType.inclined)
                    else {}
                ),
                SHADING_ALGORITHM_COLUMN_NAME: (
                    surface_in_shade_series.shading_algorithm
                    if horizon_profile is not None
                    else "Not performed"
                ),
                SHADING_STATES_COLUMN_NAME: (
                    shading_states if shading_states else NOT_AVAILABLE
                ),
            }
        ),
        "Tracked poses": lambda: (
            {
                # Always radians — CLI uniplot converts with angle_output_units.
                TRACKED_SURFACE_ORIENTATION_COLUMN_NAME: tracked_surface_orientation_series,
                TRACKED_SURFACE_TILT_COLUMN_NAME: tracked_surface_tilt_series,
                # Radians; daytime pose plots mask on altitude, not tilt.
                TRACKED_POSE_SOLAR_ALTITUDE_COLUMN_NAME: solar_altitude_series.radians,
            }
            if tracked_surface_tilt_series is not None
            else {}
        ),
        "Surface position": lambda: (
            {
                SURFACE_IN_SHADE_COLUMN_NAME: surface_in_shade_series.value,
                SUN_HORIZON_POSITION_COLUMN_NAME: sun_horizon_position_series.tolist(),
            }
            if verbose > 1
            else {}
        ),
        "Solar Position Metadata": lambda: {
            UNITS_COLUMN_NAME: angle_output_units,
            INCIDENCE_ALGORITHM_COLUMN_NAME: incidence_algorithm_for_output,
            INCIDENCE_DEFINITION_COLUMN_NAME: incidence_definition_for_output,
            SUN_HORIZON_POSITIONS_NAME: sun_horizon_positions,  # Requested positions
            AZIMUTH_ORIGIN_COLUMN_NAME: getattr(solar_azimuth_series, "origin"),
            POSITION_ALGORITHM_COLUMN_NAME: solar_altitude_series.position_algorithm,
            TIME_ALGORITHM_COLUMN_NAME: solar_altitude_series.timing_algorithm,
            SOLAR_CONSTANT_COLUMN_NAME: solar_constant,
            PERIGEE_OFFSET_COLUMN_NAME: perigee_offset,
            ECCENTRICITY_CORRECTION_FACTOR_COLUMN_NAME: eccentricity_correction_factor,
        },
        "Fingerprint": lambda: (
            {
                FINGERPRINT_COLUMN_NAME: generate_hash(
                    photovoltaic_power_output_series
                ),
            }
            if fingerprint
            else {}
        ),
    }

    components = {}
    for _, component in components_container.items():
        components.update(component())

    data_frequency, _ = resolve_frequency_from_data(timestamps, None)
    components[FREQUENCY_COLUMN_NAME] = data_frequency

    # Overwrite the direct irradiance 'components' with the global ones !
    # components = components | calculated_direct_inclined_irradiance_series.components

    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    if profile:
        import io
        import pstats

        pr.disable()

        # write profiling statistics to file
        profile_filename = "profiling_stats.prof"
        pr.dump_stats(profile_filename)
        print(f"Profiling statistics saved to {profile_filename}")

        s = io.StringIO()
        sortby = pstats.SortKey.CUMULATIVE
        ps = pstats.Stats(pr, stream=s).sort_stats(sortby)
        ps.print_stats()

        if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
            print(s.getvalue())

    log_data_fingerprint(
        data=photovoltaic_power_output_series,
        log_level=log,
        hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
    )

    return PhotovoltaicPower(
        value=photovoltaic_power_output_series,
        unit=PHOTOVOLTAIC_POWER_UNIT,
        position_algorithm="",
        timing_algorithm="",
        elevation=elevation,
        surface_orientation=surface_orientation,
        surface_tilt=surface_tilt,
        irradiance=global_inclined_irradiance_series,
        components=components,
    )
