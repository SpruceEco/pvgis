"""API for battery performance.

``photovoltaic_model`` builds (or replaces) the hourly PV energy series:

- ``simplified`` — inclined (POA) irradiance × system efficiency × peak
  power (kWp), matching legacy SHS / ``rstandalone.cpp`` (``-t 0``): GHI
  and beam are converted with surface tilt and orientation first
- ``pvgis`` — ``calculate_photovoltaic_power_output_series`` (same
  ``system_efficiency``, battery default 0.76)

``battery_model`` chooses how that energy interacts with the battery:

- ``simple`` — Wh SOC balance (legacy C ``-t 0``)
- ``maximum-power-point`` — battery V(I) Newton solve (C ``-t 1``)
- ``coupled-iv`` — coupled PV I(V) + battery V(I) Newton solve (C ``-t 2``);
  ignores ``photovoltaic_model``; converts GHI/DHI to fixed-tilt POA
  (same transposition as ``simplified`` / ``radiationVals`` in
  ``rstandalone.cpp``), then Newton-solves with temperature and the
  built-in CSI power surface when ``power_matrix`` is omitted

Every calendar day is counted (legacy SHScalc). Monthly bins use real
calendar months from the series timestamps. SARAH-3 time offsets belong on
the series index (see ``generate_timestamps`` / ``--time-offset`` in the
CLI), not inside this API.
"""

from __future__ import annotations

from enum import StrEnum
from typing import List
from zoneinfo import ZoneInfo

import numpy as np
from numpy import ndarray
from pandas import DatetimeIndex, Timedelta, Timestamp, timedelta_range
from xarray import DataArray

from pvgis import (
    LinkeTurbidityFactor,
    BatteryPower,
    SpectralFactorSeries,
    TemperatureSeries,
    WindSpeedSeries,
)
from pvgis.algorithms.pvgis.battery import (
    CSI_POWER_MATRIX,
    ChargeMatrix,
    PowerMatrix,
    battery_type_table,
    get_battery_type,
    scale_charge_matrix,
    simulate_battery_balance,
    simulate_battery_coupled_iv,
    simulate_battery_maximum_power_point,
)
from pvgis.algorithms.pvgis.battery.consumption import (
    HOURLY_CONSUMPTION_PROFILE,
    Consumption,
    consumption_per_step,
    hourly_fraction_by_local_hour,
)
from pvgis.constants import HOURS_PER_DAY
from pvgis.algorithms.pvgis.battery.days import (
    infer_timestep_hours,
    truncate_to_complete_days,
)
from pvgis.api.irradiance.models import ModuleTemperatureAlgorithm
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
from pvgis.api.irradiance.shortwave.inclined import (
    calculate_global_inclined_irradiance_series,
)
from pvgis.api.power.photovoltaic import calculate_photovoltaic_power_output_series
from pvgis.api.surface.mounting import MountingType, TrackingType
from pvgis.api.power.photovoltaic_multiple_surfaces import (
    calculate_photovoltaic_power_output_series_from_multiple_surfaces,
)
from pvgis.api.power.photovoltaic_module import (
    PhotovoltaicModuleModel,
    PhotovoltaicModuleType,
)
from pvgis.constants import (
    PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE,
    ALBEDO_DEFAULT,
    ANGULAR_LOSS_FACTOR_FLAG_DEFAULT,
    ARRAY_BACKEND_DEFAULT,
    ATMOSPHERIC_REFRACTION_FLAG_DEFAULT,
    BIFACIALY_FACTOR_DEFAULT,
    DATA_TYPE_DEFAULT,
    ECCENTRICITY_CORRECTION_FACTOR,
    EFFICIENCY_FACTOR_DEFAULT,
    FINGERPRINT_FLAG_DEFAULT,
    GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME,
    LINKE_TURBIDITY_TIME_SERIES_DEFAULT,
    LOG_LEVEL_DEFAULT,
    MODULE_HEIGHT_DEFAULT,
    MODULE_LENGTH_DEFAULT,
    MULTI_THREAD_FLAG_DEFAULT,
    PEAK_POWER_COLUMN_NAME,
    PEAK_POWER_DEFAULT,
    PEAK_POWER_UNIT,
    PEAK_POWER_UNIT_COLUMN_NAME,
    PERIGEE_OFFSET,
    PHOTOVOLTAIC_MODULE_TYPE_NAME,
    PHOTOVOLTAIC_POWER_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_NAME,
    PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    RADIANS,
    RADIATION_CUTOFF_THRESHHOLD,
    REFLECTIVITY_COLUMN_NAME,
    REFRACTED_SOLAR_ZENITH_ANGLE_DEFAULT,
    SOLAR_CONSTANT,
    SPECTRAL_EFFECT_COLUMN_NAME,
    SPECTRAL_FACTOR_DEFAULT,
    SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_ORIENTATION_DEFAULT_IN_RADIANS,
    SURFACE_TILT_COLUMN_NAME,
    SURFACE_TILT_DEFAULT_IN_RADIANS,
    SYSTEM_EFFICIENCY_BATTERY_DEFAULT,
    SYSTEM_EFFICIENCY_COLUMN_NAME,
    TECHNOLOGY_COLUMN_NAME,
    TEMPERATURE_DEFAULT,
    TITLE_KEY_NAME,
    VALIDATE_OUTPUT_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
    WIND_SPEED_DEFAULT,
    ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    cPROFILE_FLAG_DEFAULT,
)
from pvgis.api.power.models import (
    BatteryModel,
    BatteryType,
    ConsumptionAlignment,
    PhotovoltaicModel,
)
from pvgis.log import log_function_call

_UTC = ZoneInfo("UTC")
# Solvers take per-step consumption in Wh, so their day-shape argument is unused.
_UNIFORM_FRACTION = np.full(HOURS_PER_DAY, 1.0 / HOURS_PER_DAY)


def _reject_tracking_for_coupled_iv(
    *,
    battery_model: BatteryModel,
    mounting: MountingType | None = None,
    tracking_type: TrackingType | None = None,
) -> None:
    """Reject tracking with the Coupled-IV battery model.

    Coupled-IV transposes horizontal irradiance to fixed-tilt POA and has no
    tracker pose cascade, so ``mounting=Tracking`` is unsupported.
    """
    if battery_model != BatteryModel.coupled_iv:
        return
    if mounting != MountingType.tracking and tracking_type is None:
        return
    tracking_label = (
        tracking_type.value if tracking_type is not None else "unspecified"
    )
    raise ValueError(
        "Tracking is not supported with battery_model Coupled-IV "
        f"(mounting={getattr(mounting, 'value', mounting)}, "
        f"tracking_type={tracking_label}). "
        "Coupled-IV uses fixed-tilt plane-of-array irradiance only. "
        "Use mounting Fixed, or battery_model Simple / Maximum-Power-Point."
    )


def _plane_of_array_irradiance_series(
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    surface_orientation: list[float],
    surface_tilt: list[float],
    peak_power: list[float],
    timestamps: DatetimeIndex,
    timezone: ZoneInfo | None,
    global_horizontal_irradiance: ndarray | None,
    direct_horizontal_irradiance: ndarray | None,
    linke_turbidity_factor_series: LinkeTurbidityFactor,
    apply_atmospheric_refraction: bool,
    refracted_solar_zenith: float | None,
    albedo: float | None,
    apply_reflectivity_factor: bool,
    solar_position_model: SolarPositionModel,
    sun_horizon_position: List[SunHorizonPositionModel],
    solar_incidence_model: SolarIncidenceModel,
    zero_negative_solar_incidence_angle: bool,
    horizon_profile: DataArray | None,
    shading_model: ShadingModel,
    shading_states: List[ShadingState],
    solar_time_model: SolarTimeModel,
    solar_constant: float,
    perigee_offset: float,
    eccentricity_correction_factor: float,
    angle_output_units: str,
    dtype: str,
    array_backend: str,
    validate_output: bool,
    verbose: int,
    log: int,
    fingerprint: bool,
) -> tuple[ndarray, ndarray, ndarray, DatetimeIndex]:
    """Convert horizontal irradiance to fixed-tilt POA (legacy ``radiationVals``).

    Multi-surface returns the peak-weighted equivalent POA so one Coupled-IV
    solve with ``sum(peak_power)`` matches the summed surface contributions.

    Returns
    -------
    poa, poa_before_reflectivity, ghi, timestamps
    """
    _validate_multi_surface_lists(surface_orientation, surface_tilt, peak_power)
    if (global_horizontal_irradiance is None) != (direct_horizontal_irradiance is None):
        raise ValueError(
            "Coupled-IV requires both global_horizontal_irradiance and "
            "direct_horizontal_irradiance to build plane-of-array irradiance "
            "(or omit both for a zero series)."
        )
    ghi = _resolve_irradiance(global_horizontal_irradiance, timestamps)
    timestamps = _hourly_timestamps_covering(timestamps, ghi.size)
    beam = (
        np.zeros_like(ghi)
        if direct_horizontal_irradiance is None
        else np.nan_to_num(
            np.asarray(direct_horizontal_irradiance, dtype=float).reshape(-1), nan=0.0
        )
    )
    if beam.size == 1:
        beam = np.full(ghi.size, float(beam[0]))
    if beam.size != ghi.size:
        raise ValueError(
            "Direct horizontal irradiance length "
            f"({beam.size}) must match the global horizontal series ({ghi.size})."
        )

    poa_weighted = np.zeros(ghi.size, dtype=float)
    poa_before_weighted = np.zeros(ghi.size, dtype=float)
    total_peak = float(sum(peak_power))
    for orientation, tilt, peak in zip(
        surface_orientation, surface_tilt, peak_power, strict=True
    ):
        inclined = calculate_global_inclined_irradiance_series(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=orientation,
            surface_tilt=tilt,
            timestamps=timestamps,
            timezone=timezone,
            global_horizontal_irradiance=ghi,
            direct_horizontal_irradiance=beam,
            linke_turbidity_factor_series=linke_turbidity_factor_series,
            apply_atmospheric_refraction=apply_atmospheric_refraction,
            refracted_solar_zenith=refracted_solar_zenith,
            albedo=albedo,
            apply_reflectivity_factor=apply_reflectivity_factor,
            solar_position_model=solar_position_model,
            sun_horizon_position=sun_horizon_position,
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
            verbose=(
                max(verbose, PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE)
                if verbose > 0 and apply_reflectivity_factor
                else verbose
            ),
            log=log,
            fingerprint=fingerprint,
        )
        poa = np.asarray(inclined.value, dtype=float).reshape(-1)
        if poa.size != ghi.size:
            raise ValueError(
                "Inclined irradiance length "
                f"({poa.size}) must match the horizontal series ({ghi.size})."
            )
        if apply_reflectivity_factor:
            poa_before = np.asarray(
                inclined.components[
                    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME
                ],
                dtype=float,
            ).reshape(-1)
        else:
            poa_before = poa
        weight = float(peak)
        poa_weighted = poa_weighted + poa * weight
        poa_before_weighted = poa_before_weighted + poa_before * weight

    if total_peak > 0.0:
        poa_weighted = poa_weighted / total_peak
        poa_before_weighted = poa_before_weighted / total_peak
    return poa_weighted, poa_before_weighted, ghi, timestamps


def _warn_if_simplified_ignores_tracking_or_bifacial(
    *,
    photovoltaic_model: PhotovoltaicModel,
    mounting: MountingType | None = None,
    tracking_type: TrackingType | None = None,
    photovoltaic_module_type: PhotovoltaicModuleType = (
        PhotovoltaicModuleType.Monofacial
    ),
) -> None:
    """Reject tracking (and warn on bifacial) with the simplified PV model.

    The simplified battery PV path is fixed-tilt POA × PR and has no tracker
    pose cascade or rear-side bifacial irradiance. Tracking requires
    ``PhotovoltaicModel.pvgis``; bifacial is ignored with a warning under
    simplified.
    """
    if photovoltaic_model != PhotovoltaicModel.simplified:
        return

    if mounting == MountingType.tracking or tracking_type is not None:
        tracking_label = (
            tracking_type.value if tracking_type is not None else "unspecified"
        )
        raise ValueError(
            "Tracking is not supported with --photovoltaic-model simplified "
            f"(mounting={getattr(mounting, 'value', mounting)}, "
            f"tracking-type={tracking_label}). "
            "Use --photovoltaic-model pvgis for tracked surface poses."
        )

    if photovoltaic_module_type == PhotovoltaicModuleType.Bifacial:
        from pvgis.log import logger

        logger.warning(
            "Bifacial modules are ignored with --photovoltaic-model simplified "
            "(no rear-side irradiance). "
            "Use --photovoltaic-model pvgis for bifacial.",
            alt=(
                "Bifacial modules are [bold]ignored[/bold] with "
                "[code]--photovoltaic-model simplified[/code] "
                "(no rear-side irradiance). "
                "Use [code]--photovoltaic-model pvgis[/code] for bifacial."
            ),
        )


def timezone_name_from_location(longitude: float, latitude: float) -> str | None:
    """Return the IANA timezone name at ``(longitude, latitude)``, or ``None``.

    Uses the shared, cached ``timezonefinder`` instance from
    :mod:`pvgis.api.tmy.time_offset` — constructing ``TimezoneFinder()`` per
    call is hundreds of milliseconds.

    Parameters
    ----------
    longitude : float
        Longitude in decimal degrees.
    latitude : float
        Latitude in decimal degrees.

    Returns
    -------
    str or None
        IANA name from ``timezonefinder``, or ``None`` if unresolved.
    """
    from pvgis.api.tmy.time_offset import (
        timezone_name_from_location as _cached_timezone_name_from_location,
    )

    return _cached_timezone_name_from_location(
        longitude=float(longitude),
        latitude=float(latitude),
    )


def _hourly_timestamps_covering(
    timestamps: DatetimeIndex, number_of_hours: int
) -> DatetimeIndex:
    """Return ``number_of_hours`` timestamps covering the series.

    When ``timestamps`` is shorter than ``number_of_hours``, synthesise an
    hourly axis from the UTC midnight of ``timestamps[0]`` so whole-day
    truncation does not drop a trailing partial calendar day.

    Parameters
    ----------
    timestamps : DatetimeIndex
        Existing time axis (may be shorter or longer than the series).
    number_of_hours : int
        Required length (e.g. irradiance series size).

    Returns
    -------
    DatetimeIndex
        Length ``number_of_hours``, aligned to the series start.
    """
    times = DatetimeIndex(timestamps)
    if times.size >= number_of_hours:
        return times[:number_of_hours]
    if times.size == 0:
        start = Timestamp.now(tz="UTC").floor("D")
    else:
        start = times[0]
        if start.tzinfo is None:
            start = start.tz_localize("UTC")
        start = start.floor("D")
    return start + timedelta_range(start=0, periods=number_of_hours, freq="h")


def _align_component_series(components: dict, number_of_hours: int) -> dict:
    """Truncate per-timestamp component series to ``number_of_hours``."""
    aligned: dict = {}
    for key, value in components.items():
        if (
            isinstance(value, ndarray)
            and value.ndim >= 1
            and value.shape[0] > number_of_hours
        ):
            aligned[key] = value[:number_of_hours]
        elif (
            isinstance(value, (list, tuple))
            and len(value) > number_of_hours
            and not isinstance(value, (str, bytes))
        ):
            aligned[key] = value[:number_of_hours]
        else:
            aligned[key] = value
    return aligned


def _attach_photovoltaic_components(
    power: BatteryPower, photovoltaic_components: dict
) -> BatteryPower:
    """Store PV verbose components on the returned battery series."""
    if photovoltaic_components:
        power.components = _align_component_series(
            photovoltaic_components, int(np.asarray(power.value).size)
        )
    return power


def _resolve_consumption_timezone(
    timezone: ZoneInfo | None,
    longitude: float,
    latitude: float,
) -> ZoneInfo:
    """Timezone for the built-in local-hour consumption profile.

    When ``timezone`` is omitted or UTC, resolve the IANA zone from
    ``(longitude, latitude)`` in radians via ``timezonefinder``. Falls back
    to UTC if no zone is found.
    """
    if timezone is not None and timezone != _UTC:
        return timezone
    timezone_name = timezone_name_from_location(
        longitude=float(np.degrees(longitude)), latitude=float(np.degrees(latitude))
    )
    if timezone_name is None:
        return _UTC
    return ZoneInfo(timezone_name)


def _local_consumption_timestamps(
    timestamps: DatetimeIndex,
    consumption_alignment: ConsumptionAlignment,
    timezone: ZoneInfo | None,
    longitude: float,
    latitude: float,
) -> DatetimeIndex:
    """Naive local civil times at which the consumption profile is read."""
    times = DatetimeIndex(timestamps)
    if times.tz is None:
        times = times.tz_localize(_UTC)
    if consumption_alignment == ConsumptionAlignment.longitude:
        # Round away conversion noise at exact 15-degree boundaries before
        # truncating (e.g. degrees(radians(30)) can be 29.999999999999996).
        longitude_degrees = float(np.round(np.degrees(longitude), 12))
        offset_hours = int(np.trunc(longitude_degrees / 15.0))
        return times.tz_convert(_UTC).tz_localize(None) + Timedelta(hours=offset_hours)
    zone = _resolve_consumption_timezone(timezone, longitude, latitude)
    return times.tz_convert(zone).tz_localize(None)


def _consumption_wh_per_step(
    consumption: Consumption,
    *,
    timestamps: DatetimeIndex,
    consumption_fraction: ndarray | None,
    consumption_alignment: ConsumptionAlignment,
    timezone: ZoneInfo | None,
    longitude: float,
    latitude: float,
) -> ndarray:
    """Wh consumed per step of the complete-day ``timestamps``."""
    if consumption_fraction is None:
        consumption_fraction = hourly_fraction_by_local_hour(HOURLY_CONSUMPTION_PROFILE)
    return consumption_per_step(
        consumption,
        timestamps=timestamps,
        local_timestamps=_local_consumption_timestamps(
            timestamps, consumption_alignment, timezone, longitude, latitude
        ),
        fraction_by_local_hour=np.asarray(consumption_fraction, dtype=float),
    )


def _scaled_charge_matrix(
    battery_capacity_wh: float,
    cutoff_percent: float,
    battery_type: BatteryType,
) -> ChargeMatrix:
    """Scale a registered battery chemistry table like C ``ReadChargeMatrix``.

    Parameters
    ----------
    battery_capacity_wh : float
        Nominal battery capacity in Wh.
    cutoff_percent : float
        Unused fraction of capacity in percent (0–100).
    battery_type : BatteryType
        Built-in chemistry whose voltage grid is scaled.

    Returns
    -------
    ChargeMatrix
        Charge matrix with Ah axes scaled to usable capacity at the
        chemistry's nominal voltage.
    """
    chemistry = get_battery_type(battery_type.value)
    usable_wh = battery_capacity_wh * (1.0 - cutoff_percent / 100.0)
    nominal_voltage = float(chemistry["nominal_voltage"])
    battery_size_ah = usable_wh / nominal_voltage
    return scale_charge_matrix(
        battery_type_table(chemistry),
        battery_size=battery_size_ah,
        battery_cutoff=0.0,
        nominal_voltage=nominal_voltage,
    )


def _resolve_irradiance(
    global_horizontal_irradiance: ndarray | None,
    timestamps: DatetimeIndex,
) -> ndarray:
    """Flatten irradiance to an hourly series aligned with ``timestamps``.

    Parameters
    ----------
    global_horizontal_irradiance : ndarray or None
        Hourly irradiance, a scalar repeated over the period, or
        ``None`` (filled with zeros).
    timestamps : DatetimeIndex
        Time axis used for the minimum series length.

    Returns
    -------
    ndarray
        Flat float array with NaNs replaced by zero.
    """
    if global_horizontal_irradiance is None:
        irradiance = np.zeros(max(len(timestamps), HOURS_PER_DAY), dtype=float)
    else:
        irradiance = np.asarray(global_horizontal_irradiance, dtype=float).reshape(-1)
    if irradiance.size == 1:
        irradiance = np.full(max(len(timestamps), HOURS_PER_DAY), float(irradiance[0]))
    return np.nan_to_num(irradiance, nan=0.0)


def _validate_battery_inputs(
    *,
    consumption_fraction: ndarray | None,
    battery_capacity_wh: float,
    cutoff_percent: float,
    hourly_series: ndarray,
    day_mask: ndarray | None = None,
) -> tuple[ndarray, ndarray | None]:
    """Sanitise and check series before calling algorithm solvers.

    Parameters
    ----------
    consumption_fraction : ndarray or None
        If given, must contain exactly ``HOURS_PER_DAY`` hourly fractions.
    battery_capacity_wh : float
        Nominal battery capacity in Wh.
    cutoff_percent : float
        Unused fraction of capacity in percent; must leave positive
        usable capacity.
    hourly_series : ndarray
        Per-step power or irradiance; must be non-empty. Whole-day
        truncation happens later via timestamps.
    day_mask : ndarray or None, optional
        Optional mask covering the same steps as ``hourly_series``.

    Returns
    -------
    hourly_series : ndarray
        Flat float array with NaNs replaced by zero.
    day_mask : ndarray or None
        Sanitised mask, or ``None``.

    Raises
    ------
    ValueError
        If the profile length, capacity, series length, or mask length
        is invalid.
    """
    if (
        consumption_fraction is not None
        and np.asarray(consumption_fraction).size != HOURS_PER_DAY
    ):
        raise ValueError(
            f"The consumption profile must contain {HOURS_PER_DAY} hourly fractions."
        )
    if battery_capacity_wh * (1.0 - cutoff_percent / 100.0) <= 0.0:
        raise ValueError("Battery cutoff must leave a positive usable capacity.")
    power = np.nan_to_num(np.asarray(hourly_series, dtype=float).reshape(-1), nan=0.0)
    if power.size < 1:
        raise ValueError("The power series must contain at least one sample.")
    mask = None
    if day_mask is not None:
        mask = np.nan_to_num(np.asarray(day_mask, dtype=float).reshape(-1), nan=0.0)
        if mask.size < power.size:
            raise ValueError("The day-mask series must cover the power series.")
        mask = mask[: power.size]
    return power, mask


def _simplified_power_from_inclined_surfaces(
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    surface_orientation: list[float],
    surface_tilt: list[float],
    peak_power: list[float],
    system_efficiency: float,
    timestamps: DatetimeIndex,
    timezone: ZoneInfo | None,
    global_horizontal_irradiance: ndarray | None,
    direct_horizontal_irradiance: ndarray | None,
    linke_turbidity_factor_series: LinkeTurbidityFactor,
    apply_atmospheric_refraction: bool,
    refracted_solar_zenith: float | None,
    albedo: float | None,
    apply_reflectivity_factor: bool,
    solar_position_model: SolarPositionModel,
    sun_horizon_position: List[SunHorizonPositionModel],
    solar_incidence_model: SolarIncidenceModel,
    zero_negative_solar_incidence_angle: bool,
    horizon_profile: DataArray | None,
    shading_model: ShadingModel,
    shading_states: List[ShadingState],
    solar_time_model: SolarTimeModel,
    solar_constant: float,
    perigee_offset: float,
    eccentricity_correction_factor: float,
    angle_output_units: str,
    dtype: str,
    array_backend: str,
    validate_output: bool,
    verbose: int,
    log: int,
    fingerprint: bool,
    photovoltaic_module_type: PhotovoltaicModuleType = (
        PhotovoltaicModuleType.Monofacial
    ),
) -> tuple[ndarray, ndarray, DatetimeIndex, dict]:
    """Legacy SHS simplified PV: POA(tilt, aspect) × SE × peak per surface.

    Horizontal irradiance is converted to global inclined irradiance for each
    surface (same role as ``radiationVals`` in ``rstandalone.cpp``), then
    scaled by ``system_efficiency * peak_power``. Multiple surfaces are summed.
    """
    _validate_multi_surface_lists(surface_orientation, surface_tilt, peak_power)
    if (global_horizontal_irradiance is None) != (direct_horizontal_irradiance is None):
        raise ValueError(
            "The simplified photovoltaic model requires both "
            "global_horizontal_irradiance and direct_horizontal_irradiance "
            "(--global-horizontal-irradiance and --direct-horizontal-irradiance)."
        )
    ghi = _resolve_irradiance(global_horizontal_irradiance, timestamps)
    timestamps = _hourly_timestamps_covering(timestamps, ghi.size)
    beam = (
        np.zeros_like(ghi)
        if direct_horizontal_irradiance is None
        else np.nan_to_num(
            np.asarray(direct_horizontal_irradiance, dtype=float).reshape(-1), nan=0.0
        )
    )
    if beam.size == 1:
        beam = np.full(ghi.size, float(beam[0]))
    if beam.size != ghi.size:
        raise ValueError(
            "Direct horizontal irradiance length "
            f"({beam.size}) must match the global horizontal series ({ghi.size})."
        )

    power_without_loss = np.zeros(ghi.size, dtype=float)
    power_before_reflectivity = np.zeros(ghi.size, dtype=float)
    poa_sum = np.zeros(ghi.size, dtype=float)
    for orientation, tilt, peak in zip(
        surface_orientation, surface_tilt, peak_power, strict=True
    ):
        inclined = calculate_global_inclined_irradiance_series(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=orientation,
            surface_tilt=tilt,
            timestamps=timestamps,
            timezone=timezone,
            global_horizontal_irradiance=ghi,
            direct_horizontal_irradiance=beam,
            linke_turbidity_factor_series=linke_turbidity_factor_series,
            apply_atmospheric_refraction=apply_atmospheric_refraction,
            refracted_solar_zenith=refracted_solar_zenith,
            albedo=albedo,
            apply_reflectivity_factor=apply_reflectivity_factor,
            solar_position_model=solar_position_model,
            sun_horizon_position=sun_horizon_position,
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
            verbose=(
                max(verbose, PHOTOVOLTAIC_ANALYSIS_MINIMUM_VERBOSE)
                if verbose > 0 and apply_reflectivity_factor
                else verbose
            ),
            log=log,
            fingerprint=fingerprint,
        )
        poa = np.asarray(inclined.value, dtype=float).reshape(-1)
        if poa.size != ghi.size:
            raise ValueError(
                "Inclined irradiance length "
                f"({poa.size}) must match the horizontal series "
                f"({ghi.size})."
            )
        poa_sum = poa_sum + poa
        power_without_loss += poa * float(peak)
        if verbose > 0:
            poa_before = (
                np.asarray(
                    inclined.components[
                        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME
                    ],
                    dtype=float,
                ).reshape(-1)
                if apply_reflectivity_factor
                else poa
            )
            power_before_reflectivity += poa_before * float(peak)

    hourly_power = power_without_loss * system_efficiency
    components: dict = {}
    if verbose > 0:
        power_w = np.asarray(hourly_power, dtype=float).reshape(-1)
        zeros = np.zeros_like(power_w)
        peak = float(sum(peak_power))
        # An equivalent array POA preserves power = POA × total peak even
        # when the surfaces have different sizes and orientations.
        poa_w = power_without_loss / peak if peak > 0.0 else zeros.copy()
        poa_before = power_before_reflectivity / peak if peak > 0.0 else zeros.copy()
        module_type = (
            photovoltaic_module_type.value
            if hasattr(photovoltaic_module_type, "value")
            else str(photovoltaic_module_type)
        )
        components = {
            TITLE_KEY_NAME: PHOTOVOLTAIC_POWER_NAME,
            PHOTOVOLTAIC_POWER_COLUMN_NAME: power_w,
            PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: power_without_loss,
            PEAK_POWER_COLUMN_NAME: peak,
            PEAK_POWER_UNIT_COLUMN_NAME: PEAK_POWER_UNIT,
            PHOTOVOLTAIC_MODULE_TYPE_NAME: module_type,
            # Colon form matches broadband ``cSi:Free standing`` for the panel.
            TECHNOLOGY_COLUMN_NAME: ("Simplified:Plane of array × System efficiency"),
            GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME: np.asarray(
                ghi, dtype=float
            ).reshape(-1),
            GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME: poa_w,
            GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: poa_before,
            REFLECTIVITY_COLUMN_NAME: poa_w - poa_before,
            SPECTRAL_EFFECT_COLUMN_NAME: zeros,
            SYSTEM_EFFICIENCY_COLUMN_NAME: np.full_like(
                power_w, float(system_efficiency)
            ),
        }
        if len(surface_orientation) == 1:
            components[SURFACE_ORIENTATION_COLUMN_NAME] = float(surface_orientation[0])
            components[SURFACE_TILT_COLUMN_NAME] = float(surface_tilt[0])
    return hourly_power, poa_sum, timestamps, components


def _calculate_coupled_iv_battery_performance(
    *,
    mounting: MountingType,
    tracking_type: TrackingType | None,
    longitude: float,
    latitude: float,
    elevation: float,
    surface_orientation: list[float],
    surface_tilt: list[float],
    peak_power: list[float],
    timestamps: DatetimeIndex,
    timezone: ZoneInfo | None,
    global_horizontal_irradiance: ndarray | None,
    direct_horizontal_irradiance: ndarray | None,
    temperature_series: TemperatureSeries,
    linke_turbidity_factor_series: LinkeTurbidityFactor,
    apply_atmospheric_refraction: bool,
    refracted_solar_zenith: float | None,
    albedo: float | None,
    apply_reflectivity_factor: bool,
    solar_position_model: SolarPositionModel,
    sun_horizon_position: List[SunHorizonPositionModel],
    solar_incidence_model: SolarIncidenceModel,
    zero_negative_solar_incidence_angle: bool,
    horizon_profile: DataArray | None,
    shading_model: ShadingModel,
    shading_states: List[ShadingState],
    solar_time_model: SolarTimeModel,
    solar_constant: float,
    perigee_offset: float,
    eccentricity_correction_factor: float,
    angle_output_units: str,
    photovoltaic_module_type: PhotovoltaicModuleType,
    battery_capacity_wh: float,
    cutoff_percent: float,
    consumption_fraction: ndarray | None,
    power_matrix: PowerMatrix | None,
    charge_matrix: ChargeMatrix,
    consumption_options: dict,
    dtype: str,
    array_backend: str,
    validate_output: bool,
    verbose: int,
    log: int,
    fingerprint: bool,
) -> BatteryPower:
    """Fixed-tilt POA transposition then Coupled-IV Newton solve (C ``-t 2``)."""
    _reject_tracking_for_coupled_iv(
        battery_model=BatteryModel.coupled_iv,
        mounting=mounting,
        tracking_type=tracking_type,
    )
    if power_matrix is None:
        power_matrix = CSI_POWER_MATRIX
    total_peak_power = float(sum(peak_power))
    # Legacy radiationVals: fixed-tilt POA from GHI + beam, then I-V solve.
    poa, poa_before, ghi, timestamps = _plane_of_array_irradiance_series(
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        surface_orientation=surface_orientation,
        surface_tilt=surface_tilt,
        peak_power=peak_power,
        timestamps=timestamps,
        timezone=timezone,
        global_horizontal_irradiance=global_horizontal_irradiance,
        direct_horizontal_irradiance=direct_horizontal_irradiance,
        linke_turbidity_factor_series=linke_turbidity_factor_series,
        apply_atmospheric_refraction=apply_atmospheric_refraction,
        refracted_solar_zenith=refracted_solar_zenith,
        albedo=albedo,
        apply_reflectivity_factor=apply_reflectivity_factor,
        solar_position_model=solar_position_model,
        sun_horizon_position=sun_horizon_position,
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
    poa, _ = _validate_battery_inputs(
        consumption_fraction=consumption_fraction,
        battery_capacity_wh=battery_capacity_wh,
        cutoff_percent=cutoff_percent,
        hourly_series=poa,
    )
    timestamps = _hourly_timestamps_covering(timestamps, poa.size)
    temperature = np.asarray(temperature_series.value, dtype=float).reshape(-1)
    if temperature.size == 0:
        temperature = np.full(poa.size, float(TEMPERATURE_DEFAULT))
    elif temperature.size == 1:
        temperature = np.full(poa.size, float(temperature[0]))
    elif temperature.size != poa.size:
        raise ValueError(
            "Temperature series length "
            f"({temperature.size}) must match irradiance "
            f"({poa.size}) before day truncation."
        )
    pre_timestamps = timestamps
    poa, timestamps, _day_index = truncate_to_complete_days(poa, pre_timestamps)
    temperature, _, _ = truncate_to_complete_days(temperature, pre_timestamps)
    poa_before, _, _ = truncate_to_complete_days(poa_before, pre_timestamps)
    ghi, _, _ = truncate_to_complete_days(ghi, pre_timestamps)
    if poa.size < 1:
        raise ValueError(
            "The irradiance series must cover at least one complete calendar day."
        )
    timestep_hours = infer_timestep_hours(timestamps)
    result = simulate_battery_coupled_iv(
        hourly_irradiance=poa,
        hourly_temperature=temperature,
        daily_consumption=_consumption_wh_per_step(
            timestamps=timestamps, **consumption_options
        ),
        peak_power=total_peak_power,
        battery_capacity=battery_capacity_wh,
        cutoff_percent=cutoff_percent,
        consumption_fraction=_UNIFORM_FRACTION,
        charge_matrix=charge_matrix,
        power_matrix=power_matrix,
        timestamps=timestamps,
        timestep_hours=timestep_hours,
    )
    module_type = (
        photovoltaic_module_type.value
        if hasattr(photovoltaic_module_type, "value")
        else str(photovoltaic_module_type)
    )
    produced_wh = np.asarray(result.produced_wh, dtype=float).reshape(-1)
    n = produced_wh.size
    poa = np.asarray(poa, dtype=float).reshape(-1)[:n]
    poa_before = np.asarray(poa_before, dtype=float).reshape(-1)[:n]
    ghi = np.asarray(ghi, dtype=float).reshape(-1)[:n]
    zeros = np.zeros(n, dtype=float)
    photovoltaic_components = {
        TITLE_KEY_NAME: PHOTOVOLTAIC_POWER_NAME,
        PEAK_POWER_COLUMN_NAME: (
            float(peak_power[0]) if len(peak_power) == 1 else [float(v) for v in peak_power]
        ),
        PEAK_POWER_UNIT_COLUMN_NAME: PEAK_POWER_UNIT,
        PHOTOVOLTAIC_MODULE_TYPE_NAME: module_type,
        TECHNOLOGY_COLUMN_NAME: "cSi:Coupled I-V",
        GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME: ghi,
        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME: poa_before,
        GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME: poa,
        REFLECTIVITY_COLUMN_NAME: poa - poa_before,
        SPECTRAL_EFFECT_COLUMN_NAME: zeros,
        PHOTOVOLTAIC_POWER_COLUMN_NAME: produced_wh,
        PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME: produced_wh,
    }
    if len(surface_orientation) == 1:
        photovoltaic_components[SURFACE_ORIENTATION_COLUMN_NAME] = float(
            surface_orientation[0]
        )
        photovoltaic_components[SURFACE_TILT_COLUMN_NAME] = float(surface_tilt[0])
    return _attach_photovoltaic_components(result, photovoltaic_components)


@log_function_call
def calculate_battery_performance(
    photovoltaic_model: PhotovoltaicModel = PhotovoltaicModel.pvgis,
    battery_model: BatteryModel = BatteryModel.simple,
    battery_type: BatteryType = BatteryType.li_ion_12v,
    consumption_alignment: ConsumptionAlignment = (ConsumptionAlignment.timezone),
    longitude: float = 0.0,
    latitude: float = 0.0,
    elevation: float = 0.0,
    surface_orientation: float = SURFACE_ORIENTATION_DEFAULT_IN_RADIANS,
    surface_tilt: float = SURFACE_TILT_DEFAULT_IN_RADIANS,
    mounting: MountingType = MountingType.fixed,
    tracking_type: TrackingType | None = None,
    timestamps: DatetimeIndex | None = None,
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
    apply_reflectivity_factor: bool | None = None,
    solar_position_model: SolarPositionModel = SOLAR_POSITION_ALGORITHM_DEFAULT,
    sun_horizon_position: List[SunHorizonPositionModel] = SUN_HORIZON_POSITION_DEFAULT,
    solar_incidence_model: SolarIncidenceModel = SolarIncidenceModel.iqbal,
    zero_negative_solar_incidence_angle: bool = ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    horizon_profile: DataArray | None = None,
    shading_model: ShadingModel = ShadingModel.pvgis,
    shading_states: List[ShadingState] = SHADING_STATE_DEFAULT,
    solar_time_model: SolarTimeModel = SOLAR_TIME_ALGORITHM_DEFAULT,
    solar_constant: float = SOLAR_CONSTANT,
    perigee_offset: float = PERIGEE_OFFSET,
    eccentricity_correction_factor: float = ECCENTRICITY_CORRECTION_FACTOR,
    angle_output_units: str = RADIANS,
    photovoltaic_module_type: PhotovoltaicModuleType = PhotovoltaicModuleType.Monofacial,
    bifacialy_factor: float = BIFACIALY_FACTOR_DEFAULT,
    module_height: float = MODULE_HEIGHT_DEFAULT,
    module_length: float = MODULE_LENGTH_DEFAULT,
    photovoltaic_module: PhotovoltaicModuleModel = (
        PhotovoltaicModuleModel.CSI_FREE_STANDING_2025
    ),
    peak_power: float = PEAK_POWER_DEFAULT,
    system_efficiency: float | None = SYSTEM_EFFICIENCY_BATTERY_DEFAULT,
    power_model: PhotovoltaicModulePerformanceModel = (
        PhotovoltaicModulePerformanceModel.king
    ),
    radiation_cutoff_threshold: float = RADIATION_CUTOFF_THRESHHOLD,
    temperature_model: ModuleTemperatureAlgorithm = ModuleTemperatureAlgorithm.faiman,
    efficiency: float | None = EFFICIENCY_FACTOR_DEFAULT,
    battery_capacity_wh: float = 1000.0,
    cutoff_percent: float = 0.0,
    consumption: Consumption = 1000.0,
    consumption_fraction: ndarray | None = None,
    power_matrix: PowerMatrix | None = None,
    charge_matrix: ChargeMatrix | None = None,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    validate_output: bool = VALIDATE_OUTPUT_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    fingerprint: bool = FINGERPRINT_FLAG_DEFAULT,
    profile: bool = cPROFILE_FLAG_DEFAULT,
) -> BatteryPower:
    """Estimate battery hourly balance for a location and period.

    Parameters
    ----------
    photovoltaic_model : PhotovoltaicModel, optional
        ``simplified`` converts horizontal irradiance to inclined POA
        with tilt/orientation (legacy SHS), then multiplies by
        ``system_efficiency * peak_power``. ``pvgis`` uses the full
        PVGIS photovoltaic power series. Ignored when ``battery_model``
        is ``coupled-iv``.
    battery_model : BatteryModel, optional
        ``simple`` Wh balance; ``maximum-power-point`` battery V(I)
        Newton; ``coupled-iv`` coupled PV+battery electrical solve.
    battery_type : BatteryType, optional
        Built-in chemistry / voltage table used when ``charge_matrix``
        is omitted. Ignored when ``charge_matrix`` is provided.
    consumption_alignment : ConsumptionAlignment, optional
        Local time used for the consumption: ``timezone`` (default) or
        the legacy ``longitude`` offset of ``trunc(longitude / 15)`` hours
        from UTC.
    longitude, latitude, elevation : float, optional
        Longitude and latitude in radians; elevation in metres.
        Used for inclined / ``pvgis`` irradiance,
        resolving the consumption timezone from location, and
        (when ``consumption_alignment='longitude'``) the legacy profile
        roll.
    surface_orientation, surface_tilt : float, optional
        Array geometry in radians. Used by ``pvgis``, ``simplified``, and
        ``coupled-iv`` (fixed-tilt POA transposition for Coupled-IV).
    timestamps : DatetimeIndex or None, optional
        Hourly time axis. Defaults to a single UTC timestamp.
    timezone : ZoneInfo or None, optional
        Time zone for ``pvgis`` solar position.
    global_horizontal_irradiance, direct_horizontal_irradiance : ndarray or None, optional
        Horizontal irradiance components (W/m²). For ``simplified`` and
        ``coupled-iv``, supply both together; omitting both gives zero
        production. Optional for ``pvgis``.
    apply_reflectivity_factor : bool or None, optional
        Apply angular reflection losses. ``None`` disables them for
        ``simplified`` and ``coupled-iv`` (legacy SHScalc) and uses the
        broadband default for ``pvgis``. Explicit booleans override the
        model default.
    spectral_factor_series : SpectralFactorSeries, optional
        Spectral correction for ``pvgis``.
    temperature_series : TemperatureSeries, optional
        Ambient temperature (°C); required input to ``coupled-iv``.
    wind_speed_series : WindSpeedSeries, optional
        Wind speed for module temperature (``pvgis``).
    linke_turbidity_factor_series : LinkeTurbidityFactor, optional
        Linke turbidity for clear-sky / ``pvgis`` cascades.
    peak_power : float, optional
        Array peak power in kWp.
    system_efficiency, efficiency : float or None, optional
        System / module efficiency. Default
        ``SYSTEM_EFFICIENCY_BATTERY_DEFAULT`` (0.76) — lower than
        PV-only (0.86) to proxy battery/charge-path losses that PVGIS
        does not model. Scales ``simplified`` production and the
        ``pvgis`` power series.
    power_model : PhotovoltaicModulePerformanceModel, optional
        Module performance model for ``pvgis``.
    radiation_cutoff_threshold : float, optional
        ``pvgis`` irradiance cutoff.
    temperature_model : ModuleTemperatureAlgorithm, optional
        Module temperature algorithm for ``pvgis``.
    battery_capacity_wh : float, optional
        Nominal battery capacity in Wh.
    cutoff_percent : float, optional
        Unused fraction of capacity in percent (0–100).
    consumption : float, sequence, ndarray or pandas.Series, optional
        Electricity consumption in Wh. Values without timestamps are
        read by their count: 1 is Wh per day, 24 is Wh per local hour of
        a typical day, 365 or 366 is Wh per day of a typical year, 8760
        or 8784 is Wh per local hour of a typical year. A ``Series`` on a
        ``DatetimeIndex`` holds daily (midnight timestamps) or hourly Wh
        that cover the period, or span at most one year and are reused as
        a typical year. Files may set ``timezone`` (IANA, default UTC)
        and ``units`` (``Wh`` or ``kWh``). In leap years 29 February
        reuses 28 February when the input has none; a 29 February entry
        is dropped in other years. Read files with
        :func:`~pvgis.algorithms.pvgis.battery.consumption.read_consumption`.
    consumption_fraction : ndarray or None, optional
        Length-24 within-day load shape by local hour, spreading daily
        totals over the hours. Defaults to the built-in profile. Local
        time follows ``consumption_alignment``: ``timezone`` uses an
        explicit non-UTC ``timezone``, else the IANA zone at
        ``(longitude, latitude)``.
    power_matrix : PowerMatrix or None, optional
        PV power vs irradiance / temperature / voltage for
        ``coupled-iv``. When omitted, the built-in CSI surface is used.
    charge_matrix : ChargeMatrix or None, optional
        Battery V(I, SOC) grid. Built from ``battery_type`` when needed
        and omitted.
    dtype, array_backend, validate_output, verbose, log, fingerprint, profile
        Broadband diagnostics and array backend options.

    Returns
    -------
    BatteryPower
        Custom hourly balance series (``value`` = state of charge in Wh,
        plus produced / consumption / used / lost / missing / active).
        Derive annual and monthly totals with
        :func:`~pvgis.algorithms.pvgis.battery.battery_performance_from_power`.

    Raises
    ------
    ValueError
        If battery / profile inputs fail validation.

    Notes
    -----
    Every calendar day enters the SOC update (legacy SHScalc). Apply any
    SARAH-3 time offset on ``timestamps`` before calling (same as
    :func:`~pvgis.api.datetime.datetimeindex.generate_timestamps`).
    """
    if apply_reflectivity_factor is None:
        # Legacy SHScalc: no angular reflection for simplified / coupled-iv.
        if (
            battery_model == BatteryModel.coupled_iv
            or photovoltaic_model == PhotovoltaicModel.simplified
        ):
            apply_reflectivity_factor = False
        else:
            apply_reflectivity_factor = ANGULAR_LOSS_FACTOR_FLAG_DEFAULT
    if timestamps is None:
        timestamps = DatetimeIndex([Timestamp.now(tz="UTC")])
    consumption_options = dict(
        consumption=consumption,
        consumption_fraction=consumption_fraction,
        consumption_alignment=consumption_alignment,
        timezone=timezone,
        longitude=longitude,
        latitude=latitude,
    )

    if charge_matrix is None and battery_model != BatteryModel.simple:
        charge_matrix = _scaled_charge_matrix(
            battery_capacity_wh, cutoff_percent, battery_type
        )

    if battery_model == BatteryModel.coupled_iv:
        return _calculate_coupled_iv_battery_performance(
            mounting=mounting,
            tracking_type=tracking_type,
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=[float(surface_orientation)],
            surface_tilt=[float(surface_tilt)],
            peak_power=[float(peak_power)],
            timestamps=timestamps,
            timezone=timezone,
            global_horizontal_irradiance=global_horizontal_irradiance,
            direct_horizontal_irradiance=direct_horizontal_irradiance,
            temperature_series=temperature_series,
            linke_turbidity_factor_series=linke_turbidity_factor_series,
            apply_atmospheric_refraction=apply_atmospheric_refraction,
            refracted_solar_zenith=refracted_solar_zenith,
            albedo=albedo,
            apply_reflectivity_factor=apply_reflectivity_factor,
            solar_position_model=solar_position_model,
            sun_horizon_position=sun_horizon_position,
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
            photovoltaic_module_type=photovoltaic_module_type,
            battery_capacity_wh=battery_capacity_wh,
            cutoff_percent=cutoff_percent,
            consumption_fraction=consumption_fraction,
            power_matrix=power_matrix,
            charge_matrix=charge_matrix,
            consumption_options=consumption_options,
            dtype=dtype,
            array_backend=array_backend,
            validate_output=validate_output,
            verbose=verbose,
            log=log,
            fingerprint=fingerprint,
        )

    _warn_if_simplified_ignores_tracking_or_bifacial(
        photovoltaic_model=photovoltaic_model,
        mounting=mounting,
        tracking_type=tracking_type,
        photovoltaic_module_type=photovoltaic_module_type,
    )
    photovoltaic_components: dict = {}
    if photovoltaic_model == PhotovoltaicModel.simplified:
        # Legacy SHS: inclined POA × SE × peak (tilt/aspect matter).
        simplified_system_efficiency = (
            SYSTEM_EFFICIENCY_BATTERY_DEFAULT
            if system_efficiency is None
            else float(system_efficiency)
        )
        hourly_power_wh, day_mask, timestamps, photovoltaic_components = (
            _simplified_power_from_inclined_surfaces(
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                surface_orientation=[float(surface_orientation)],
                surface_tilt=[float(surface_tilt)],
                peak_power=[float(peak_power)],
                system_efficiency=simplified_system_efficiency,
                timestamps=timestamps,
                timezone=timezone,
                global_horizontal_irradiance=global_horizontal_irradiance,
                direct_horizontal_irradiance=direct_horizontal_irradiance,
                linke_turbidity_factor_series=linke_turbidity_factor_series,
                apply_atmospheric_refraction=apply_atmospheric_refraction,
                refracted_solar_zenith=refracted_solar_zenith,
                albedo=albedo,
                apply_reflectivity_factor=apply_reflectivity_factor,
                solar_position_model=solar_position_model,
                sun_horizon_position=sun_horizon_position,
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
                photovoltaic_module_type=photovoltaic_module_type,
            )
        )
    else:
        photovoltaic_power = calculate_photovoltaic_power_output_series(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=surface_orientation,
            surface_tilt=surface_tilt,
            mounting=mounting,
            tracking_type=tracking_type,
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
            horizon_profile=horizon_profile,
            shading_model=shading_model,
            shading_states=shading_states,
            solar_time_model=solar_time_model,
            solar_constant=solar_constant,
            perigee_offset=perigee_offset,
            eccentricity_correction_factor=eccentricity_correction_factor,
            angle_output_units=angle_output_units,
            photovoltaic_module_type=photovoltaic_module_type,
            bifacialy_factor=bifacialy_factor,
            module_height=module_height,
            module_length=module_length,
            photovoltaic_module=photovoltaic_module,
            peak_power=peak_power,
            system_efficiency=system_efficiency,
            power_model=power_model,
            radiation_cutoff_threshold=radiation_cutoff_threshold,
            temperature_model=temperature_model,
            efficiency=efficiency,
            dtype=dtype,
            array_backend=array_backend,
            validate_output=validate_output,
            verbose=verbose,
            log=log,
            fingerprint=fingerprint,
            profile=profile,
        )
        hourly_power_wh = np.asarray(photovoltaic_power.value, dtype=float).reshape(-1)
        day_mask = hourly_power_wh
        photovoltaic_components = dict(photovoltaic_power.components or {})

    return _balance_battery_from_hourly_power(
        hourly_power_w=hourly_power_wh,
        day_mask=day_mask,
        photovoltaic_components=photovoltaic_components,
        battery_model=battery_model,
        charge_matrix=charge_matrix,
        timestamps=timestamps,
        battery_capacity_wh=battery_capacity_wh,
        cutoff_percent=cutoff_percent,
        consumption_options=consumption_options,
    )


def _balance_battery_from_hourly_power(
    *,
    hourly_power_w: ndarray,
    day_mask: ndarray | None,
    photovoltaic_components: dict,
    battery_model: BatteryModel,
    charge_matrix: ChargeMatrix | None,
    timestamps: DatetimeIndex | None,
    battery_capacity_wh: float,
    cutoff_percent: float,
    consumption_options: dict,
) -> BatteryPower:
    """Truncate a PV power series and run the Wh battery solvers.

    Parameters
    ----------
    hourly_power_w : ndarray
        Produced PV power in watts per timestamp (before Δt scaling).
    day_mask : ndarray or None
        Optional per-step mask for skipping zero-production days.
    photovoltaic_components : dict
        Verbose PV columns attached to the returned ``BatteryPower``.
    battery_model : BatteryModel
        ``simple`` or ``maximum-power-point`` (not ``coupled-iv``).
    charge_matrix : ChargeMatrix or None
        Required for ``maximum-power-point``.
    timestamps : DatetimeIndex or None
        Series time axis.
    battery_capacity_wh, cutoff_percent
        Battery inputs.
    consumption_options : dict
        Keyword arguments of :func:`_consumption_wh_per_step` except
        ``timestamps``.

    Returns
    -------
    BatteryPower
        Full-length balance series with optional PV components.
    """
    hourly_power_w, day_mask = _validate_battery_inputs(
        consumption_fraction=consumption_options["consumption_fraction"],
        battery_capacity_wh=battery_capacity_wh,
        cutoff_percent=cutoff_percent,
        hourly_series=hourly_power_w,
        day_mask=day_mask,
    )
    timestamps = _hourly_timestamps_covering(timestamps, hourly_power_w.size)
    hourly_power_w, timestamps, _day_index = truncate_to_complete_days(
        hourly_power_w, timestamps
    )
    if day_mask is not None:
        day_mask = np.asarray(day_mask, dtype=float).reshape(-1)[: hourly_power_w.size]
    if hourly_power_w.size < 1:
        raise ValueError(
            "The power series must cover at least one complete calendar day."
        )
    # Solvers consume Wh per timestamp; W × Δt_hours equals Wh for each step.
    timestep_hours = infer_timestep_hours(timestamps)
    hourly_power_wh = hourly_power_w * timestep_hours
    photovoltaic_components = _align_component_series(
        photovoltaic_components, hourly_power_wh.size
    )
    # Always expose the shared `power` column (same key as simplified / pvgis),
    # aligned with the Wh-per-step series that enters the battery.
    if not photovoltaic_components:
        photovoltaic_components = {}
    photovoltaic_components[PHOTOVOLTAIC_POWER_COLUMN_NAME] = hourly_power_wh
    photovoltaic_components.setdefault(TITLE_KEY_NAME, PHOTOVOLTAIC_POWER_NAME)
    consumption_wh = _consumption_wh_per_step(
        timestamps=timestamps, **consumption_options
    )

    if battery_model == BatteryModel.maximum_power_point:
        result = simulate_battery_maximum_power_point(
            hourly_power_wh=hourly_power_wh,
            daily_consumption=consumption_wh,
            battery_capacity=battery_capacity_wh,
            cutoff_percent=cutoff_percent,
            consumption_fraction=_UNIFORM_FRACTION,
            charge_matrix=charge_matrix,
            day_mask_series=day_mask,
            timestamps=timestamps,
        )
    else:
        result = simulate_battery_balance(
            hourly_power_wh=hourly_power_wh,
            daily_consumption=consumption_wh,
            battery_capacity=battery_capacity_wh,
            cutoff_percent=cutoff_percent,
            consumption_fraction=_UNIFORM_FRACTION,
            day_mask_series=day_mask,
            timestamps=timestamps,
        )
    return _attach_photovoltaic_components(result, photovoltaic_components)


def _validate_multi_surface_lists(
    surface_orientation: list[float],
    surface_tilt: list[float],
    peak_power: list[float],
) -> None:
    """Raise ``ValueError`` if multi-surface list lengths differ."""
    if len(surface_tilt) != len(surface_orientation):
        raise ValueError(
            "surface_orientation and surface_tilt must have the same length"
        )
    if len(peak_power) != len(surface_orientation):
        raise ValueError(
            "peak_power, surface_orientation and surface_tilt must have the same length"
        )
    if len(surface_orientation) < 1:
        raise ValueError("At least one surface is required.")


@log_function_call
def calculate_multiple_surfaces_battery_performance(
    photovoltaic_model: PhotovoltaicModel = PhotovoltaicModel.pvgis,
    battery_model: BatteryModel = BatteryModel.simple,
    battery_type: BatteryType = BatteryType.li_ion_12v,
    consumption_alignment: ConsumptionAlignment = (ConsumptionAlignment.timezone),
    longitude: float = 0.0,
    latitude: float = 0.0,
    elevation: float = 0.0,
    surface_orientation: list[float] | None = None,
    surface_tilt: list[float] | None = None,
    timestamps: DatetimeIndex | None = None,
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
    apply_reflectivity_factor: bool | None = None,
    solar_position_model: SolarPositionModel = SOLAR_POSITION_ALGORITHM_DEFAULT,
    sun_horizon_position: List[SunHorizonPositionModel] = SUN_HORIZON_POSITION_DEFAULT,
    solar_incidence_model: SolarIncidenceModel = SolarIncidenceModel.iqbal,
    zero_negative_solar_incidence_angle: bool = ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
    horizon_profile: DataArray | None = None,
    shading_model: ShadingModel = ShadingModel.pvgis,
    shading_states: List[ShadingState] = SHADING_STATE_DEFAULT,
    solar_time_model: SolarTimeModel = SOLAR_TIME_ALGORITHM_DEFAULT,
    solar_constant: float = SOLAR_CONSTANT,
    perigee_offset: float = PERIGEE_OFFSET,
    eccentricity_correction_factor: float = ECCENTRICITY_CORRECTION_FACTOR,
    angle_output_units: str = RADIANS,
    photovoltaic_module_type: PhotovoltaicModuleType = PhotovoltaicModuleType.Monofacial,
    bifacialy_factor: float = BIFACIALY_FACTOR_DEFAULT,
    module_height: float = MODULE_HEIGHT_DEFAULT,
    module_length: float = MODULE_LENGTH_DEFAULT,
    photovoltaic_module: PhotovoltaicModuleModel = (
        PhotovoltaicModuleModel.CSI_FREE_STANDING_2025
    ),
    peak_power: list[float] | None = None,
    system_efficiency: float | None = SYSTEM_EFFICIENCY_BATTERY_DEFAULT,
    power_model: PhotovoltaicModulePerformanceModel = (
        PhotovoltaicModulePerformanceModel.king
    ),
    radiation_cutoff_threshold: float = RADIATION_CUTOFF_THRESHHOLD,
    temperature_model: ModuleTemperatureAlgorithm = ModuleTemperatureAlgorithm.faiman,
    efficiency: float | None = EFFICIENCY_FACTOR_DEFAULT,
    battery_capacity_wh: float = 1000.0,
    cutoff_percent: float = 0.0,
    consumption: Consumption = 1000.0,
    consumption_fraction: ndarray | None = None,
    power_matrix: PowerMatrix | None = None,
    charge_matrix: ChargeMatrix | None = None,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    multi_thread: bool = MULTI_THREAD_FLAG_DEFAULT,
    validate_output: bool = VALIDATE_OUTPUT_DEFAULT,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    log: int = LOG_LEVEL_DEFAULT,
    fingerprint: bool = FINGERPRINT_FLAG_DEFAULT,
    profile: bool = cPROFILE_FLAG_DEFAULT,
) -> BatteryPower:
    """Estimate battery balance for multiple solar surfaces.

    Surface orientation, tilt, and peak power are parallel lists of equal
    length. Photovoltaic power is summed across surfaces, then the same
    battery solvers as :func:`calculate_battery_performance` run on the
    combined series.

    For ``simplified``, each surface converts horizontal irradiance to
    inclined POA with its tilt/orientation, then
    ``POA × system_efficiency × peak``; surface powers are summed (legacy
    SHS). For ``coupled-iv``, each surface is transposed to POA, then a
    peak-weighted equivalent POA feeds one electrical solve with
    ``sum(peak_power)``. For ``pvgis``, each surface is evaluated via
    :func:`~pvgis.api.power.photovoltaic_multiple_surfaces.calculate_photovoltaic_power_output_series_from_multiple_surfaces`.

    Parameters
    ----------
    surface_orientation, surface_tilt : list of float
        Array geometry in radians, one value per surface.
    peak_power : list of float
        Peak power in kWp per surface.
    multi_thread : bool, optional
        Forwarded to the multi-surface PV calculator.
    Other parameters
        Same meaning as :func:`calculate_battery_performance`.

    Returns
    -------
    BatteryPower
        Full-length balance series for the summed array.

    Raises
    ------
    ValueError
        If the surface lists have unequal or empty lengths.
    """
    if apply_reflectivity_factor is None:
        if (
            battery_model == BatteryModel.coupled_iv
            or photovoltaic_model == PhotovoltaicModel.simplified
        ):
            apply_reflectivity_factor = False
        else:
            apply_reflectivity_factor = ANGULAR_LOSS_FACTOR_FLAG_DEFAULT
    if surface_orientation is None:
        surface_orientation = [SURFACE_ORIENTATION_DEFAULT_IN_RADIANS]
    if surface_tilt is None:
        surface_tilt = [SURFACE_TILT_DEFAULT_IN_RADIANS]
    if peak_power is None:
        peak_power = [PEAK_POWER_DEFAULT]
    _validate_multi_surface_lists(surface_orientation, surface_tilt, peak_power)
    total_peak_power = float(sum(peak_power))

    # coupled-iv: peak-weighted POA across surfaces, one electrical solve.
    if battery_model == BatteryModel.coupled_iv:
        if timestamps is None:
            timestamps = DatetimeIndex([Timestamp.now(tz="UTC")])
        if charge_matrix is None:
            charge_matrix = _scaled_charge_matrix(
                battery_capacity_wh, cutoff_percent, battery_type
            )
        return _calculate_coupled_iv_battery_performance(
            mounting=MountingType.fixed,
            tracking_type=None,
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=[float(v) for v in surface_orientation],
            surface_tilt=[float(v) for v in surface_tilt],
            peak_power=[float(v) for v in peak_power],
            timestamps=timestamps,
            timezone=timezone,
            global_horizontal_irradiance=global_horizontal_irradiance,
            direct_horizontal_irradiance=direct_horizontal_irradiance,
            temperature_series=temperature_series,
            linke_turbidity_factor_series=linke_turbidity_factor_series,
            apply_atmospheric_refraction=apply_atmospheric_refraction,
            refracted_solar_zenith=refracted_solar_zenith,
            albedo=albedo,
            apply_reflectivity_factor=apply_reflectivity_factor,
            solar_position_model=solar_position_model,
            sun_horizon_position=sun_horizon_position,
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
            photovoltaic_module_type=photovoltaic_module_type,
            battery_capacity_wh=battery_capacity_wh,
            cutoff_percent=cutoff_percent,
            consumption_fraction=consumption_fraction,
            power_matrix=power_matrix,
            charge_matrix=charge_matrix,
            consumption_options=dict(
                consumption=consumption,
                consumption_fraction=consumption_fraction,
                consumption_alignment=consumption_alignment,
                timezone=timezone,
                longitude=longitude,
                latitude=latitude,
            ),
            dtype=dtype,
            array_backend=array_backend,
            validate_output=validate_output,
            verbose=verbose,
            log=log,
            fingerprint=fingerprint,
        )

    if timestamps is None:
        timestamps = DatetimeIndex([Timestamp.now(tz="UTC")])

    if charge_matrix is None and battery_model != BatteryModel.simple:
        charge_matrix = _scaled_charge_matrix(
            battery_capacity_wh, cutoff_percent, battery_type
        )

    _warn_if_simplified_ignores_tracking_or_bifacial(
        photovoltaic_model=photovoltaic_model,
        photovoltaic_module_type=photovoltaic_module_type,
    )
    if photovoltaic_model == PhotovoltaicModel.simplified:
        consumption_options = dict(
            consumption=consumption,
            consumption_fraction=consumption_fraction,
            consumption_alignment=consumption_alignment,
            timezone=timezone,
            longitude=longitude,
            latitude=latitude,
        )
        simplified_system_efficiency = (
            SYSTEM_EFFICIENCY_BATTERY_DEFAULT
            if system_efficiency is None
            else float(system_efficiency)
        )
        hourly_power, day_mask, timestamps, photovoltaic_components = (
            _simplified_power_from_inclined_surfaces(
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                surface_orientation=[float(v) for v in surface_orientation],
                surface_tilt=[float(v) for v in surface_tilt],
                peak_power=[float(v) for v in peak_power],
                system_efficiency=simplified_system_efficiency,
                timestamps=timestamps,
                timezone=timezone,
                global_horizontal_irradiance=global_horizontal_irradiance,
                direct_horizontal_irradiance=direct_horizontal_irradiance,
                linke_turbidity_factor_series=linke_turbidity_factor_series,
                apply_atmospheric_refraction=apply_atmospheric_refraction,
                refracted_solar_zenith=refracted_solar_zenith,
                albedo=albedo,
                apply_reflectivity_factor=apply_reflectivity_factor,
                solar_position_model=solar_position_model,
                sun_horizon_position=sun_horizon_position,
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
                photovoltaic_module_type=photovoltaic_module_type,
            )
        )
        return _balance_battery_from_hourly_power(
            hourly_power_w=hourly_power,
            day_mask=day_mask,
            photovoltaic_components=photovoltaic_components,
            battery_model=battery_model,
            charge_matrix=charge_matrix,
            timestamps=timestamps,
            battery_capacity_wh=battery_capacity_wh,
            cutoff_percent=cutoff_percent,
            consumption_options=consumption_options,
        )

    photovoltaic_power = (
        calculate_photovoltaic_power_output_series_from_multiple_surfaces(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            timestamps=timestamps,
            timezone=timezone,
            global_horizontal_irradiance=global_horizontal_irradiance,
            direct_horizontal_irradiance=direct_horizontal_irradiance,
            spectral_factor_series=spectral_factor_series,
            temperature_series=temperature_series,
            wind_speed_series=wind_speed_series,
            dtype=dtype,
            array_backend=array_backend,
            multi_thread=multi_thread,
            surface_orientation=surface_orientation,
            surface_tilt=surface_tilt,
            linke_turbidity_factor_series=linke_turbidity_factor_series,
            apply_atmospheric_refraction=apply_atmospheric_refraction,
            refracted_solar_zenith=refracted_solar_zenith,
            albedo=albedo,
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
            verbose=verbose,
            log=log,
            fingerprint=fingerprint,
            profile=profile,
            validate_output=validate_output,
        )
    )
    hourly_power_w = np.asarray(photovoltaic_power.value, dtype=float).reshape(-1)
    photovoltaic_components = dict(photovoltaic_power.components or {})

    return _balance_battery_from_hourly_power(
        hourly_power_w=hourly_power_w,
        day_mask=hourly_power_w,
        photovoltaic_components=photovoltaic_components,
        battery_model=battery_model,
        charge_matrix=charge_matrix,
        timestamps=timestamps,
        battery_capacity_wh=battery_capacity_wh,
        cutoff_percent=cutoff_percent,
        consumption_options=dict(
            consumption=consumption,
            consumption_fraction=consumption_fraction,
            consumption_alignment=consumption_alignment,
            timezone=timezone,
            longitude=longitude,
            latitude=latitude,
        ),
    )


# Back-compat alias (former battery-first name)
calculate_battery_performance_from_multiple_surfaces = (
    calculate_multiple_surfaces_battery_performance
)
