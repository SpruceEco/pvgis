"""Build per-variable TMY input mappings from CLI options."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path

from numpy import ndarray, zeros
from pandas import DatetimeIndex, Timestamp
from xarray import DataArray

from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.api.datetime.datetimeindex import generate_datetime_series
from pvgis.api.datetime.frequency import require_at_least_daily_timestamps
from pvgis.api.series.models import MethodForInexactMatches
from pvgis.api.series.select import select_time_series
from pvgis.api.tmy.clear_sky import (
    clear_sky_direct_normal_irradiance,
    clear_sky_global_horizontal_irradiance,
)
from pvgis.api.irradiance.direct.normal_from_horizontal import (
    calculate_direct_normal_from_horizontal_irradiance_series,
)
from pvgis.cli.typer.meteorological_series import MeteorologicalSeriesInput
from pvgis.constants import LOG_LEVEL_DEFAULT, TIMESTAMPS_FREQUENCY_DEFAULT


class ClearSkySeries(Enum):
    """Sentinel marking an irradiance input to be simulated with clear-sky."""

    GLOBAL_HORIZONTAL_IRRADIANCE = "global_horizontal_irradiance"
    DIRECT_NORMAL_IRRADIANCE = "direct_normal_irradiance"


DEW_POINT_VARIABLES = frozenset(
    {
        MeteorologicalVariable.MAX_DEW_POINT_TEMPERATURE,
        MeteorologicalVariable.MIN_DEW_POINT_TEMPERATURE,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE,
    }
)

DRY_BULB_VARIABLES = frozenset(
    {
        MeteorologicalVariable.MAX_DRY_BULB_TEMPERATURE,
        MeteorologicalVariable.MIN_DRY_BULB_TEMPERATURE,
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
    }
)

WIND_SPEED_VARIABLES = frozenset(
    {
        MeteorologicalVariable.MAX_WIND_SPEED,
        MeteorologicalVariable.MEAN_WIND_SPEED,
    }
)

TimeSeriesSource = Path | int | float | ndarray | DataArray | ClearSkySeries


def _is_scalar_series(value: TimeSeriesSource | None) -> bool:
    return isinstance(value, int | float)


def build_meteorological_time_series_inputs(
    *,
    temperature_series: MeteorologicalSeriesInput,
    dew_point_temperature_series: MeteorologicalSeriesInput,
    relative_humidity_series: MeteorologicalSeriesInput,
    global_horizontal_irradiance_series: Path | None,
    direct_horizontal_irradiance_series: Path | None,
    wind_speed_series: MeteorologicalSeriesInput,
    meteorological_variables: list[MeteorologicalVariable],
    include_wind_for_tiebreak: bool,
) -> tuple[dict[MeteorologicalVariable, TimeSeriesSource], dict[MeteorologicalVariable, str | None]]:
    """Map each meteorological variable to its source and data variable."""
    meteorological_time_series: dict[MeteorologicalVariable, TimeSeriesSource] = {}
    data_variables: dict[MeteorologicalVariable, str | None] = {}

    variables_to_resolve = list(meteorological_variables)
    if (
        include_wind_for_tiebreak
        and MeteorologicalVariable.MEAN_WIND_SPEED not in variables_to_resolve
    ):
        variables_to_resolve.append(MeteorologicalVariable.MEAN_WIND_SPEED)

    for meteorological_variable in variables_to_resolve:
        if meteorological_variable in DRY_BULB_VARIABLES:
            series_source = temperature_series
        elif meteorological_variable in DEW_POINT_VARIABLES:
            series_source = dew_point_temperature_series
        elif (
            meteorological_variable
            == MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
        ):
            series_source = (
                global_horizontal_irradiance_series
                if global_horizontal_irradiance_series is not None
                else ClearSkySeries.GLOBAL_HORIZONTAL_IRRADIANCE
            )
        elif (
            meteorological_variable == MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE
        ):
            series_source = (
                direct_horizontal_irradiance_series
                if direct_horizontal_irradiance_series is not None
                else ClearSkySeries.DIRECT_NORMAL_IRRADIANCE
            )
        elif meteorological_variable == MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY:
            series_source = relative_humidity_series
        elif meteorological_variable in WIND_SPEED_VARIABLES:
            series_source = wind_speed_series
        else:
            series_source = temperature_series

        meteorological_time_series[meteorological_variable] = series_source
        data_variables[meteorological_variable] = None

    return meteorological_time_series, data_variables


def materialize_meteorological_time_series(
    meteorological_time_series: dict[MeteorologicalVariable, TimeSeriesSource],
    *,
    reference_time_series: MeteorologicalSeriesInput,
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
) -> dict[MeteorologicalVariable, Path | DataArray]:
    """Expand scalar and clear-sky inputs onto the reference time axis."""
    needs_reference = any(
        _is_scalar_series(series_source)
        or isinstance(series_source, ClearSkySeries)
        for series_source in meteorological_time_series.values()
    )

    reference: DataArray | None = None
    reference_timestamps: DatetimeIndex | None = None
    if needs_reference:
        if isinstance(reference_time_series, (Path, DataArray)):
            reference = select_time_series(
                time_series=reference_time_series,
                longitude=longitude,
                latitude=latitude,
                timestamps=timestamps,
                start_time=start_time,
                end_time=end_time,
                neighbor_lookup=neighbor_lookup,
                tolerance=tolerance,
                mask_and_scale=mask_and_scale,
                in_memory=in_memory,
                verbose=verbose,
            )
            reference_timestamps = DatetimeIndex(reference.get_index("time"))
        else:
            reference, reference_timestamps = _synthesise_reference_grid(
                start_time=start_time,
                end_time=end_time,
                frequency=frequency,
            )
        require_at_least_daily_timestamps(
            reference_timestamps,
            context="reference time axis for expanded constants",
        )

    materialized: dict[MeteorologicalVariable, Path | DataArray] = {}
    for meteorological_variable, series_source in meteorological_time_series.items():
        if _is_scalar_series(series_source):
            materialized[meteorological_variable] = reference * 0 + float(series_source)
        elif isinstance(series_source, ClearSkySeries):
            clear_sky_values = _simulate_clear_sky_series(
                series_source,
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                timestamps=reference_timestamps,
                log=log,
            )
            materialized[meteorological_variable] = reference * 0 + clear_sky_values
        elif (
            meteorological_variable == MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE
            and isinstance(series_source, Path | DataArray)
        ):
            direct_horizontal_irradiance = (
                series_source
                if isinstance(series_source, DataArray)
                else select_time_series(
                    time_series=series_source,
                    longitude=longitude,
                    latitude=latitude,
                    timestamps=timestamps,
                    start_time=start_time,
                    end_time=end_time,
                    neighbor_lookup=neighbor_lookup,
                    tolerance=tolerance,
                    mask_and_scale=mask_and_scale,
                    in_memory=in_memory,
                    verbose=verbose,
                )
            )
            direct_normal_irradiance = (
                calculate_direct_normal_from_horizontal_irradiance_series(
                    direct_horizontal_irradiance=direct_horizontal_irradiance.values,
                    longitude=longitude,
                    latitude=latitude,
                    timestamps=DatetimeIndex(direct_horizontal_irradiance.get_index("time")),
                    verbose=verbose,
                    log=log,
                ).value
            )
            materialized[meteorological_variable] = direct_horizontal_irradiance.copy(
                data=direct_normal_irradiance
            )
        else:
            materialized[meteorological_variable] = series_source

    return materialized


def _synthesise_reference_grid(
    *,
    start_time: datetime | None,
    end_time: datetime | None,
    frequency: str | None = None,
) -> tuple[DataArray, DatetimeIndex]:
    """Build a zero-valued reference series over a generated time grid."""
    reference_timestamps = DatetimeIndex(
        generate_datetime_series(
            start_time=start_time,
            end_time=end_time,
            frequency=frequency or TIMESTAMPS_FREQUENCY_DEFAULT,
        )
    )
    reference = DataArray(
        zeros(len(reference_timestamps)),
        coords={"time": reference_timestamps},
        dims="time",
    )
    return reference, reference_timestamps


def _simulate_clear_sky_series(
    clear_sky_series: ClearSkySeries,
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps: DatetimeIndex,
    log: int,
):
    if clear_sky_series is ClearSkySeries.GLOBAL_HORIZONTAL_IRRADIANCE:
        return clear_sky_global_horizontal_irradiance(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            timestamps=timestamps,
            log=log,
        )
    return clear_sky_direct_normal_irradiance(
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        timestamps=timestamps,
        log=log,
    )


def uses_per_variable_time_series(
    *,
    meteorological_variables: list[MeteorologicalVariable],
    temperature_series: MeteorologicalSeriesInput | None,
    relative_humidity_series: Path | None,
    global_horizontal_irradiance_series: Path | None,
    direct_horizontal_irradiance_series: Path | None,
    wind_speed_series: Path | None,
) -> bool:
    dew_point_requested = any(
        variable in DEW_POINT_VARIABLES for variable in meteorological_variables
    )
    return any(
        [
            len(meteorological_variables) > 1,
            isinstance(temperature_series, Path),
            _is_scalar_series(temperature_series),
            dew_point_requested,
            relative_humidity_series,
            global_horizontal_irradiance_series,
            direct_horizontal_irradiance_series,
            wind_speed_series,
        ]
    )
