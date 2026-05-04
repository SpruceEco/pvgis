from math import cos
from zoneinfo import ZoneInfo
from devtools import debug
from numpy import nan, ndarray
import numpy as np
from pandas import DatetimeIndex, Timestamp

from pvgis import GroundReflectedIrradiance, LinkeTurbidityFactor
from pvgis.api.irradiance.diffuse.horizontal import (
    calculate_diffuse_horizontal_irradiance_series,
)
from pvgis.api.irradiance.direct.horizontal import (
    calculate_direct_horizontal_irradiance_series,
)
from pvgis.api.position.models import SolarPositionModel, SolarTimeModel
from pvgis.constants import (
    ALBEDO_DEFAULT,
    ARRAY_BACKEND_DEFAULT,
    ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    CLEAR_SKY_INDEX_MODELLING_NAME,
    DATA_TYPE_DEFAULT,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    ECCENTRICITY_CORRECTION_FACTOR,
    FINGERPRINT_FLAG_DEFAULT,
    HASH_AFTER_THIS_VERBOSITY_LEVEL,
    HOFIERKA_2002,
    IRRADIANCE_UNIT,
    LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    LOG_LEVEL_DEFAULT,
    NOT_AVAILABLE,
    PERIGEE_OFFSET,
    POSITION_ALGORITHM_COLUMN_NAME,
    RADIANS,
    REFLECTED_INCLINED_IRRADIANCE,
    REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    SOLAR_CONSTANT,
    SURFACE_ORIENTATION_DEFAULT,
    SURFACE_TILT_DEFAULT,
    SURFACE_TILT_HORIZONTALLY_FLAT_PANEL_THRESHOLD,
    TIME_ALGORITHM_COLUMN_NAME,
    VERBOSE_LEVEL_DEFAULT,
)
from pvgis.log import log_data_fingerprint, log_function_call, logger
from pvgis.core.arrays import create_array
from pvgis.constants import MODULE_HEIGHT_DEFAULT, MODULE_LENGTH_DEFAULT
from pvgis import SurfaceOrientation, SurfaceTilt, SolarAltitude, SolarAzimuth
from pvgis.algorithms.pvgis.diffuse.horizontal_from_external_series import (
    calculate_diffuse_horizontal_component_from_external_series_pvgis,
)
from pvgis.api.irradiance.limits import (
    LOWER_PHYSICALLY_POSSIBLE_LIMIT,
    UPPER_PHYSICALLY_POSSIBLE_LIMIT,
)

@log_function_call
def calculate_ground_reflected_inclined_irradiance_series_pvgis(
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps: DatetimeIndex | None = DatetimeIndex([Timestamp.now(tz="UTC")]),
    timezone: ZoneInfo | None = ZoneInfo("UTC"),
    surface_orientation: float = SURFACE_ORIENTATION_DEFAULT,
    surface_tilt: float = SURFACE_TILT_DEFAULT,
    surface_tilt_threshold=SURFACE_TILT_HORIZONTALLY_FLAT_PANEL_THRESHOLD,
    linke_turbidity_factor_series: LinkeTurbidityFactor = LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    apply_atmospheric_refraction: bool = ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    refracted_solar_zenith: (
        float | None
    ) = REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,  # radians
    albedo: float | None = ALBEDO_DEFAULT,
    global_horizontal_irradiance_series: ndarray | None = None,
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
    # in order to avoid 'NameError's
    position_algorithm = timing_algorithm = NOT_AVAILABLE
    irradiance_parameters = {
        "shape": timestamps.shape,
        "dtype": dtype,
        "init_method": nan,
        "backend": array_backend,
    }
    direct_horizontal_irradiance_series = diffuse_horizontal_irradiance_series = (
        create_array(**irradiance_parameters)
    )
    if (
        surface_tilt <= surface_tilt_threshold
    ):  # No ground reflection for a flat or nearly flat surface
        flat_surface_array_parameters = {
            "shape": timestamps.shape,
            "dtype": dtype,
            "init_method": "zeros",
            "backend": array_backend,
        }  # Borrow shape from timestamps
        ground_reflected_inclined_irradiance_series = create_array(
            **flat_surface_array_parameters
        )
        global_horizontal_irradiance_series = create_array(
            **flat_surface_array_parameters
        )
        ground_view_fraction = 0
        data_source = None

    else:
        ground_view_fraction = (1 - cos(surface_tilt)) / 2
        data_source = "External time series"
        if global_horizontal_irradiance_series is None:  # then model it !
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
                direct_horizontal_irradiance_series
                + diffuse_horizontal_irradiance_series
            )

    # --------------------------------------------------------------------

    # At this point, the global_horizontal_irradiance_series are either :
    # _read_ from external time series  Or  estimated from the solar
    # radiation model by Hofierka (2002)

    # clear-sky ground reflected irradiance
    ground_reflected_inclined_irradiance_series = (
        global_horizontal_irradiance_series * ground_view_fraction * albedo
    )
    ground_reflected_inclined_irradiance_series[ground_reflected_inclined_irradiance_series < LOWER_PHYSICALLY_POSSIBLE_LIMIT] = LOWER_PHYSICALLY_POSSIBLE_LIMIT # NOTE THIS IS IMPORTANT BECAUSE VALUES CAN AFFECT THE CALCULATIONS!
    ground_reflected_inclined_irradiance_series[ground_reflected_inclined_irradiance_series > UPPER_PHYSICALLY_POSSIBLE_LIMIT] = UPPER_PHYSICALLY_POSSIBLE_LIMIT # NOTE
    
    if (
        ground_reflected_inclined_irradiance_series.size == 1
        and ground_reflected_inclined_irradiance_series.shape == ()
    ):
        from pvgis.api.series.hardcodings import exclamation_mark

        ground_reflected_inclined_irradiance_series = ndarray(
            [
                ground_reflected_inclined_irradiance_series,
            ],
            dtype=dtype,
        )
        single_value = float(ground_reflected_inclined_irradiance_series)
        warning = (
            f"{exclamation_mark} The selected timestamp "
            + " matches the single value "
            + f"{single_value}"
        )
        logger.warning(warning)

    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    log_data_fingerprint(
        data=ground_reflected_inclined_irradiance_series,
        log_level=log,
        hash_after_this_verbosity_level=HASH_AFTER_THIS_VERBOSITY_LEVEL,
    )

    return GroundReflectedIrradiance(
        value=ground_reflected_inclined_irradiance_series,
        unit=IRRADIANCE_UNIT,
        title=REFLECTED_INCLINED_IRRADIANCE,
        solar_radiation_model=HOFIERKA_2002,
        global_horizontal_irradiance=global_horizontal_irradiance_series,
        direct_horizontal_irradiance=direct_horizontal_irradiance_series,
        diffuse_horizontal_irradiance=diffuse_horizontal_irradiance_series,
        ground_view_fraction=ground_view_fraction,
        albedo=albedo,
        elevation=elevation,
        surface_orientation=surface_orientation,
        surface_tilt=surface_tilt,
        surface_tilt_threshold=surface_tilt_threshold,
        solar_positioning_algorithm=position_algorithm,
        solar_timing_algorithm=timing_algorithm,
        data_source=data_source,
    )


def calculate_ground_module_view_factors(
    module_height: float = MODULE_HEIGHT_DEFAULT,
    module_length: float = MODULE_LENGTH_DEFAULT,
    surface_tilt: SurfaceTilt = SURFACE_TILT_DEFAULT,
    surface_orientation: SurfaceOrientation = SURFACE_ORIENTATION_DEFAULT,
    solar_altitude: SolarAltitude | None = None,
    solar_azimuth: SolarAzimuth | None = NOT_AVAILABLE,
):
    """
    2D view factor model that considers shading of the ground used to calculate ground reflected irradiance based on [1].
    [1] Vogt MR, Pilis G, Zeman M, Santbergen R, Isabella O. Developing an energy rating for bifacial photovoltaic modules.
    Prog Photovolt Res Appl. 2023; 31(12): 1466-1477. doi:10.1002/pip.3678

    Parameters
    ----------
    module_height : float
         The default is MODULE_HEIGHT_DEFAULT. Units in m.
    module_length : float
         The default is MODULE_LENGTH_DEFAULT. Units in m.
    surface_tilt : SurfaceTilt, float
          Front side tilt of pv module in radians. the default is SURFACE_TILT_DEFAULT.
    surface_orientation : SurfaceOrientation, float
         Azimuth of the front side of the  pv module in radians. The default is pi.
    solar_altitude : SolarAltitude, numpy array.
         Solar elevation angle.
    solar_azimuth : SolarAzimuth, numpy array
         The default is NOT_AVAILABLE.

    Returns
    -------
    unshaded_ground_view_factor_total : float
        View factor from unshaded ground to pv module.
    shaded_ground_view_factor : float
        View factor from shaded ground to pv module.

    Notes
    -------
    Variables corresponding to [1]
    module_height = H_g
    module_length = L_m
    surface_tilt = beta
    surface_orientation = A_mf
    solar_altitude = alpha_s
    solar_azimuth = A_s
    module_extension_towards_ground = E
    unshaded_ground_length = L_UG
    side_S = S
    sigma = angle for the unshaded ground in front of the shadow
    rho = missing angle in a triangle of the module tilt and sigma
    unshaded_projection_length = L_p
    shadow_length = L_s
    unshaded_ground_view_factor_1 = V_r,unshaded,1
    unshaded_ground_view_factor_2 = V_r,unshaded,2
    shaded_ground_view_factor = V_r,shaded
    unshaded_ground_view_factor_total = V_r,unshaded

    Corrections to [1]
    sigma = arcsin(L_UG*sin(beta)/S)
    L_UG = (H_g/tan(beta)) + H_g*cos(A_mf - A_s)/tan(alpha_s)
    L_p = L_m*sin(rho)/sin(rho)

    """

    module_extension_towards_ground = module_height / np.sin(surface_tilt)

    unshaded_ground_length = module_height / np.tan(
        surface_tilt
    ) + module_height * np.cos(surface_orientation - surface_orientation) / np.tan(
        solar_altitude
    )

    side_S = np.sqrt(
        unshaded_ground_length**2
        + (module_extension_towards_ground + module_length) ** 2
        - (
            2
            * unshaded_ground_length
            * (module_extension_towards_ground + module_length)
            * np.cos(surface_tilt)
        )
    )

    unshaded_ground_length[unshaded_ground_length < 0] = 0

    # Calculate the argument for arcsin and clip to valid range [-1, 1]
    arcsin_argument = unshaded_ground_length * np.sin(surface_tilt) / side_S
    arcsin_argument = np.clip(arcsin_argument, -1, 1)
    sigma = np.arcsin(arcsin_argument)

    rho = np.pi - sigma - surface_tilt

    unshaded_projection_length = module_length * np.sin(sigma) / np.sin(rho)

    unshaded_projection_length[unshaded_projection_length < 0] = 0

    shadow_length = module_length * (
        np.cos(surface_tilt)
        + np.sin(surface_tilt)
        * (1 / np.tan(solar_altitude))
        * np.cos(surface_orientation - solar_azimuth)
    )

    shadow_length[shadow_length < 0] = 0

    unshaded_ground_view_factor_1 = (
        module_length
        + unshaded_projection_length
        - np.sqrt(
            module_length**2
            + unshaded_projection_length**2
            - 2 * module_length * unshaded_projection_length * np.cos(surface_tilt)
        )
    ) / (2 * module_length)

    unshaded_ground_view_factor_2 = (
        module_length * np.cos(surface_tilt)
        + np.sqrt(
            module_length**2
            + shadow_length**2
            - 2 * module_length * shadow_length * np.cos(surface_tilt)
        )
        - shadow_length
    ) / (2 * module_length)

    shaded_ground_view_factor = (
        (
            module_length
            + shadow_length
            - np.sqrt(
                module_length**2
                + shadow_length**2
                - 2 * module_length * shadow_length * np.cos(surface_tilt)
            )
        )
        / (2 * module_length)
    ) - unshaded_ground_view_factor_1

    unshaded_ground_view_factor_total = (
        unshaded_ground_view_factor_1 + unshaded_ground_view_factor_2
    )

    return unshaded_ground_view_factor_total, shaded_ground_view_factor


def calculate_rear_side_ground_reflected_inclined_irradiance_series_vogt(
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
    Calculates rear side ground reflected irradiance incident on pv module using [1].
    Assumes GHI is incident on unshaded ground and DHI is incident on shaded ground.
    rear_side_ground_reflected_inclined_irradiance_series = albedo * (GHI*V_r,unshaded + DHI * V_r,shaded)

    [1] Vogt MR, Pilis G, Zeman M, Santbergen R, Isabella O. Developing an energy rating for bifacial photovoltaic modules.
    Prog Photovolt Res Appl. 2023; 31(12): 1466-1477. doi:10.1002/pip.3678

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

     Notes
     -------
     Variables corresponding to [1]
     shaded_ground_view_factor = V_r,shaded
     unshaded_ground_view_factor_total = V_r,unshaded
     albedo = a_g


    """

    diffuse_horizontal_irradiance_series = calculate_diffuse_horizontal_component_from_external_series_pvgis(
        global_horizontal_irradiance_series=global_horizontal_irradiance_series,
        direct_horizontal_irradiance_series=direct_horizontal_irradiance_series,
        # longitude=convert_float_to_degrees_if_requested(longitude, DEGREES),
        # latitude=convert_float_to_degrees_if_requested(latitude, DEGREES),
        # timestamps=timestamps,
        # neighbor_lookup=neighbor_lookup,
        dtype=dtype,
        array_backend=array_backend,
        verbose=verbose,
        log=log,
        fingerprint=fingerprint,
    )

    unshaded_ground_view_factor_total, shaded_ground_view_factor = (
        calculate_ground_module_view_factors(
            module_height=module_height,
            module_length=module_length,
            surface_tilt=surface_tilt,
            surface_orientation=surface_orientation,
            solar_altitude=solar_altitude,
            solar_azimuth=solar_azimuth,
        )
    )

    if (
        surface_tilt <= surface_tilt_threshold
    ):  # No ground reflection for a flat or nearly flat surface
        flat_surface_array_parameters = {
            "shape": timestamps.shape,
            "dtype": dtype,
            "init_method": "zeros",
            "backend": array_backend,
        }  # Borrow shape from timestamps
        rear_side_ground_reflected_inclined_irradiance_series = create_array(
            **flat_surface_array_parameters
        )
        global_horizontal_irradiance_series = create_array(
            **flat_surface_array_parameters
        )
        ground_view_fraction = 0
        data_source = None

    else:
        data_source = "External time series"
        if global_horizontal_irradiance_series is None:  # then model it !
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
                direct_horizontal_irradiance_series
                + diffuse_horizontal_irradiance_series
            )

        rear_side_ground_reflected_inclined_irradiance_series = albedo * (
            diffuse_horizontal_irradiance_series.value * shaded_ground_view_factor
            + global_horizontal_irradiance_series * unshaded_ground_view_factor_total
        )

    return GroundReflectedIrradiance(
        value=rear_side_ground_reflected_inclined_irradiance_series,
        unit=IRRADIANCE_UNIT,
        title=REFLECTED_INCLINED_IRRADIANCE,
        solar_radiation_model="VOGT",
        global_horizontal_irradiance=global_horizontal_irradiance_series,
        direct_horizontal_irradiance=direct_horizontal_irradiance_series,
        diffuse_horizontal_irradiance=diffuse_horizontal_irradiance_series.value,
        ground_view_fraction=(
            unshaded_ground_view_factor_total,
            shaded_ground_view_factor,
        ),
        albedo=albedo,
        elevation=elevation,
        surface_orientation=surface_orientation,
        surface_tilt=surface_tilt,
        surface_tilt_threshold=surface_tilt_threshold,
        solar_positioning_algorithm=NOT_AVAILABLE,
        solar_timing_algorithm=NOT_AVAILABLE,
        data_source=data_source,
    )
