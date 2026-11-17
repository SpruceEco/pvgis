"""Hourly off-grid battery balance (power series CLI).

``--photovoltaic-model`` chooses how photovoltaic power is built (simplified
or pvgis). ``--performance-ratio`` sets the constant for the simplified
model (default 0.68). ``--battery-model`` chooses SOC physics (simple,
maximum-power-point, coupled-iv). ``--battery-type`` chooses the built-in
chemistry / voltage table. ``--consumption-alignment`` chooses timezone
(default) or legacy longitude roll.

Series output (SOC CSV / uniplot / statistics) lives here. Annual and monthly
summary tables live under ``pvgis performance battery``.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Annotated, List, Literal
from zoneinfo import ZoneInfo

import numpy as np
import typer
from pandas import DatetimeIndex, Timestamp
from rich import print
from xarray import DataArray

from pvgis import (
    LinkeTurbidityFactor,
    BatteryPower,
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
    calculate_battery_performance,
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
from pvgis.cli.typer.photovoltaic import (
    typer_option_bifacialy_factor,
    typer_option_module_height,
    typer_option_module_length,
    typer_option_photovoltaic_module_model,
    typer_option_photovoltaic_module_peak_power,
    typer_option_photovoltaic_module_type,
)
from pvgis.cli.typer.position import (
    typer_argument_surface_orientation,
    typer_argument_surface_tilt,
    typer_option_solar_incidence_model,
    typer_option_solar_position_model,
    typer_option_sun_horizon_position,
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
from pvgis.cli.print.battery import (
    build_battery_components,
    print_battery_charge_state_frequency,
    print_battery_performance_tables,
    print_battery_series_table,
)
from pvgis.cli.print.qr import QuickResponseCode
from pvgis.cli.typer.output import (
    typer_option_command_metadata,
    typer_option_csv,
    typer_option_fingerprint,
    typer_option_index,
    typer_option_quick_response,
    typer_option_rounding_places,
)
from pvgis.cli.rich_help_panel_names import rich_help_panel_plotting
from pvgis.cli.typer.battery import (
    typer_option_battery_cutoff,
    typer_option_battery_model,
    typer_option_battery_size,
    typer_option_battery_type,
    typer_option_consumption_alignment,
    consumption_from_option,
    typer_option_consumption,
    typer_option_performance_ratio,
    typer_option_photovoltaic_model,
)
from pvgis.cli.typer.plot import (
    typer_option_uniplot_terminal_width,
)
from pvgis.cli.typer.statistics import (
    typer_option_analysis,
    typer_option_groupby,
    typer_option_statistics,
)
from pvgis.cli.typer.timing import typer_option_solar_time_model
from pvgis.cli.typer.verbosity import typer_option_quiet, typer_option_verbose
from pvgis.cli.typer.wind_speed import typer_argument_wind_speed_series
from pvgis.constants import (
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
    PERFORMANCE_RATIO,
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
    SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_ORIENTATION_DEFAULT,
    SURFACE_TILT_COLUMN_NAME,
    SURFACE_TILT_DEFAULT,
    SYSTEM_EFFICIENCY_DEFAULT,
    TEMPERATURE_DEFAULT,
    TERMINAL_WIDTH_FRACTION,
    TOLERANCE_DEFAULT,
    UNIPLOT_FLAG_DEFAULT,
    VERBOSE_LEVEL_DEFAULT,
    WIND_SPEED_DEFAULT,
    ZERO_NEGATIVE_INCIDENCE_ANGLE_DEFAULT,
)


def _series_from_constant_or_path(source: str) -> np.ndarray:
    """Parse a scalar, comma-separated list, or NetCDF path into a flat array.

    Parameters
    ----------
    source : str
        File path, comma-separated floats, or a single float string.

    Returns
    -------
    ndarray
        One-dimensional float series.
    """
    path = Path(source)
    if path.exists():
        from pvgis.api.series.open import (
            read_data_array_or_set,
            resolve_dataset_variable,
        )
        from xarray import Dataset

        opened = read_data_array_or_set(path)
        if isinstance(opened, Dataset):
            opened = opened[resolve_dataset_variable(opened, None)]
        return np.asarray(opened.values, dtype=float).reshape(-1)
    if "," in source:
        return np.fromstring(source, sep=",", dtype=float)
    return np.array([float(source)], dtype=float)


def _emit_battery_cli_output(
    *,
    ctx: typer.Context,
    power: BatteryPower,
    timestamps: DatetimeIndex | None,
    longitude: float,
    latitude: float,
    elevation: float,
    surface_orientation: float,
    surface_tilt: float,
    photovoltaic_model: PhotovoltaicModel,
    battery_model: BatteryModel,
    battery_type: BatteryType,
    output: Literal["series", "summary"],
    quiet: bool,
    verbose: int,
    rounding_places: int,
    analysis: bool,
    statistics: bool,
    groupby: str | None,
    uniplot: bool,
    terminal_width_fraction: float,
    fingerprint: bool,
    metadata: bool,
    quick_response_code: QuickResponseCode,
    csv: Path | None,
    index: bool,
    timezone: ZoneInfo | None = None,
    time_offset_hours: float = 0.0,
) -> None:
    """Shared power/performance CLI output (series vs summary tables).

    Parameters
    ----------
    ctx : typer.Context
        Click/Typer context for metadata printing.
    power : BatteryPower
        Balance series from :func:`~pvgis.api.power.battery.calculate_battery_performance`.
    timestamps : DatetimeIndex or None
        Series time axis for tables and plots.
    longitude, latitude, elevation : float
        Site coordinates for headers and components.
    surface_orientation, surface_tilt : float
        Surface angles forwarded to uniplot and the analysis panel.
    photovoltaic_model, battery_model, battery_type : enum
        Mode labels stored on components and QR metadata.
    output : {``series``, ``summary``}
        ``series`` for ``power battery``; ``summary`` for ``performance battery``.
    quiet, verbose, rounding_places, analysis, statistics, groupby, uniplot,
    terminal_width_fraction, fingerprint, metadata, quick_response_code, csv,
    index, timezone, time_offset_hours
        Standard CLI output switches (same meaning as other power commands).
    """
    from pvgis.api.utilities.conversions import round_float_values

    components = build_battery_components(
        power,
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        photovoltaic_model=photovoltaic_model.value,
        battery_model=battery_model.value,
        battery_type=battery_type.value,
        fingerprint=fingerprint,
        timestamps=timestamps,
    )
    orientation = (
        surface_orientation.value
        if hasattr(surface_orientation, "value")
        else surface_orientation
    )
    tilt = surface_tilt.value if hasattr(surface_tilt, "value") else surface_tilt
    components.setdefault(SURFACE_ORIENTATION_COLUMN_NAME, orientation)
    components.setdefault(SURFACE_TILT_COLUMN_NAME, tilt)
    power.components = components

    if quick_response_code.value != QuickResponseCode.NoneValue:
        from pvgis.cli.print.qr import print_quick_response_code

        print_quick_response_code(
            dictionary=components,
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

    if analysis:
        from pvgis.constants import (
            GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
            PEAK_POWER_COLUMN_NAME,
            TECHNOLOGY_COLUMN_NAME,
        )
        from pvgis.cli.print.performance import print_change_percentages_panel

        inclined = components.get(
            GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME
        )
        timestamps_size = 0 if timestamps is None else len(timestamps)
        has_analysis_table = (
            inclined is not None
            and timestamps_size > 0
            and np.asarray(inclined).size == timestamps_size
        )
        # coupled-iv has no PV cascade: still show Solar Surface / Time / Module.
        has_module_context = (
            components.get(PEAK_POWER_COLUMN_NAME) is not None
            or components.get(TECHNOLOGY_COLUMN_NAME) is not None
        )
        if has_analysis_table or has_module_context:
            print_change_percentages_panel(
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                timestamps=timestamps,
                timezone=timezone,
                dictionary=components,
                rounding_places=1,
                fingerprint=fingerprint,
                verbose=verbose,
                time_offset_hours=time_offset_hours,
                include_analysis_table=has_analysis_table,
            )

    if not quiet:
        if output == "summary":
            print_battery_performance_tables(power, timestamps=timestamps)
        elif verbose > 0:
            print_battery_series_table(
                power,
                timestamps=timestamps,
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                rounding_places=rounding_places,
                index=index,
                verbose=verbose,
            )
        else:
            series = np.asarray(power.value, dtype=float).reshape(-1)
            print(",".join(round_float_values(series, rounding_places).astype(str)))

    if statistics:
        from pvgis.cli.print.series import print_series_statistics

        print_series_statistics(
            data_array=np.asarray(power.value, dtype=float),
            timestamps=timestamps,
            groupby=groupby,
            title="Off-grid state of charge",
            rounding_places=rounding_places,
        )

    if uniplot:
        from pvgis.api.plot import uniplot_data_array_series

        capacity = float(power.energy_capacity_wh)
        soc = np.asarray(power.value, dtype=float).reshape(-1)
        plot_timestamps = DatetimeIndex(timestamps)
        # Terminal width cannot resolve multi-year hourly SOC (solid blob).
        number_of_steps = soc.size
        hours_per_day = 24
        if number_of_steps > hours_per_day * 400:
            import xarray as xr

            data_array = xr.DataArray(soc, coords=[plot_timestamps], dims=["time"])
            data_array = data_array.resample(time="1MS").mean()
            soc = np.asarray(data_array.values, dtype=float)
            plot_timestamps = DatetimeIndex(data_array.time.values)
            title = "State of charge (monthly mean)"
        elif number_of_steps > hours_per_day * 45:
            import xarray as xr

            data_array = xr.DataArray(soc, coords=[plot_timestamps], dims=["time"])
            data_array = data_array.resample(time="1D").mean()
            soc = np.asarray(data_array.values, dtype=float)
            plot_timestamps = DatetimeIndex(data_array.time.values)
            title = "State of charge (daily mean)"
        else:
            title = "State of charge"

        uniplot_data_array_series(
            data_array=soc,
            longitude=longitude,
            latitude=latitude,
            orientation=orientation,
            tilt=tilt,
            timestamps=plot_timestamps,
            lines=True,
            color=False,
            y_min=0.0,
            y_max=capacity if capacity > 0.0 else None,
            title=title,
            label="SOC",
            unit="Wh",
            terminal_width_fraction=terminal_width_fraction,
        )
        if output == "summary":
            print_battery_charge_state_frequency(power, timestamps=timestamps)

    if metadata:
        from pvgis.cli.print.metadata import print_command_metadata

        print_command_metadata(context=ctx)

    if fingerprint and not analysis:
        from pvgis.cli.print.fingerprint import print_finger_hash

        print_finger_hash(dictionary=components)

    if csv:
        from pvgis.cli.write import write_irradiance_csv

        write_irradiance_csv(
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            dictionary=components,
            filename=csv,
            index=index,
        )


def battery(
    ctx: typer.Context,
    longitude: Annotated[float, typer_argument_longitude] = 0.0,
    latitude: Annotated[float, typer_argument_latitude] = 45.0,
    elevation: Annotated[float, typer_argument_elevation] = 100.0,
    surface_orientation: Annotated[
        float, typer_argument_surface_orientation
    ] = SURFACE_ORIENTATION_DEFAULT,
    surface_tilt: Annotated[float, typer_argument_surface_tilt] = SURFACE_TILT_DEFAULT,
    timestamps: Annotated[DatetimeIndex | None, typer_argument_timestamps] = str(
        Timestamp.now()
    ),
    photovoltaic_model: Annotated[
        PhotovoltaicModel, typer_option_photovoltaic_model
    ] = PhotovoltaicModel.simplified,
    performance_ratio: Annotated[
        float, typer_option_performance_ratio
    ] = PERFORMANCE_RATIO,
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
    peak_power: Annotated[float, typer_option_photovoltaic_module_peak_power] = 1.0,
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
            help="Plot the state-of-charge time series in the terminal",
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
    """Balance a battery against hourly photovoltaic power and consumption.

    Under ``pvgis power battery`` the default output is the hourly state-of-charge
    series (same style as other power commands). Under ``pvgis performance
    battery`` the output is the photovoltaic analysis table plus annual /
    monthly battery summary tables (add ``--uniplot`` for the charge-state
    frequency plot). PV analysis is on by default only for ``performance``;
    use ``--analysis`` under ``power`` to opt in.

    Notes
    -----
    ``--photovoltaic-model`` chooses how PV Wh is built (``simplified`` or
    ``pvgis``). ``--battery-model`` chooses SOC physics (``simple``,
    ``maximum-power-point``, or ``coupled-iv``). ``coupled-iv`` ignores
    ``--photovoltaic-model`` and uses the built-in CSI power surface.
    Option help text lives in :mod:`pvgis.cli.typer.battery`.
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

    parent_name = ""
    if ctx.parent is not None:
        parent_name = getattr(ctx.parent, "info", None)
        parent_name = getattr(parent_name, "name", "") or ""
        if not parent_name:
            parent_name = getattr(ctx.parent, "command", None)
            parent_name = getattr(parent_name, "name", "") or ""
    output: Literal["series", "summary"] = (
        "summary" if parent_name == "performance" else "series"
    )
    # PV analysis belongs to ``performance`` by default; ``power`` is opt-in.
    analysis_source = ctx.get_parameter_source("analysis")
    if output == "summary" and analysis_source != ParameterSource.COMMANDLINE:
        analysis = True
    if analysis and verbose < 7:
        verbose = 9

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

    result = calculate_battery_performance(
        photovoltaic_model=photovoltaic_model,
        battery_model=battery_model,
        battery_type=battery_type,
        consumption_alignment=consumption_alignment,
        performance_ratio=performance_ratio,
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
        angle_output_units=RADIANS,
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
        verbose=verbose,
        log=log,
    )
    series_size = int(np.asarray(result.value).size)
    if timestamps is None or len(timestamps) != series_size:
        timestamps = _hourly_timestamps_covering(
            timestamps if timestamps is not None else DatetimeIndex([]),
            series_size,
        )
    time_offset_hours = resolve_time_offset_hours(
        time_offset_data,
        longitude=longitude,
        latitude=latitude,
    )
    _emit_battery_cli_output(
        ctx=ctx,
        power=result,
        timestamps=timestamps,
        longitude=convert_float_to_degrees_if_requested(longitude, DEGREES),
        latitude=convert_float_to_degrees_if_requested(latitude, DEGREES),
        elevation=elevation,
        surface_orientation=orientation,
        surface_tilt=tilt,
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
    )
