"""Resolve mounting, tracking and optional surface optimisation for PV commands."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List
from zoneinfo import ZoneInfo

from numpy import ndarray
from pandas import DatetimeIndex
from xarray import DataArray

from pvgis import (
    LinkeTurbidityFactor,
    SpectralFactorSeries,
    TemperatureSeries,
    WindSpeedSeries,
)
from pvgis.api.irradiance.models import ModuleTemperatureAlgorithm
from pvgis.api.performance.models import PhotovoltaicModulePerformanceModel
from pvgis.api.position.models import (
    ShadingModel,
    ShadingState,
    SolarIncidenceModel,
    SolarPositionModel,
    SolarTimeModel,
    SunHorizonPositionModel,
)
from pvgis.api.power.photovoltaic_module import (
    PhotovoltaicModuleModel,
    PhotovoltaicModuleType,
)
from pvgis.api.surface.mounting import (
    MountingType,
    TrackingType,
    optimiser_mode_for_mounting,
)
from pvgis.api.surface.parameter_models import (
    SurfacePositionOptimizerMethod,
    SurfacePositionOptimizerMode,
)
from pvgis.api.surface.positioning import optimise_surface_position
from pvgis.constants import (
    RADIANS,
    SURFACE_ORIENTATION_NAME,
    SURFACE_TILT_NAME,
)


@dataclass(frozen=True)
class ResolvedSurfaceGeometry:
    """Scalar surface angles after optional optimisation.

    For tracking mounts, ``surface_tilt`` is the axis tilt (optimised when
    allowed) and ``surface_orientation`` remains a placeholder for metadata
    when unused by the tracker subtype. Per-timestep poses are computed later
    in the power cascade from solar position.
    """

    surface_orientation: float
    surface_tilt: float
    mounting: MountingType
    tracking_type: TrackingType | None
    optimal_surface_orientation: bool
    optimal_surface_tilt: bool


def resolve_surface_geometry(
    *,
    mounting: MountingType = MountingType.fixed,
    tracking_type: TrackingType | None = None,
    optimise: SurfacePositionOptimizerMode | None = None,
    optimiser_method: SurfacePositionOptimizerMethod = (
        SurfacePositionOptimizerMethod.l_bfgs_b
    ),
    longitude: float,
    latitude: float,
    elevation: float,
    surface_orientation: float,
    surface_tilt: float,
    timestamps: DatetimeIndex,
    timezone: ZoneInfo | None = None,
    global_horizontal_irradiance: ndarray | None = None,
    direct_horizontal_irradiance: ndarray | None = None,
    spectral_factor_series: SpectralFactorSeries | None = None,
    temperature_series: TemperatureSeries | None = None,
    wind_speed_series: WindSpeedSeries | None = None,
    linke_turbidity_factor_series: LinkeTurbidityFactor | None = None,
    horizon_profile: DataArray | None = None,
    shading_model: ShadingModel = ShadingModel.pvgis,
    shading_states: List[ShadingState] | None = None,
    photovoltaic_module: PhotovoltaicModuleModel = (
        PhotovoltaicModuleModel.CSI_FREE_STANDING_2025
    ),
    photovoltaic_module_type: PhotovoltaicModuleType = PhotovoltaicModuleType.Monofacial,
    module_height: float | None = None,
    module_length: float | None = None,
    bifacialy_factor: float | None = None,
    apply_atmospheric_refraction: bool = True,
    refracted_solar_zenith: float | None = None,
    albedo: float | None = None,
    apply_reflectivity_factor: bool = True,
    solar_position_model: SolarPositionModel | None = None,
    sun_horizon_position: List[SunHorizonPositionModel] | None = None,
    solar_incidence_model: SolarIncidenceModel | None = None,
    zero_negative_solar_incidence_angle: bool = True,
    solar_time_model: SolarTimeModel | None = None,
    solar_constant: float | None = None,
    perigee_offset: float | None = None,
    eccentricity_correction_factor: float | None = None,
    peak_power: float = 1.0,
    system_efficiency: float | None = None,
    power_model: PhotovoltaicModulePerformanceModel | None = None,
    temperature_model: ModuleTemperatureAlgorithm | None = None,
    efficiency: float | None = None,
    verbose: int = 0,
    log: int = 0,
) -> ResolvedSurfaceGeometry:
    """Validate mounting and optionally optimise tilt / orientation (L-BFGS-B).

    For tracking mounts, only axis-tilt optimisation is performed when allowed
    (vertical / inclined). Each trial tilt is scored with ``mounting`` /
    ``tracking_type`` forwarded into the PV cascade (same idea as 5.3
    ``optimizeSlope`` + ``updateGeometryYear``). Pose series for the final
    run are produced later from solar altitude / azimuth.
    """
    mode = optimiser_mode_for_mounting(
        mounting=mounting,
        tracking_type=tracking_type,
        optimise=optimise,
    )

    orientation = float(surface_orientation)
    tilt = float(surface_tilt)
    optimal_orientation = False
    optimal_tilt = False

    if mode is not None:
        kwargs = dict(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=orientation,
            surface_tilt=tilt,
            mounting=mounting,
            tracking_type=tracking_type,
            timestamps=timestamps,
            timezone=timezone or ZoneInfo("UTC"),
            global_horizontal_irradiance=global_horizontal_irradiance,
            direct_horizontal_irradiance=direct_horizontal_irradiance,
            mode=mode,
            method=optimiser_method,
            angle_output_units=RADIANS,
            verbose=verbose,
            log=log,
            photovoltaic_module=photovoltaic_module,
            photovoltaic_module_type=photovoltaic_module_type,
            peak_power=peak_power,
            apply_atmospheric_refraction=apply_atmospheric_refraction,
            apply_reflectivity_factor=apply_reflectivity_factor,
        )
        if spectral_factor_series is not None:
            kwargs["spectral_factor_series"] = spectral_factor_series
        if temperature_series is not None:
            kwargs["temperature_series"] = temperature_series
        if wind_speed_series is not None:
            kwargs["wind_speed_series"] = wind_speed_series
        if linke_turbidity_factor_series is not None:
            kwargs["linke_turbidity_factor_series"] = linke_turbidity_factor_series
        if horizon_profile is not None:
            kwargs["horizon_profile"] = horizon_profile
        if shading_states is not None:
            kwargs["shading_states"] = shading_states
        kwargs["shading_model"] = shading_model
        if module_height is not None:
            kwargs["module_height"] = module_height
        if module_length is not None:
            kwargs["module_length"] = module_length
        if bifacialy_factor is not None:
            kwargs["bifacialy_factor"] = bifacialy_factor
        if refracted_solar_zenith is not None:
            kwargs["refracted_solar_zenith"] = refracted_solar_zenith
        if albedo is not None:
            kwargs["albedo"] = albedo
        if solar_position_model is not None:
            kwargs["solar_position_model"] = solar_position_model
        if sun_horizon_position is not None:
            kwargs["sun_horizon_position"] = sun_horizon_position
        if solar_incidence_model is not None:
            kwargs["solar_incidence_model"] = solar_incidence_model
        kwargs["zero_negative_solar_incidence_angle"] = (
            zero_negative_solar_incidence_angle
        )
        if solar_time_model is not None:
            kwargs["solar_time_model"] = solar_time_model
        if solar_constant is not None:
            kwargs["solar_constant"] = solar_constant
        if perigee_offset is not None:
            kwargs["perigee_offset"] = perigee_offset
        if eccentricity_correction_factor is not None:
            kwargs["eccentricity_correction_factor"] = eccentricity_correction_factor
        if system_efficiency is not None:
            kwargs["system_efficiency"] = system_efficiency
        if power_model is not None:
            kwargs["power_model"] = power_model
        if temperature_model is not None:
            kwargs["temperature_model"] = temperature_model
        if efficiency is not None:
            kwargs["efficiency"] = efficiency

        optimal = optimise_surface_position(**kwargs)
        orientation_obj = optimal[SURFACE_ORIENTATION_NAME]
        tilt_obj = optimal[SURFACE_TILT_NAME]
        # For tracking axis-tilt optimisation, keep user/default orientation
        # as metadata placeholder; only the tilt (axis) is meaningful.
        if mounting == MountingType.tracking:
            tilt = float(tilt_obj.value if hasattr(tilt_obj, "value") else tilt_obj)
            optimal_tilt = bool(getattr(tilt_obj, "optimal", False))
        else:
            orientation = float(
                orientation_obj.value
                if hasattr(orientation_obj, "value")
                else orientation_obj
            )
            tilt = float(tilt_obj.value if hasattr(tilt_obj, "value") else tilt_obj)
            optimal_orientation = bool(getattr(orientation_obj, "optimal", False))
            optimal_tilt = bool(getattr(tilt_obj, "optimal", False))

    return ResolvedSurfaceGeometry(
        surface_orientation=orientation,
        surface_tilt=tilt,
        mounting=mounting,
        tracking_type=tracking_type,
        optimal_surface_orientation=optimal_orientation,
        optimal_surface_tilt=optimal_tilt,
    )
