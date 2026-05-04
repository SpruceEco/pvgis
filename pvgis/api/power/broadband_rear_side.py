from pathlib import Path
from typing import List
from zoneinfo import ZoneInfo
from math import pi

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
from pvgis.api.irradiance.diffuse.inclined import (
    calculate_diffuse_inclined_irradiance_series,
)
from pvgis.api.irradiance.direct.inclined import (
    calculate_direct_inclined_irradiance_series,
)
from pvgis.api.irradiance.models import (
    MethodForInexactMatches,
    ModuleTemperatureAlgorithm,
)
from pvgis.api.irradiance.reflected import (
    calculate_ground_reflected_inclined_irradiance_series,
)
from pvgis.api.position.output import (
    generate_dictionary_of_surface_in_shade_series,
)
from pvgis.api.performance.models import PhotovoltaicModulePerformanceModel
from pvgis.api.position.altitude import model_solar_altitude_series
from pvgis.api.position.azimuth import model_solar_azimuth_series
from pvgis.api.position.models import (
    SOLAR_POSITION_ALGORITHM_DEFAULT,
    SOLAR_TIME_ALGORITHM_DEFAULT,
    SUN_HORIZON_POSITION_DEFAULT,
    ShadingModel,
    ShadingState,
    SolarIncidenceModel,
    SolarPositionModel,
    SunHorizonPositionModel,
    SolarTimeModel,
    select_models,
)
from pvgis.api.position.shading import model_surface_in_shade_series
from pvgis.api.power.efficiency import (
    calculate_pv_efficiency_series,
    calculate_spectrally_corrected_effective_irradiance,
)
from pvgis.api.power.photovoltaic_module import (
    PhotovoltaicModuleModel,
    PhotovoltaicModuleType,
)
from pvgis.api.utilities.conversions import (
    convert_float_to_degrees_if_requested,
)
from pvgis.constants import (
    ABOVE_HORIZON_COLUMN_NAME,
    ALBEDO_DEFAULT,
    ALTITUDE_COLUMN_NAME,
    ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
    ARRAY_BACKEND_DEFAULT,
    ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    AZIMUTH_COLUMN_NAME,
    AZIMUTH_ORIGIN_COLUMN_NAME,
    BELOW_HORIZON_COLUMN_NAME,
    DATA_TYPE_DEFAULT,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    DO_NOT_ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    ECCENTRICITY_CORRECTION_FACTOR,
    ECCENTRICITY_CORRECTION_FACTOR_COLUMN_NAME,
    EFFICIENCY_FACTOR_DEFAULT,
    FINGERPRINT_COLUMN_NAME,
    FINGERPRINT_FLAG_DEFAULT,
    HASH_AFTER_THIS_VERBOSITY_LEVEL,
    IN_MEMORY_FLAG_DEFAULT,
    INCIDENCE_ALGORITHM_COLUMN_NAME,
    INCIDENCE_COLUMN_NAME,
    INCIDENCE_DEFINITION,
    LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    LOG_LEVEL_DEFAULT,
    LOW_ANGLE_COLUMN_NAME,
    MASK_AND_SCALE_FLAG_DEFAULT,
    MULTI_THREAD_FLAG_DEFAULT,
    NEIGHBOR_LOOKUP_DEFAULT,
    NOT_AVAILABLE,
    PEAK_POWER_COLUMN_NAME,
    PEAK_POWER_DEFAULT,
    PEAK_POWER_UNIT_NAME,
    PEAK_POWER_UNIT,
    PERIGEE_OFFSET,
    PERIGEE_OFFSET_COLUMN_NAME,
    PHOTOVOLTAIC_MODULE_TYPE_NAME,
    REAR_SIDE_DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_DIRECT_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFICIENCY_FACTOR_DEFAULT,
    REAR_SIDE_PHOTOVOLTAIC_POWER_NAME,
    POSITION_ALGORITHM_COLUMN_NAME,
    POWER_MODEL_COLUMN_NAME,
    POWER_UNIT,
    RADIANS,
    RADIATION_CUTOFF_THRESHHOLD,
    REAR_SIDE_DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_DIFFUSE_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_GLOBAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_REFLECTED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFICIENCY_COLUMN_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_PHOTOVOLTAIC_POWER_COLUMN_NAME,
    REAR_SIDE_PHOTOVOLTAIC_POWER_NAME,
    REAR_SIDE_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    REAR_SIDE_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_EFFECT_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_FACTOR_COLUMN_NAME,
    REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REFLECTIVITY_COLUMN_NAME,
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
    REAR_SIDE_SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_ORIENTATION_DEFAULT,
    REAR_SIDE_SURFACE_TILT_COLUMN_NAME,
    SURFACE_TILT_DEFAULT,
    SYSTEM_EFFICIENCY_COLUMN_NAME,
    SYSTEM_EFFICIENCY_DEFAULT,
    TECHNOLOGY_NAME,
    TEMPERATURE_COLUMN_NAME,
    TEMPERATURE_DEFAULT,
    TIME_ALGORITHM_COLUMN_NAME,
    TITLE_KEY_NAME,
    TOLERANCE_DEFAULT,
    UNIT_NAME,
    VERBOSE_LEVEL_DEFAULT,
    WIND_SPEED_COLUMN_NAME,
    WIND_SPEED_DEFAULT,
    ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    cPROFILE_FLAG_DEFAULT,
    VALIDATE_OUTPUT_DEFAULT,
    MODULE_HEIGHT_DEFAULT,
    MODULE_LENGTH_DEFAULT,
    BIFACIALY_FACTOR_DEFAULT,
    REAR_SIDE_PEAK_POWER_COLUMN_NAME,
)
from pvgis.log import log_data_fingerprint, log_function_call, logger
from pvgis.core.arrays import create_array
from pvgis.core.hashing import generate_hash
from pvgis.core.caching import custom_cached
from pvgis.api.irradiance.reflected import (
    calculate_rear_side_ground_reflected_inclined_irradiance_series,
)


@log_function_call
# @custom_cached
def calculate_rear_side_photovoltaic_power_output_series(
    longitude: float,
    latitude: float,
    elevation: float,
    surface_orientation: SurfaceOrientation = SURFACE_ORIENTATION_DEFAULT,  # Front side orientation
    surface_tilt: SurfaceTilt = SURFACE_TILT_DEFAULT,  # Front side tilt
    timestamps: DatetimeIndex | None = DatetimeIndex([Timestamp.now(tz="UTC")]),
    timezone: ZoneInfo = ZoneInfo("UTC"),
    global_horizontal_irradiance: ndarray | Path | None = None,
    direct_horizontal_irradiance: ndarray | Path | None = None,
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
    photovoltaic_module_type: PhotovoltaicModuleType = PhotovoltaicModuleType.Bifacial,
    module_height: float = MODULE_HEIGHT_DEFAULT,
    module_length: float = MODULE_LENGTH_DEFAULT,
    bifacialy_factor: float = BIFACIALY_FACTOR_DEFAULT,
    photovoltaic_module: PhotovoltaicModuleModel = PhotovoltaicModuleModel.CSI_FREE_STANDING,
    apply_atmospheric_refraction: bool = ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    refracted_solar_zenith: float | None = REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    albedo: float | None = ALBEDO_DEFAULT,
    apply_reflectivity_factor: bool = ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
    solar_position_model: SolarPositionModel = SOLAR_POSITION_ALGORITHM_DEFAULT,
    sun_horizon_position: List[SunHorizonPositionModel] = SUN_HORIZON_POSITION_DEFAULT,
    solar_incidence_model: SolarIncidenceModel = SolarIncidenceModel.iqbal,
    zero_negative_solar_incidence_angle: bool = DO_NOT_ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,  # On purpose so !
    solar_time_model: SolarTimeModel = SOLAR_TIME_ALGORITHM_DEFAULT,
    solar_constant: float = SOLAR_CONSTANT,
    perigee_offset: float = PERIGEE_OFFSET,
    eccentricity_correction_factor: float = ECCENTRICITY_CORRECTION_FACTOR,
    horizon_profile: DataArray | None = None,
    shading_model: ShadingModel = ShadingModel.pvgis,
    shading_states: List[ShadingState] = [ShadingState.all],  # make it a set ?
    angle_output_units: str = RADIANS,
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
    if profile:
        import cProfile

        pr = cProfile.Profile()
        pr.enable()

    rear_side_effective_global_irradiance_series = calculate_spectrally_corrected_effective_irradiance(
        irradiance_series=rear_side_global_inclined_irradiance_before_reflectivity_series
        * bifacialy_factor,
        spectral_factor_series=spectral_factor_series,
        dtype=dtype,
        array_backend=array_backend,
        verbose=verbose,
        log=log,
        fingerprint=fingerprint,
    )
    if efficiency:
        rear_side_efficiency_factor_series = efficiency
    else:
        rear_side_efficiency_series = calculate_pv_efficiency_series(
            front_side_irradiance_series=rear_side_global_inclined_irradiance_series,
            rear_side_irradiance_series=0,
            photovoltaic_module=photovoltaic_module,
            power_model=power_model,
            temperature_model=temperature_model,
            spectral_factor_series=spectral_factor_series,
            temperature_series=temperature_series,
            standard_test_temperature=TEMPERATURE_DEFAULT,
            wind_speed_series=wind_speed_series,
            radiation_cutoff_threshold=radiation_cutoff_threshold,
            dtype=dtype,
            array_backend=array_backend,
            verbose=verbose,
            log=log,
        )
        rear_side_efficiency_factor_series = rear_side_efficiency_series.value

    rear_side_photovoltaic_power_output_without_system_loss_series = (
        rear_side_effective_global_irradiance_series.value
        * rear_side_efficiency_factor_series
    )
    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        logger.debug(
            "i [bold]Applying[/bold] [magenta]system loss[/magenta] on the effective photovoltaic power .."
        )
    rear_side_photovoltaic_power_output_series = (
        rear_side_photovoltaic_power_output_without_system_loss_series
        * system_efficiency
    )

    if verbose > HASH_AFTER_THIS_VERBOSITY_LEVEL:
        logger.debug("i [bold]Building the output[/bold] ..")

    components_container = {
        REAR_SIDE_PHOTOVOLTAIC_POWER_NAME: lambda: {
            TITLE_KEY_NAME: REAR_SIDE_PHOTOVOLTAIC_POWER_NAME,
            REAR_SIDE_PHOTOVOLTAIC_POWER_COLUMN_NAME: rear_side_photovoltaic_power_output_series,
            PHOTOVOLTAIC_MODULE_TYPE_NAME: photovoltaic_module_type.value,
            TECHNOLOGY_NAME: photovoltaic_module.value,
            REAR_SIDE_PEAK_POWER_COLUMN_NAME: peak_power,
            PEAK_POWER_UNIT_NAME: PEAK_POWER_UNIT,
            POWER_MODEL_COLUMN_NAME: (
                power_model.value if power_model else NOT_AVAILABLE
            ),
        },  # if verbose > 0 else {},
        "Power extended": lambda: (
            {
                REAR_SIDE_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: rear_side_photovoltaic_power_output_without_system_loss_series,
            }
            if verbose > 1
            else {}
        ),
        "System loss": lambda: (
            {
                REAR_SIDE_EFFICIENCY_COLUMN_NAME: rear_side_efficiency_factor_series,
                SYSTEM_EFFICIENCY_COLUMN_NAME: system_efficiency,
            }
            if verbose > 2
            else {}
        ),
        "Effective irradiance": lambda: (
            {
                TITLE_KEY_NAME: REAR_SIDE_PHOTOVOLTAIC_POWER_NAME
                + " & effective components",
                REAR_SIDE_EFFECTIVE_GLOBAL_IRRADIANCE_COLUMN_NAME: rear_side_global_inclined_irradiance_series
                * rear_side_efficiency_factor_series,
                REAR_SIDE_EFFECTIVE_DIRECT_IRRADIANCE_COLUMN_NAME: rear_side_direct_inclined_irradiance_series
                * rear_side_efficiency_factor_series,
                REAR_SIDE_EFFECTIVE_DIRECT_IRRADIANCE_COLUMN_NAME: rear_side_diffuse_inclined_irradiance_series
                * rear_side_efficiency_factor_series,
                REAR_SIDE_EFFECTIVE_REFLECTED_IRRADIANCE_COLUMN_NAME: rear_side_ground_reflected_inclined_irradiance_series
                * rear_side_efficiency_factor_series,
                REAR_SIDE_SPECTRAL_EFFECT_COLUMN_NAME: rear_side_effective_global_irradiance_series.components.get(
                    SPECTRAL_EFFECT_COLUMN_NAME,
                    numpy.array(
                        []
                    ),  # NOTE we use SPECTRAL_EFFECT_COLUMN_NAME constant since there is no reason to pass whether is front or rear side to calculate_spectrally_corrected_effective_irradiance() function
                ),
                REAR_SIDE_SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME: rear_side_effective_global_irradiance_series.components.get(
                    SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME,
                    numpy.array(
                        []
                    ),  # NOTE we use SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME constant since there is no reason to pass whether is front or rear side to calculate_spectrally_corrected_effective_irradiance() function
                ),
                REAR_SIDE_SPECTRAL_FACTOR_COLUMN_NAME: rear_side_effective_global_irradiance_series.components.get(
                    SPECTRAL_FACTOR_COLUMN_NAME,
                    numpy.array(
                        []
                    ),  # NOTE we use SPECTRAL_FACTOR_COLUMN_NAME constant since there is no reason to pass whether is front or rear side to calculate_spectrally_corrected_effective_irradiance() function
                ),
            }
            if verbose > 3
            else {}
        ),
        "Reflectivity": lambda: (
            {
                REAR_SIDE_REFLECTIVITY_COLUMN_NAME: rear_side_global_inclined_reflectivity_series,
                REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_COLUMN_NAME: rear_side_direct_inclined_reflectivity_factor_series,
                REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_COLUMN_NAME: rear_side_diffuse_inclined_reflectivity_factor_series,
                REAR_SIDE_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_COLUMN_NAME: rear_side_ground_reflected_inclined_reflectivity_factor_series,
            }
            if verbose > 6 and apply_reflectivity_factor
            else {}
        ),
        "Inclined irradiance components": lambda: (
            {
                REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME: rear_side_global_inclined_irradiance_series,
                REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME: rear_side_direct_inclined_irradiance_series,
                REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME: rear_side_diffuse_inclined_irradiance_series,
                REAR_SIDE_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME: rear_side_ground_reflected_inclined_irradiance_series,
            }
            if verbose > 4
            else {}
        ),
        "Effective inclined irradiance": lambda: (
            {
                TITLE_KEY_NAME: REAR_SIDE_PHOTOVOLTAIC_POWER_NAME
                + ", effective & in-plane irradiance components",
                REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: rear_side_global_inclined_irradiance_before_reflectivity_series,
                REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: rear_side_direct_inclined_irradiance_before_reflectivity_series,
                REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: rear_side_diffuse_inclined_irradiance_before_reflectivity_series,
                REAR_SIDE_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: rear_side_ground_reflected_inclined_irradiance_before_reflectivity_series,
            }
            if verbose > 5 and apply_reflectivity_factor
            else {}
        ),
        "Horizontal irradiance components": lambda: (
            {
                REAR_SIDE_DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME: rear_side_direct_horizontal_irradiance_series,
                REAR_SIDE_DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME: rear_side_diffuse_horizontal_irradiance_series,
                # Ground-Reflected Horizontal Irradiance is zero for horizontal surfaces !
            }
            if verbose > 6
            else {}
        ),
        "Meteorological variables": lambda: (
            {
                TEMPERATURE_COLUMN_NAME: temperature_series.value,
                WIND_SPEED_COLUMN_NAME: wind_speed_series.value,
            }
            if verbose > 7
            else {}
        ),
        "Solar position": lambda: (
            {
                INCIDENCE_COLUMN_NAME: (
                    rear_side_calculated_direct_inclined_irradiance_series.components[
                        INCIDENCE_COLUMN_NAME
                    ]
                    if hasattr(
                        rear_side_calculated_direct_inclined_irradiance_series,
                        "components",
                    )
                    else NOT_AVAILABLE
                ),
                ALTITUDE_COLUMN_NAME: getattr(
                    solar_altitude_series, angle_output_units
                ),
                AZIMUTH_COLUMN_NAME: getattr(solar_azimuth_series, angle_output_units),
                SUN_HORIZON_POSITION_COLUMN_NAME: sun_horizon_position_series,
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
                REAR_SIDE_SURFACE_ORIENTATION_COLUMN_NAME: convert_float_to_degrees_if_requested(
                    surface_orientation, angle_output_units
                ),
                REAR_SIDE_SURFACE_TILT_COLUMN_NAME: convert_float_to_degrees_if_requested(
                    surface_tilt, angle_output_units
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
            if verbose
            else {}
        ),
        "Surface position": lambda: (
            {
                SURFACE_IN_SHADE_COLUMN_NAME: surface_in_shade_series.value,
            }
            if verbose > 1
            else {}
        ),
        "Solar Position Metadata": lambda: {
            UNIT_NAME: angle_output_units,
            INCIDENCE_ALGORITHM_COLUMN_NAME: (
                rear_side_calculated_direct_inclined_irradiance_series.components[
                    INCIDENCE_ALGORITHM_COLUMN_NAME
                ]
                if hasattr(
                    rear_side_calculated_direct_inclined_irradiance_series, "components"
                )
                else NOT_AVAILABLE
            ),
            INCIDENCE_DEFINITION: (
                rear_side_calculated_direct_inclined_irradiance_series.components[
                    INCIDENCE_DEFINITION
                ]
                if hasattr(
                    rear_side_calculated_direct_inclined_irradiance_series, "components"
                )
                else NOT_AVAILABLE
            ),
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
                    rear_side_photovoltaic_power_output_series
                ),
            }
            if fingerprint
            else {}
        ),
    }

    components = {}
    for _, component in components_container.items():
        components.update(component())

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
        data=rear_side_photovoltaic_power_output_series,
        log_level=log,
        hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
    )

    return PhotovoltaicPower(
        value=rear_side_photovoltaic_power_output_series,
        unit=POWER_UNIT,
        position_algorithm="",
        timing_algorithm="",
        elevation=elevation,
        surface_orientation=rear_side_surface_orientation,
        surface_tilt=rear_side_surface_tilt,
        irradiance=rear_side_global_inclined_irradiance_series,
        components=components,
    )
