from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from devtools import debug
from numpy import ndarray, where
from pandas import DatetimeIndex, Timestamp

from pvgis.api.surface.tracking import as_radians_array

from pvgis import (
    DiffuseIrradiance,
    ExtraterrestrialIrradiance,
    GroundReflectedIrradiance,
    Irradiance,
    LinkeTurbidityFactor,
    SolarAltitude,
    SolarAzimuth,
    SolarIncidence,
    SurfaceOrientation,
    SurfaceTilt,
)
from pvgis.algorithms.martin_ruiz.reflectivity import (
    calculate_reflectivity_effect,
    calculate_reflectivity_effect_percentage,
    calculate_reflectivity_factor_for_nondirect_irradiance,
)
from pvgis.algorithms.pvgis.diffuse.horizontal_from_external_series import (
    calculate_diffuse_horizontal_component_from_external_series_pvgis,
)
from pvgis.algorithms.pvgis.ground_reflected import (
    calculate_ground_module_view_factors,
    calculate_ground_reflected_inclined_irradiance_series_pvgis,
    calculate_rear_side_ground_reflected_inclined_irradiance_series_vogt,
)
from pvgis.api.irradiance.diffuse.horizontal import (
    calculate_diffuse_horizontal_irradiance_series,
)
from pvgis.api.irradiance.direct.horizontal import (
    calculate_direct_horizontal_irradiance_series,
)
from pvgis.api.position.models import SolarPositionModel, SolarTimeModel
from pvgis.api.utilities.conversions import (
    convert_float_to_degrees_if_requested,
)
from pvgis.constants import (
    ALBEDO_COLUMN_NAME,
    ALBEDO_DEFAULT,
    ANGLE_UNITS_COLUMN_NAME,
    ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
    ARRAY_BACKEND_DEFAULT,
    ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    CLEAR_SKY_INDEX_MODELLING_NAME,
    DATA_TYPE_DEFAULT,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    ECCENTRICITY_CORRECTION_FACTOR,
    FINGERPRINT_COLUMN_NAME,
    FINGERPRINT_FLAG_DEFAULT,
    GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    HASH_AFTER_THIS_VERBOSITY_LEVEL,
    HOFIERKA_2002,
    IRRADIANCE_UNIT,
    LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    LOG_LEVEL_DEFAULT,
    MODULE_HEIGHT_DEFAULT,
    MODULE_LENGTH_DEFAULT,
    NOT_AVAILABLE,
    PERIGEE_OFFSET,
    POSITION_ALGORITHM_COLUMN_NAME,
    RADIANS,
    RADIATION_MODEL_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME,
    REFLECTIVITY_EFFECT_COLUMN_NAME,
    REFLECTIVITY_FACTOR_COLUMN_NAME,
    REFLECTIVITY_PERCENTAGE_COLUMN_NAME,
    REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    SOLAR_CONSTANT,
    SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_ORIENTATION_DEFAULT,
    SURFACE_TILT_COLUMN_NAME,
    SURFACE_TILT_DEFAULT,
    SURFACE_TILT_HORIZONTALLY_FLAT_PANEL_THRESHOLD,
    TIME_ALGORITHM_COLUMN_NAME,
    TITLE_KEY_NAME,
    VERBOSE_LEVEL_DEFAULT,
    VIEW_FRACTION_COLUMN_NAME,
)
from pvgis.core.arrays import create_array
from pvgis.core.hashing import generate_hash
from pvgis.log import log_data_fingerprint, log_function_call, logger


def apply_reflectivity_factor_for_nondirect_irradiance(
    ground_reflected_inclined_irradiance_series: ndarray,
    surface_tilt: float = SURFACE_TILT_DEFAULT,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
):
    """
    This isn't the cleanest solution ever ! ------------------------- ReviewMe

    """
    # sin(β) + (β - sin(β)) / (1 - cos(β)). The denominator is 0 for a flat
    # surface (β = 0), which the optimiser hits on the rear side when the
    # front tilt is π. The limit of the expression there is 0.
    tilt = as_radians_array(surface_tilt)
    sine_tilt = np.sin(tilt)
    one_minus_cosine_tilt = 1.0 - np.cos(tilt)
    with np.errstate(divide="ignore", invalid="ignore"):
        ground_reflected_irradiance_reflectivity_coefficient = np.where(
            one_minus_cosine_tilt == 0,
            0.0,
            sine_tilt + (tilt - sine_tilt) / one_minus_cosine_tilt,
        )

    # The reflectivity factor (scalar or per-timestep for tracking poses)
    ground_reflected_inclined_irradiance_reflectivity_factor = (
        calculate_reflectivity_factor_for_nondirect_irradiance(
            indirect_angular_loss_coefficient=ground_reflected_irradiance_reflectivity_coefficient,
        )
    )

    factor = np.asarray(
        ground_reflected_inclined_irradiance_reflectivity_factor, dtype=float
    )
    if factor.ndim == 0 or factor.size == 1:
        ground_reflected_inclined_irradiance_reflectivity_factor_series = create_array(
            ground_reflected_inclined_irradiance_series.shape,
            dtype=dtype,
            init_method=float(factor.reshape(-1)[0]),
            backend=array_backend,
        )
    else:
        ground_reflected_inclined_irradiance_reflectivity_factor_series = np.asarray(
            factor, dtype=dtype
        ).reshape(ground_reflected_inclined_irradiance_series.shape)

    # Apply the reflectivity time series
    ground_reflected_inclined_irradiance_series *= (
        ground_reflected_inclined_irradiance_reflectivity_factor_series
    )

    # What is the unmodified quantity ?
    ground_reflected_inclined_irradiance_before_reflectivity_series = where(
        ground_reflected_inclined_irradiance_reflectivity_factor_series != 0,
        ground_reflected_inclined_irradiance_series
        / ground_reflected_inclined_irradiance_reflectivity_factor_series,
        0,
    )

    # The net effect
    reflectivity_effect = calculate_reflectivity_effect(
        irradiance=ground_reflected_inclined_irradiance_before_reflectivity_series,
        reflectivity=ground_reflected_inclined_irradiance_reflectivity_factor_series,
    )

    # Percentage of the net effect
    reflectivity_effect_percentage = calculate_reflectivity_effect_percentage(
        irradiance=ground_reflected_inclined_irradiance_before_reflectivity_series,
        reflectivity=ground_reflected_inclined_irradiance_reflectivity_factor_series,
    )

    return (
        ground_reflected_inclined_irradiance_series,  # Results (after angular loss corrections)
        ground_reflected_inclined_irradiance_reflectivity_factor_series,  # Constant values
        ground_reflected_inclined_irradiance_before_reflectivity_series,  # Initial irradiance
        reflectivity_effect,
        reflectivity_effect_percentage,
    )


@log_function_call
def calculate_ground_reflected_inclined_irradiance_series(
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps: DatetimeIndex | None = DatetimeIndex([Timestamp.now(tz="UTC")]),
    timezone: ZoneInfo | None = None,
    surface_orientation: float = SURFACE_ORIENTATION_DEFAULT,
    surface_tilt: float = SURFACE_TILT_DEFAULT,
    surface_tilt_threshold=SURFACE_TILT_HORIZONTALLY_FLAT_PANEL_THRESHOLD,
    linke_turbidity_factor_series: LinkeTurbidityFactor = LINKE_TURBIDITY_TIME_SERIES_DEFAULT,  # Changed this to np.ndarray
    apply_atmospheric_refraction: bool = ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    refracted_solar_zenith: (
        float | None
    ) = REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,  # radians
    albedo: float | None = ALBEDO_DEFAULT,
    global_horizontal_irradiance: ndarray | Path | None = None,
    apply_reflectivity_factor: bool = ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
    solar_position_model: SolarPositionModel = SolarPositionModel.noaa,
    solar_time_model: SolarTimeModel = SolarTimeModel.noaa,
    solar_constant: float = SOLAR_CONSTANT,
    perigee_offset: float = PERIGEE_OFFSET,
    eccentricity_correction_factor: float = ECCENTRICITY_CORRECTION_FACTOR,
    angle_output_units: str = RADIANS,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    fingerprint: bool = FINGERPRINT_FLAG_DEFAULT,
):
    """Calculate the clear-sky diffuse ground reflected irradiance on an inclined surface (Ri).

    The calculation relies on an isotropic assumption. The ground reflected
    clear-sky irradiance received on an inclined surface [W.m-2] is
    proportional to the global horizontal irradiance Ghc, to the mean ground
    albedo ρg and a fraction of the ground viewed by an inclined surface
    rg(γN).

    """
    # Default array parameters
    array_parameters = {
        "shape": timestamps.shape,
        "dtype": dtype,
        "backend": array_backend,
        "init_method": "zeros",
    }
    # In order to avoid unbound errors
    ground_reflected_inclined_irradiance_series = create_array(**array_parameters)
    ground_reflected_inclined_irradiance_before_reflectivity_series = create_array(
        **array_parameters
    )
    ground_reflected_inclined_irradiance_reflectivity_series = create_array(
        **array_parameters
    )
    ground_reflected_inclined_irradiance_reflectivity_series_percentage = create_array(
        **array_parameters
    )
    ground_reflected_inclined_irradiance_reflectivity_factor_series = create_array(
        **array_parameters
    )

    calculated_ground_reflected_inclined_irradiance_series = GroundReflectedIrradiance(
        ground_view_fraction=0
    )

    if np.any(as_radians_array(surface_tilt) != 0):
        calculated_ground_reflected_inclined_irradiance_series = (
            calculate_ground_reflected_inclined_irradiance_series_pvgis(
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                timestamps=timestamps,
                timezone=timezone,
                surface_orientation=surface_orientation,
                surface_tilt=surface_tilt,
                surface_tilt_threshold=surface_tilt_threshold,
                linke_turbidity_factor_series=linke_turbidity_factor_series,
                apply_atmospheric_refraction=apply_atmospheric_refraction,
                refracted_solar_zenith=refracted_solar_zenith,
                albedo=albedo,
                global_horizontal_irradiance_series=global_horizontal_irradiance,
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
        )  # Important !

        ground_reflected_inclined_irradiance_series = (
            calculated_ground_reflected_inclined_irradiance_series.value.copy()
        )
        if apply_reflectivity_factor:
            (
                ground_reflected_inclined_irradiance_series,
                ground_reflected_inclined_irradiance_reflectivity_factor_series,
                ground_reflected_inclined_irradiance_before_reflectivity_series,
                ground_reflected_inclined_irradiance_reflectivity_series,
                ground_reflected_inclined_irradiance_reflectivity_series_percentage,
            ) = apply_reflectivity_factor_for_nondirect_irradiance(
                ground_reflected_inclined_irradiance_series=ground_reflected_inclined_irradiance_series,
                surface_tilt=surface_tilt,
                dtype=dtype,
                array_backend=array_backend,
            )

    components_container = {
        GROUND_REFLECTED_INCLINED_IRRADIANCE: lambda: {
            TITLE_KEY_NAME: GROUND_REFLECTED_INCLINED_IRRADIANCE,
            GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME: ground_reflected_inclined_irradiance_series,
            RADIATION_MODEL_COLUMN_NAME: HOFIERKA_2002,
        },
        "Reflectivity": lambda: (
            {
                **(
                    {
                        REFLECTIVITY_EFFECT_COLUMN_NAME: (
                            ground_reflected_inclined_irradiance_reflectivity_series
                            if ground_reflected_inclined_irradiance_reflectivity_series
                            is not None
                            else None
                        ),
                        REFLECTIVITY_PERCENTAGE_COLUMN_NAME: (
                            ground_reflected_inclined_irradiance_reflectivity_series_percentage
                            if ground_reflected_inclined_irradiance_reflectivity_series_percentage
                            is not None
                            else None
                        ),
                    }
                    if verbose > 3
                    else {}
                ),
                REFLECTIVITY_FACTOR_COLUMN_NAME: (
                    ground_reflected_inclined_irradiance_reflectivity_factor_series
                    if ground_reflected_inclined_irradiance_reflectivity_factor_series
                    is not None
                    else None
                ),
            }
            if apply_reflectivity_factor
            else {}
        ),
        "Inclined irradiance before reflectivity": lambda: (
            {
                GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: (
                    ground_reflected_inclined_irradiance_before_reflectivity_series
                    if ground_reflected_inclined_irradiance_before_reflectivity_series
                    is not None
                    else None
                ),
            }
            if apply_reflectivity_factor
            else {}
        ),
        "Metadata": lambda: (
            {
                VIEW_FRACTION_COLUMN_NAME: calculated_ground_reflected_inclined_irradiance_series.ground_view_fraction,
                ALBEDO_COLUMN_NAME: calculated_ground_reflected_inclined_irradiance_series.albedo,
                GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME: calculated_ground_reflected_inclined_irradiance_series.global_horizontal_irradiance,
            }
            if verbose  # > 2
            else {}
        ),
        "Surface Position Metadata": lambda: (
            {
                ANGLE_UNITS_COLUMN_NAME: angle_output_units,
                SURFACE_ORIENTATION_COLUMN_NAME: convert_float_to_degrees_if_requested(
                    surface_orientation, angle_output_units
                ),
                SURFACE_TILT_COLUMN_NAME: convert_float_to_degrees_if_requested(
                    surface_tilt, angle_output_units
                ),
            }
            if verbose
            else {}
        ),
        "Irradiance Metadata": lambda: (
            {
                TITLE_KEY_NAME: GROUND_REFLECTED_INCLINED_IRRADIANCE
                + " & horizontal components",
                DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME: calculated_ground_reflected_inclined_irradiance_series.direct_horizontal_irradiance,
                DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME: calculated_ground_reflected_inclined_irradiance_series.diffuse_horizontal_irradiance,
            }
            if verbose > 2
            else {}
        ),
        "Fingerprint": lambda: (
            {
                FINGERPRINT_COLUMN_NAME: generate_hash(
                    ground_reflected_inclined_irradiance_series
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

    log_data_fingerprint(
        data=ground_reflected_inclined_irradiance_series,
        log_level=log,
        hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
    )

    return Irradiance(
        value=ground_reflected_inclined_irradiance_series,
        unit=IRRADIANCE_UNIT,
        position_algorithm=calculated_ground_reflected_inclined_irradiance_series.solar_positioning_algorithm,
        timing_algorithm=calculated_ground_reflected_inclined_irradiance_series.solar_timing_algorithm,
        elevation=calculated_ground_reflected_inclined_irradiance_series.elevation,
        surface_orientation=calculated_ground_reflected_inclined_irradiance_series.surface_orientation,
        surface_tilt=calculated_ground_reflected_inclined_irradiance_series.surface_tilt,
        components=components,
        data_source=calculated_ground_reflected_inclined_irradiance_series.data_source,
    )


def calculate_rear_side_ground_reflected_inclined_irradiance_series(
    longitude: float,
    latitude: float,
    elevation: float,
    surface_tilt: SurfaceTilt = SURFACE_TILT_DEFAULT,
    timestamps: DatetimeIndex | None = DatetimeIndex([Timestamp.now(tz="UTC")]),
    timezone: ZoneInfo | None = ZoneInfo("UTC"),
    global_horizontal_irradiance_series: ndarray | None = None,
    direct_horizontal_irradiance_series: ndarray | None = None,
    module_height: float = MODULE_HEIGHT_DEFAULT,
    module_length: float = MODULE_LENGTH_DEFAULT,
    surface_orientation: SurfaceOrientation = SURFACE_ORIENTATION_DEFAULT,
    surface_tilt_threshold=SURFACE_TILT_HORIZONTALLY_FLAT_PANEL_THRESHOLD,
    apply_atmospheric_refraction: bool = ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    refracted_solar_zenith: (
        float | None
    ) = REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,  # radians
    linke_turbidity_factor_series: LinkeTurbidityFactor = LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    solar_position_model: SolarPositionModel = SolarPositionModel.noaa,
    solar_time_model: SolarTimeModel = SolarTimeModel.noaa,
    solar_constant: float = SOLAR_CONSTANT,
    perigee_offset: float = PERIGEE_OFFSET,
    eccentricity_correction_factor: float = ECCENTRICITY_CORRECTION_FACTOR,
    angle_output_units: str = RADIANS,
    apply_reflectivity_factor: bool = ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
    solar_altitude: SolarAltitude | None = None,
    solar_azimuth: SolarAzimuth | None = NOT_AVAILABLE,
    albedo: float = ALBEDO_DEFAULT,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    fingerprint: bool = FINGERPRINT_FLAG_DEFAULT,
):
    """
    Calculates rear side ground reflected irradiance incident on pv module.

    Parameters
    ----------
    longitude : float
         Longitude coordinates of location in radians.

    latitude: float
         Latitude coordinate of location in radians.

    surface_tilt: float, default is SURFACE_TILT_DEFAULT
         Front side tilt of module in radians.

    timestamps: DatetimeIndex
         Timestamps

    timezone: ZoneInfo
         Timezone information

    global_horizontal_irradiance_series: optional, ndarray
         Horizontal component of global irradiance. If none is given, this is modelled using clear sky model.

    direct_horizontal_irradiance_series: optional, ndarray
         Horizontal componenet of beam irradiance. If None is given, this is modelled using clear sky model.

    module_height : float
         The default is MODULE_HEIGHT_DEFAULT. Units in m.

    module_length : float
         The default is MODULE_LENGTH_DEFAULT. Units in m.

    surface_orientation: float, default is SURFACE_ORIENTATION_DEFAULT
         Azimuth of front side of pv module in radians.

    surface_tilt_threshold: float, optional default is SURFACE_TILT_HORIZONTALLY_FLAT_DEFAULT
         Surface tilt value when the module is horizontally flat

    apply_atmospheric_refraction: optional, float, default is ATMOSPHERIC_REFRACTION_FLAG_DEFAULT
         Atmospheric refraction applied to solar zenith angle.

    refracted_solar_zenith: float, optional, default is REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT
         Solar zenith angle after atmospheric refraction

    linke_turbidity_factor_series: LinkeTurbidityFactor, default LINKE_TURBIDITY_TIME_SERIES_DEFAULT
        attentuation of solar radiation due to atmosphere.

    solar_position_model: optional, default is SolarPositionModel.noaa
        Model used to calculate solar position.

    solar_time_model: optional, default is SolarPositionModel.noaa
         Model used to calculate solar time.

    angle_output_units : str, default 'radians'
        The units to use for the output solar geometry variables.
        This should be either 'degrees' or 'radians'.

    albedo: float, default ALBEDO_DEFAULT
        Ground reflection factor.

     Returns
     -------
     rear_side_ground_reflected_inclined_irradiance_series: ndarray
         Irradiance incident on rear side of PV module that has been reflected from the ground.

    """
    from pvgis.api.surface.bifacial import (
        calculate_rear_side_surface_position,
    )

    _, rear_side_surface_tilt = calculate_rear_side_surface_position(
        surface_orientation=surface_orientation,
        surface_tilt=surface_tilt,
        angle_output_units=angle_output_units,
    )
    if (
        global_horizontal_irradiance_series is None
        or direct_horizontal_irradiance_series is None
    ):
        logger.debug("Calculating direct horizontal irradiance series")
        from pvgis.api.irradiance.direct.horizontal import (
            calculate_direct_horizontal_irradiance_series,
        )

        data_source = CLEAR_SKY_INDEX_MODELLING_NAME
        calculated_direct_horizontal_irradiance_series = (
            calculate_direct_horizontal_irradiance_series(
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                timestamps=timestamps,
                timezone=timezone,
                linke_turbidity_factor_series=linke_turbidity_factor_series,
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
        )
        direct_horizontal_irradiance_series = (
            calculated_direct_horizontal_irradiance_series.value
        )
        position_algorithm = getattr(
            calculated_direct_horizontal_irradiance_series.components,
            POSITION_ALGORITHM_COLUMN_NAME,
            NOT_AVAILABLE,
        )
        timing_algorithm = getattr(
            calculated_direct_horizontal_irradiance_series.components,
            TIME_ALGORITHM_COLUMN_NAME,
            NOT_AVAILABLE,
        )
        diffuse_horizontal_irradiance_series = (
            calculate_diffuse_horizontal_irradiance_series(
                longitude=longitude,
                latitude=latitude,
                timestamps=timestamps,
                timezone=timezone,
                linke_turbidity_factor_series=linke_turbidity_factor_series,
                apply_atmospheric_refraction=apply_atmospheric_refraction,
                refracted_solar_zenith=refracted_solar_zenith,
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
        ).value  # Important !
        global_horizontal_irradiance_series = (
            direct_horizontal_irradiance_series + diffuse_horizontal_irradiance_series
        )

    calculated_rear_side_ground_reflected_inclined_irradiance_series = (
        calculate_rear_side_ground_reflected_inclined_irradiance_series_vogt(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_tilt=surface_tilt,
            timestamps=timestamps,
            timezone=timezone,
            global_horizontal_irradiance_series=global_horizontal_irradiance_series,
            direct_horizontal_irradiance_series=direct_horizontal_irradiance_series,
            module_height=module_height,
            module_length=module_length,
            surface_orientation=surface_orientation,
            surface_tilt_threshold=surface_tilt_threshold,
            apply_atmospheric_refraction=apply_atmospheric_refraction,
            refracted_solar_zenith=refracted_solar_zenith,
            linke_turbidity_factor_series=linke_turbidity_factor_series,
            solar_position_model=solar_position_model,
            solar_time_model=solar_time_model,
            solar_constant=solar_constant,
            perigee_offset=perigee_offset,
            eccentricity_correction_factor=eccentricity_correction_factor,
            angle_output_units=angle_output_units,
            solar_altitude=solar_altitude,
            solar_azimuth=solar_azimuth,
            albedo=albedo,
            dtype=dtype,
            array_backend=array_backend,
            verbose=verbose,
            log=log,
            fingerprint=fingerprint,
        )
    )
    if apply_reflectivity_factor:
        (
            rear_side_ground_reflected_inclined_irradiance_series,
            rear_side_ground_reflected_inclined_irradiance_reflectivity_factor_series,
            rear_side_ground_reflected_inclined_irradiance_before_reflectivity_series,
            rear_side_ground_reflected_inclined_irradiance_reflectivity_series,
            rear_side_ground_reflected_inclined_irradiance_reflectivity_series_percentage,
        ) = apply_reflectivity_factor_for_nondirect_irradiance(
            ground_reflected_inclined_irradiance_series=calculated_rear_side_ground_reflected_inclined_irradiance_series.value,
            surface_tilt=rear_side_surface_tilt,
        )

    components_container = {
        GROUND_REFLECTED_INCLINED_IRRADIANCE: lambda: {
            TITLE_KEY_NAME: GROUND_REFLECTED_INCLINED_IRRADIANCE,
            GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME: rear_side_ground_reflected_inclined_irradiance_series,
            RADIATION_MODEL_COLUMN_NAME: "VOGT",
        },
        "Reflectivity": lambda: (
            {
                **(
                    {
                        REFLECTIVITY_EFFECT_COLUMN_NAME: (
                            rear_side_ground_reflected_inclined_irradiance_reflectivity_series
                            if rear_side_ground_reflected_inclined_irradiance_reflectivity_series
                            is not None
                            else None
                        ),
                        REFLECTIVITY_PERCENTAGE_COLUMN_NAME: (
                            rear_side_ground_reflected_inclined_irradiance_reflectivity_series_percentage
                            if rear_side_ground_reflected_inclined_irradiance_reflectivity_series_percentage
                            is not None
                            else None
                        ),
                    }
                    if verbose > 3
                    else {}
                ),
                REFLECTIVITY_FACTOR_COLUMN_NAME: (
                    rear_side_ground_reflected_inclined_irradiance_reflectivity_factor_series
                    if rear_side_ground_reflected_inclined_irradiance_reflectivity_factor_series
                    is not None
                    else None
                ),
            }
            if apply_reflectivity_factor
            else {}
        ),
        "Inclined irradiance before reflectivity": lambda: (
            {
                GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: (
                    rear_side_ground_reflected_inclined_irradiance_before_reflectivity_series
                    if rear_side_ground_reflected_inclined_irradiance_before_reflectivity_series
                    is not None
                    else None
                ),
            }
            if apply_reflectivity_factor
            else {}
        ),
        "Metadata": lambda: (
            {
                VIEW_FRACTION_COLUMN_NAME: calculated_rear_side_ground_reflected_inclined_irradiance_series.ground_view_fraction,
                ALBEDO_COLUMN_NAME: calculated_rear_side_ground_reflected_inclined_irradiance_series.albedo,
                GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME: calculated_rear_side_ground_reflected_inclined_irradiance_series.global_horizontal_irradiance,
            }
            if verbose  # > 2
            else {}
        ),
        "Surface Position Metadata": lambda: (
            {
                ANGLE_UNITS_COLUMN_NAME: angle_output_units,
                SURFACE_ORIENTATION_COLUMN_NAME: convert_float_to_degrees_if_requested(
                    surface_orientation, angle_output_units
                ),
                SURFACE_TILT_COLUMN_NAME: convert_float_to_degrees_if_requested(
                    surface_tilt, angle_output_units
                ),
            }
            if verbose
            else {}
        ),
        "Irradiance Metadata": lambda: (
            {
                TITLE_KEY_NAME: GROUND_REFLECTED_INCLINED_IRRADIANCE
                + " & horizontal components",
                DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME: calculated_rear_side_ground_reflected_inclined_irradiance_series.direct_horizontal_irradiance,
                DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME: calculated_rear_side_ground_reflected_inclined_irradiance_series.diffuse_horizontal_irradiance,
            }
            if verbose > 2
            else {}
        ),
        "Fingerprint": lambda: (
            {
                FINGERPRINT_COLUMN_NAME: generate_hash(
                    rear_side_ground_reflected_inclined_irradiance_series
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

    log_data_fingerprint(
        data=rear_side_ground_reflected_inclined_irradiance_series,
        log_level=log,
        hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
    )

    return Irradiance(
        value=rear_side_ground_reflected_inclined_irradiance_series,
        unit=IRRADIANCE_UNIT,
        position_algorithm=calculated_rear_side_ground_reflected_inclined_irradiance_series.solar_positioning_algorithm,
        timing_algorithm=calculated_rear_side_ground_reflected_inclined_irradiance_series.solar_timing_algorithm,
        elevation=calculated_rear_side_ground_reflected_inclined_irradiance_series.elevation,
        surface_orientation=calculated_rear_side_ground_reflected_inclined_irradiance_series.surface_orientation,
        surface_tilt=calculated_rear_side_ground_reflected_inclined_irradiance_series.surface_tilt,
        components=components,
        data_source=calculated_rear_side_ground_reflected_inclined_irradiance_series.data_source,
    )
