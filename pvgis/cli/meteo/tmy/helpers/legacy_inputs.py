"""Build per-variable TMY input mappings for the legacy PVGIS implementation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path

from numpy import ndarray
from pandas import DatetimeIndex, Timestamp
from xarray import DataArray, Dataset

from pvgis.algorithms.tmy.pvgis_legacy.models import PvgisLegacyWeightingScheme
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
    selection_variables_for_pvgis_legacy_scheme,
)
from pvgis.api.series.models import MethodForInexactMatches
from pvgis.api.series.select import select_time_series
from pvgis.api.datetime.frequency import require_at_least_daily_timestamps
from pvgis.cli.meteo.tmy.helpers.inputs import (
    ClearSkySeries,
    _is_scalar_series,
    _reference_grid,
    _simulate_clear_sky_series,
)
from pvgis.cli.typer.meteorological_series import MeteorologicalSeriesInput
from pvgis.constants import LOG_LEVEL_DEFAULT


class DerivedDiffuseSeries(Enum):
    """Diffuse horizontal irradiance derived from GHI minus horizontal beam."""

    DIFFUSE_HORIZONTAL_IRRADIANCE = "diffuse_horizontal_irradiance"


TimeSeriesSource = (
    Path
    | int
    | float
    | ndarray
    | DataArray
    | ClearSkySeries
    | DerivedDiffuseSeries
)


@dataclass(frozen=True)
class LegacySeriesSelectionContext:
    """Shared location and time-series selection parameters."""

    longitude: float
    latitude: float
    elevation: float
    timestamps: Timestamp | DatetimeIndex
    start_time: datetime | None
    end_time: datetime | None
    neighbor_lookup: MethodForInexactMatches
    tolerance: float | None
    mask_and_scale: bool
    in_memory: bool
    verbose: int
    log: int = LOG_LEVEL_DEFAULT


def _requires_radiation_inputs(
    variables: list[PvgisLegacyMeteorologicalVariable],
) -> bool:
    return any(
        variable
        in {
            PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
            PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT,
            PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE,
        }
        for variable in variables
    )


def build_pvgis_legacy_meteorological_time_series_inputs(
    *,
    temperature_series: MeteorologicalSeriesInput,
    relative_humidity_series: MeteorologicalSeriesInput,
    global_horizontal_irradiance_series: Path | None,
    direct_horizontal_irradiance_series: Path | None,
    wind_speed_series: MeteorologicalSeriesInput,
    weighting_scheme: PvgisLegacyWeightingScheme,
    include_wind_for_tiebreak: bool,
) -> tuple[
    dict[PvgisLegacyMeteorologicalVariable, TimeSeriesSource],
    dict[PvgisLegacyMeteorologicalVariable, str | None],
]:
    """Map each legacy meteorological variable to its source and data variable."""
    meteorological_time_series: dict[PvgisLegacyMeteorologicalVariable, TimeSeriesSource] = {}
    data_variables: dict[PvgisLegacyMeteorologicalVariable, str | None] = {}

    variables_to_resolve = selection_variables_for_pvgis_legacy_scheme(weighting_scheme)
    if (
        include_wind_for_tiebreak
        and PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED not in variables_to_resolve
    ):
        variables_to_resolve = [
            *variables_to_resolve,
            PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED,
        ]

    for meteorological_variable in variables_to_resolve:
        if meteorological_variable == PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE:
            series_source = temperature_series
        elif meteorological_variable == PvgisLegacyMeteorologicalVariable.MEAN_RELATIVE_HUMIDITY:
            series_source = relative_humidity_series
        elif meteorological_variable == PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT:
            # Legacy ``tmy_hourly`` stores horizontal beam (SID) separately from DHI.
            series_source = (
                direct_horizontal_irradiance_series
                if direct_horizontal_irradiance_series is not None
                else ClearSkySeries.DIRECT_NORMAL_IRRADIANCE
            )
        elif (
            meteorological_variable
            == PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
        ):
            series_source = (
                global_horizontal_irradiance_series
                if global_horizontal_irradiance_series is not None
                else ClearSkySeries.GLOBAL_HORIZONTAL_IRRADIANCE
            )
        elif meteorological_variable == PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE:
            series_source = DerivedDiffuseSeries.DIFFUSE_HORIZONTAL_IRRADIANCE
        elif meteorological_variable == PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED:
            series_source = wind_speed_series
        else:
            series_source = temperature_series

        meteorological_time_series[meteorological_variable] = series_source
        data_variables[meteorological_variable] = None

    if _requires_radiation_inputs(variables_to_resolve):
        meteorological_time_series[
            PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
        ] = (
            global_horizontal_irradiance_series
            if global_horizontal_irradiance_series is not None
            else ClearSkySeries.GLOBAL_HORIZONTAL_IRRADIANCE
        )
        data_variables[PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE] = None

        if (
            PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE
            not in meteorological_time_series
        ):
            meteorological_time_series[
                PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE
            ] = DerivedDiffuseSeries.DIFFUSE_HORIZONTAL_IRRADIANCE
            data_variables[
                PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE
            ] = None

    return meteorological_time_series, data_variables


def _resolve_reference_grid(
    reference_time_series: MeteorologicalSeriesInput,
    *,
    context: LegacySeriesSelectionContext,
    frequency: str | None,
) -> tuple[DataArray, DatetimeIndex]:
    if isinstance(reference_time_series, Path | DataArray):
        reference = select_time_series(
            time_series=reference_time_series,
            longitude=context.longitude,
            latitude=context.latitude,
            timestamps=context.timestamps,
            start_time=context.start_time,
            end_time=context.end_time,
            neighbor_lookup=context.neighbor_lookup,
            tolerance=context.tolerance,
            mask_and_scale=context.mask_and_scale,
            in_memory=context.in_memory,
            verbose=context.verbose,
        )
        return reference, DatetimeIndex(reference.get_index("time"))
    return _reference_grid(
        timestamps=context.timestamps,
        start_time=context.start_time,
        end_time=context.end_time,
        frequency=frequency,
    )


def _materialize_scalar_or_clear_sky_series(
    series_source: TimeSeriesSource,
    *,
    reference: DataArray,
    reference_timestamps: DatetimeIndex,
    context: LegacySeriesSelectionContext,
) -> DataArray:
    if _is_scalar_series(series_source):
        return reference * 0 + float(series_source)
    if isinstance(series_source, ClearSkySeries):
        clear_sky_values = _simulate_clear_sky_series(
            series_source,
            longitude=context.longitude,
            latitude=context.latitude,
            elevation=context.elevation,
            timestamps=reference_timestamps,
            log=context.log,
        )
        return reference * 0 + clear_sky_values
    return series_source


def _load_irradiance_series(
    series_source: TimeSeriesSource | None,
    *,
    reference: DataArray,
    reference_timestamps: DatetimeIndex,
    context: LegacySeriesSelectionContext,
) -> DataArray:
    if series_source is None:
        raise ValueError(
            "PVGIS legacy radiation inputs require global horizontal irradiance "
            "and horizontal beam irradiance to derive diffuse horizontal irradiance."
        )
    if _is_scalar_series(series_source):
        return reference * 0 + float(series_source)
    if isinstance(series_source, ClearSkySeries):
        clear_sky_values = _simulate_clear_sky_series(
            series_source,
            longitude=context.longitude,
            latitude=context.latitude,
            elevation=context.elevation,
            timestamps=reference_timestamps,
            log=context.log,
        )
        return reference * 0 + clear_sky_values
    if isinstance(series_source, DataArray):
        return series_source
    return select_time_series(
        time_series=series_source,
        longitude=context.longitude,
        latitude=context.latitude,
        timestamps=context.timestamps,
        start_time=context.start_time,
        end_time=context.end_time,
        mask_and_scale=context.mask_and_scale,
        neighbor_lookup=context.neighbor_lookup,
        tolerance=context.tolerance,
        in_memory=context.in_memory,
        verbose=context.verbose,
    )


def _as_dataarray(series: DataArray | Dataset) -> DataArray:
    if isinstance(series, DataArray):
        return series
    return series[list(series.data_vars)[0]]


def _derive_diffuse_horizontal_irradiance(
    materialized: dict[PvgisLegacyMeteorologicalVariable, Path | DataArray],
    *,
    global_horizontal_irradiance_series: TimeSeriesSource | None,
    horizontal_beam_irradiance_series: TimeSeriesSource | None,
    reference: DataArray,
    reference_timestamps: DatetimeIndex,
    context: LegacySeriesSelectionContext,
) -> DataArray:
    """Derive DHI as GHI minus horizontal beam, matching legacy ``tmy_hourly``."""
    ghi = materialized.get(PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE)
    horizontal_beam = materialized.get(
        PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT
    )

    if ghi is None or isinstance(ghi, Path):
        ghi = _load_irradiance_series(
            ghi if isinstance(ghi, Path) else global_horizontal_irradiance_series,
            reference=reference,
            reference_timestamps=reference_timestamps,
            context=context,
        )
    if horizontal_beam is None or isinstance(horizontal_beam, Path):
        horizontal_beam = _load_irradiance_series(
            horizontal_beam
            if isinstance(horizontal_beam, Path)
            else horizontal_beam_irradiance_series,
            reference=reference,
            reference_timestamps=reference_timestamps,
            context=context,
        )

    return (_as_dataarray(ghi) - _as_dataarray(horizontal_beam)).rename(
        "diffuse_horizontal_irradiance"
    )


def materialize_pvgis_legacy_meteorological_time_series(
    meteorological_time_series: dict[PvgisLegacyMeteorologicalVariable, TimeSeriesSource],
    *,
    reference_time_series: MeteorologicalSeriesInput,
    global_horizontal_irradiance_series: TimeSeriesSource | None = None,
    direct_horizontal_irradiance_series: TimeSeriesSource | None = None,
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps: Timestamp | DatetimeIndex,
    start_time: datetime | None,
    end_time: datetime | None,
    neighbor_lookup: MethodForInexactMatches,
    tolerance: float | None,
    mask_and_scale: bool,
    in_memory: bool,
    verbose: int,
    frequency: str | None = None,
    log: int = LOG_LEVEL_DEFAULT,
) -> dict[PvgisLegacyMeteorologicalVariable, Path | DataArray]:
    """Expand scalar and clear-sky inputs onto the reference time axis."""
    context = LegacySeriesSelectionContext(
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        timestamps=timestamps,
        start_time=start_time,
        end_time=end_time,
        neighbor_lookup=neighbor_lookup,
        tolerance=tolerance,
        mask_and_scale=mask_and_scale,
        in_memory=in_memory,
        verbose=verbose,
        log=log,
    )

    needs_diffuse_derivation = any(
        isinstance(series_source, DerivedDiffuseSeries)
        for series_source in meteorological_time_series.values()
    )
    needs_reference = needs_diffuse_derivation or any(
        _is_scalar_series(series_source) or isinstance(series_source, ClearSkySeries)
        for series_source in meteorological_time_series.values()
    )

    reference: DataArray | None = None
    reference_timestamps: DatetimeIndex | None = None
    if needs_reference:
        reference, reference_timestamps = _resolve_reference_grid(
            reference_time_series,
            context=context,
            frequency=frequency,
        )
        require_at_least_daily_timestamps(
            reference_timestamps,
            context="reference time axis for expanded constants",
        )

    materialized: dict[PvgisLegacyMeteorologicalVariable, Path | DataArray] = {}
    for meteorological_variable, series_source in meteorological_time_series.items():
        if isinstance(series_source, DerivedDiffuseSeries):
            continue
        if meteorological_variable == PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE:
            continue
        if _is_scalar_series(series_source) or isinstance(series_source, ClearSkySeries):
            materialized[meteorological_variable] = _materialize_scalar_or_clear_sky_series(
                series_source,
                reference=reference,
                reference_timestamps=reference_timestamps,
                context=context,
            )
        else:
            materialized[meteorological_variable] = series_source

    ghi_source = meteorological_time_series.get(
        PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        global_horizontal_irradiance_series,
    )
    if ghi_source is not None and not isinstance(ghi_source, DerivedDiffuseSeries):
        if _is_scalar_series(ghi_source) or isinstance(ghi_source, ClearSkySeries):
            materialized[PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE] = (
                _materialize_scalar_or_clear_sky_series(
                    ghi_source,
                    reference=reference,
                    reference_timestamps=reference_timestamps,
                    context=context,
                )
            )
        else:
            materialized[PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE] = (
                ghi_source
            )

    if needs_diffuse_derivation:
        materialized[PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE] = (
            _derive_diffuse_horizontal_irradiance(
                materialized,
                global_horizontal_irradiance_series=(
                    global_horizontal_irradiance_series
                    or meteorological_time_series.get(
                        PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
                    )
                ),
                horizontal_beam_irradiance_series=(
                    direct_horizontal_irradiance_series
                    or meteorological_time_series.get(
                        PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT
                    )
                ),
                reference=reference,
                reference_timestamps=reference_timestamps,
                context=context,
            )
        )

    return materialized
