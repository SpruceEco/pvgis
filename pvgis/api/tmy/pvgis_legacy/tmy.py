"""Legacy PVGIS ``tmy_hourly`` TMY calculation API."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np
from devtools import debug
from pandas import DatetimeIndex, Series, Timestamp
from xarray import DataArray, Dataset

from pvgis.algorithms.tmy.assemble import (
    assemble_typical_meteorological_year,
    name_tmy_series,
    smooth_month_boundaries,
)
from pvgis.algorithms.tmy.models import FinkelsteinSchaferStatisticModel
from pvgis.algorithms.tmy.pvgis_legacy.c_indexing import (
    legacy_average_wind_speed_months,
    legacy_num_years_for_daily_count,
)
from pvgis.algorithms.tmy.pvgis_legacy.daily_statistics import (
    calculate_pvgis_legacy_daily_beam_coefficient,
    calculate_pvgis_legacy_daily_diff_coefficient,
    calculate_pvgis_legacy_sequential_daily_values,
    legacy_start_year_from_series,
)
from pvgis.algorithms.tmy.pvgis_legacy.series import series_from_location_data
from pvgis.algorithms.tmy.pvgis_legacy.month_selection import (
    combine_pvgis_legacy_finkelstein_schafer_statistics,
    select_typical_months_pvgis_legacy,
    typical_month_source_years,
)
from pvgis.algorithms.tmy.pvgis_legacy.models import (
    PVGIS_LEGACY_WEIGHTING_SCHEME_DEFAULT,
    PvgisLegacyWeightingScheme,
)
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
    coerce_pvgis_legacy_weighting_scheme,
)
from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.api.series.models import MethodForInexactMatches
from pvgis.api.series.select import select_time_series
from pvgis.api.datetime.frequency import require_at_least_daily_timestamps
from pvgis.api.tmy.pvgis_legacy.finkelstein_schafer import (
    model_pvgis_legacy_finkelstein_schafer_statistics,
)
from pvgis.constants import (
    COMBINED_SCORE_COLUMN_NAME,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    IN_MEMORY_FLAG_DEFAULT,
    MASK_AND_SCALE_FLAG_DEFAULT,
    NEIGHBOR_LOOKUP_DEFAULT,
    NOT_AVAILABLE,
    SOURCE_YEARS_COLUMN_NAME,
    TMY_COLUMN_NAME,
    TOLERANCE_DEFAULT,
    TYPICAL_MONTHS_COLUMN_NAME,
    VERBOSE_LEVEL_DEFAULT,
)
from pvgis.log import log_function_call, logger


LEGACY_OUTPUT_VARIABLE: dict[
    PvgisLegacyMeteorologicalVariable, MeteorologicalVariable
] = {
    PvgisLegacyMeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE: (
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE
    ),
    PvgisLegacyMeteorologicalVariable.MEAN_RELATIVE_HUMIDITY: (
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY
    ),
    PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: (
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
    ),
    PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT: (
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE
    ),
    PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE: (
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE
    ),
    PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED: (
        MeteorologicalVariable.MEAN_WIND_SPEED
    ),
}


LEGACY_IRRADIANCE_OUTPUT_VARIABLES = frozenset(
    {
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE,
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
    }
)


def _select_location_series(
    time_series,
    *,
    variable: str | None,
    longitude: float,
    latitude: float,
    timestamps: Timestamp | DatetimeIndex,
    start_time: datetime | None,
    end_time: datetime | None,
    mask_and_scale: bool,
    neighbor_lookup: MethodForInexactMatches,
    tolerance: float | None,
    in_memory: bool,
    variable_name_as_suffix: bool,
    verbose: int,
    context: str = "legacy TMY series",
) -> DataArray | Dataset:
    if isinstance(time_series, DataArray | Dataset):
        location_series = time_series
    else:
        location_series = select_time_series(
            time_series=time_series,
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            start_time=start_time,
            end_time=end_time,
            variable=variable,
            mask_and_scale=mask_and_scale,
            neighbor_lookup=neighbor_lookup,
            tolerance=tolerance,
            in_memory=in_memory,
            variable_name_as_suffix=variable_name_as_suffix,
            verbose=verbose,
        )
    require_at_least_daily_timestamps(
        DatetimeIndex(location_series.get_index("time")),
        context=context,
    )
    return location_series


def _resolve_legacy_daily_mean_series(
    meteorological_variable: PvgisLegacyMeteorologicalVariable,
    *,
    global_horizontal_irradiance: DataArray | None,
    diffuse_horizontal_irradiance: DataArray | None,
) -> Series | None:
    if meteorological_variable in {
        PvgisLegacyMeteorologicalVariable.LEGACY_BEAM_COEFFICIENT,
        PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
    }:
        if global_horizontal_irradiance is None or diffuse_horizontal_irradiance is None:
            raise ValueError(
                "PVGIS legacy weighting requires global horizontal and diffuse "
                "horizontal irradiance series to build legacy radiation daily statistics."
            )
        return calculate_pvgis_legacy_daily_beam_coefficient(
            global_horizontal_irradiance,
            diffuse_horizontal_irradiance,
        )
    if meteorological_variable == PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE:
        if global_horizontal_irradiance is None or diffuse_horizontal_irradiance is None:
            raise ValueError(
                "PVGIS legacy PV weighting requires global horizontal and diffuse "
                "horizontal irradiance series to build legacy diffuse daily statistics."
            )
        return calculate_pvgis_legacy_daily_diff_coefficient(
            global_horizontal_irradiance,
            diffuse_horizontal_irradiance,
        )
    return None


def _load_legacy_irradiance_for_fs(
    meteorological_time_series: Mapping[
        PvgisLegacyMeteorologicalVariable, Path | DataArray | Dataset
    ],
    *,
    longitude: float,
    latitude: float,
    timestamps: Timestamp | DatetimeIndex,
    start_time: datetime | None,
    end_time: datetime | None,
    mask_and_scale: bool,
    neighbor_lookup: MethodForInexactMatches,
    tolerance: float | None,
    in_memory: bool,
    variable_name_as_suffix: bool,
    variable: str | None,
    data_variables: Mapping[PvgisLegacyMeteorologicalVariable, str] | None,
    verbose: int,
) -> tuple[DataArray | None, DataArray | None]:
    """Load GHI and DHI series required for legacy radiation FS statistics."""
    ghi_source = meteorological_time_series.get(
        PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
    )
    diffuse_source = meteorological_time_series.get(
        PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE
    )
    if ghi_source is None or diffuse_source is None:
        return None, None

    selection_kwargs = dict(
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        start_time=start_time,
        end_time=end_time,
        mask_and_scale=mask_and_scale,
        neighbor_lookup=neighbor_lookup,
        tolerance=tolerance,
        in_memory=in_memory,
        variable_name_as_suffix=variable_name_as_suffix,
        verbose=verbose,
    )

    global_horizontal_irradiance = series_from_location_data(
        _select_location_series(
            ghi_source,
            variable=(
                data_variables.get(
                    PvgisLegacyMeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
                )
                if data_variables
                else None
            ),
            **selection_kwargs,
        )
    )
    diffuse_horizontal_irradiance = series_from_location_data(
        _select_location_series(
            diffuse_source,
            variable=(
                data_variables.get(
                    PvgisLegacyMeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE
                )
                if data_variables
                else None
            ),
            **selection_kwargs,
        )
    )
    return global_horizontal_irradiance, diffuse_horizontal_irradiance


def _load_legacy_flat_monthly_wind(
    wind_time_series,
    *,
    data_variables: Mapping[PvgisLegacyMeteorologicalVariable, str] | None,
    longitude: float,
    latitude: float,
    timestamps: Timestamp | DatetimeIndex,
    start_time: datetime | None,
    end_time: datetime | None,
    mask_and_scale: bool,
    neighbor_lookup: MethodForInexactMatches,
    tolerance: float | None,
    in_memory: bool,
    variable_name_as_suffix: bool,
    verbose: int,
) -> tuple[np.ndarray, int]:
    """Load wind and build the C ``avgWindSpeedMonth`` flat layout."""
    wind_variable = (
        data_variables.get(PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED)
        if data_variables
        else None
    )
    location_series = _select_location_series(
        wind_time_series,
        variable=wind_variable,
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        start_time=start_time,
        end_time=end_time,
        mask_and_scale=mask_and_scale,
        neighbor_lookup=neighbor_lookup,
        tolerance=tolerance,
        in_memory=in_memory,
        variable_name_as_suffix=variable_name_as_suffix,
        verbose=verbose,
    )
    wind_series = series_from_location_data(location_series)
    daily_wind = calculate_pvgis_legacy_sequential_daily_values(wind_series)
    start_year = legacy_start_year_from_series(wind_series)
    num_years = legacy_num_years_for_daily_count(start_year, len(daily_wind))
    flat_wind = legacy_average_wind_speed_months(
        daily_wind,
        start_year=start_year,
        num_years=num_years,
    )
    return flat_wind, num_years


@log_function_call
def calculate_pvgis_legacy_tmy(
    meteorological_variables: Sequence[PvgisLegacyMeteorologicalVariable],
    *,
    longitude: float = float(),
    latitude: float = float(),
    timestamps: Timestamp | DatetimeIndex = Timestamp.now(),
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    variable_name_as_suffix: bool = True,
    neighbor_lookup: MethodForInexactMatches = NEIGHBOR_LOOKUP_DEFAULT,
    tolerance: float | None = TOLERANCE_DEFAULT,
    mask_and_scale: bool = MASK_AND_SCALE_FLAG_DEFAULT,
    in_memory: bool = IN_MEMORY_FLAG_DEFAULT,
    weighting_scheme: PvgisLegacyWeightingScheme | str = PVGIS_LEGACY_WEIGHTING_SCHEME_DEFAULT,
    reference_year: int | None = None,
    smooth_boundaries: bool = True,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    variable: str | None = None,
    meteorological_time_series: (
        Mapping[PvgisLegacyMeteorologicalVariable, Path | DataArray | Dataset] | None
    ) = None,
    data_variables: Mapping[PvgisLegacyMeteorologicalVariable, str] | None = None,
) -> dict[MeteorologicalVariable, dict]:
    """Calculate TMY using the legacy PVGIS ``tmy_hourly`` algorithm."""
    scheme = coerce_pvgis_legacy_weighting_scheme(weighting_scheme)
    logger.info(
        f"PVGIS legacy TMY weighting scheme: {scheme.value}; variables: "
        f"{[variable.value for variable in meteorological_variables]}"
    )

    if meteorological_time_series is None:
        raise ValueError("PVGIS legacy TMY requires per-variable time series inputs.")

    global_horizontal_irradiance, diffuse_horizontal_irradiance = _load_legacy_irradiance_for_fs(
        meteorological_time_series,
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        start_time=start_time,
        end_time=end_time,
        mask_and_scale=mask_and_scale,
        neighbor_lookup=neighbor_lookup,
        tolerance=tolerance,
        in_memory=in_memory,
        variable_name_as_suffix=variable_name_as_suffix,
        variable=variable,
        data_variables=data_variables,
        verbose=verbose,
    )

    fs_statistics: dict[PvgisLegacyMeteorologicalVariable, DataArray] = {}
    finkelstein_schafer_statistics_by_variable: dict[
        PvgisLegacyMeteorologicalVariable, dict
    ] = {}
    reference_ranked: DataArray | None = None
    flat_monthly_wind: np.ndarray | None = None
    legacy_num_years: int | None = None

    for meteorological_variable in meteorological_variables:
        logger.debug(
            f"Calculating legacy FS statistics for {meteorological_variable.value}"
        )
        variable_time_series = meteorological_time_series[meteorological_variable]
        variable_name = (
            data_variables.get(meteorological_variable) if data_variables else None
        )
        legacy_daily_mean_series = _resolve_legacy_daily_mean_series(
            meteorological_variable,
            global_horizontal_irradiance=global_horizontal_irradiance,
            diffuse_horizontal_irradiance=diffuse_horizontal_irradiance,
        )
        finkelstein_schafer_statistics = model_pvgis_legacy_finkelstein_schafer_statistics(
            time_series=variable_time_series,
            meteorological_variable=meteorological_variable,
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            start_time=start_time,
            end_time=end_time,
            mask_and_scale=mask_and_scale,
            neighbor_lookup=neighbor_lookup,
            tolerance=tolerance,
            in_memory=in_memory,
            weighting_scheme=scheme,
            daily_mean_series=legacy_daily_mean_series,
            variable_name_as_suffix=variable_name_as_suffix,
            variable=variable_name,
            verbose=verbose,
        )
        ranked_finkelstein_schafer_statistic = finkelstein_schafer_statistics.get(
            FinkelsteinSchaferStatisticModel.ranked, NOT_AVAILABLE
        )
        fs_statistics[meteorological_variable] = finkelstein_schafer_statistics.get(
            FinkelsteinSchaferStatisticModel.finkelsteinschafer, NOT_AVAILABLE
        )
        finkelstein_schafer_statistics_by_variable[meteorological_variable] = (
            finkelstein_schafer_statistics
        )
        reference_ranked = ranked_finkelstein_schafer_statistic

        if meteorological_variable == PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED:
            flat_monthly_wind, legacy_num_years = _load_legacy_flat_monthly_wind(
                variable_time_series,
                data_variables=data_variables,
                longitude=longitude,
                latitude=latitude,
                timestamps=timestamps,
                start_time=start_time,
                end_time=end_time,
                mask_and_scale=mask_and_scale,
                neighbor_lookup=neighbor_lookup,
                tolerance=tolerance,
                in_memory=in_memory,
                variable_name_as_suffix=variable_name_as_suffix,
                verbose=verbose,
            )

    wind_for_tiebreak = (
        PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED not in meteorological_variables
        and PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED in meteorological_time_series
    )
    if wind_for_tiebreak and flat_monthly_wind is None:
        flat_monthly_wind, legacy_num_years = _load_legacy_flat_monthly_wind(
            meteorological_time_series[
                PvgisLegacyMeteorologicalVariable.MEAN_WIND_SPEED
            ],
            data_variables=data_variables,
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            start_time=start_time,
            end_time=end_time,
            mask_and_scale=mask_and_scale,
            neighbor_lookup=neighbor_lookup,
            tolerance=tolerance,
            in_memory=in_memory,
            variable_name_as_suffix=variable_name_as_suffix,
            verbose=verbose,
        )

    if reference_ranked is None:
        raise ValueError("At least one meteorological variable is required.")

    combined_score = combine_pvgis_legacy_finkelstein_schafer_statistics(
        fs_statistics,
        scheme,
    )
    typical_month_indices = select_typical_months_pvgis_legacy(
        combined_score,
        weighting_scheme=scheme,
        flat_monthly_wind=flat_monthly_wind,
        num_years=legacy_num_years,
    )
    source_years = typical_month_source_years(typical_month_indices, reference_ranked)
    logger.info(f"Typical month source years: {source_years.values.tolist()}")

    tmy_statistics: dict[MeteorologicalVariable, dict] = {}
    for meteorological_variable in meteorological_variables:
        output_variable = LEGACY_OUTPUT_VARIABLE[meteorological_variable]
        variable_time_series = meteorological_time_series[meteorological_variable]
        variable_name = (
            data_variables.get(meteorological_variable) if data_variables else None
        )
        location_series = _select_location_series(
            variable_time_series,
            variable=variable_name,
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            start_time=start_time,
            end_time=end_time,
            mask_and_scale=mask_and_scale,
            neighbor_lookup=neighbor_lookup,
            tolerance=tolerance,
            in_memory=in_memory,
            variable_name_as_suffix=variable_name_as_suffix,
            verbose=verbose,
            context=meteorological_variable.value + " series",
        )

        tmy = assemble_typical_meteorological_year(
            location_series,
            typical_month_indices,
            reference_ranked,
            reference_year=reference_year,
            use_source_year_calendar=True,
        )
        if (
            smooth_boundaries
            and output_variable not in LEGACY_IRRADIANCE_OUTPUT_VARIABLES
        ):
            tmy = smooth_month_boundaries(tmy)
        tmy = name_tmy_series(tmy, output_variable.value)

        components = {
            TMY_COLUMN_NAME: tmy,
            TYPICAL_MONTHS_COLUMN_NAME: typical_month_indices,
            SOURCE_YEARS_COLUMN_NAME: source_years,
            COMBINED_SCORE_COLUMN_NAME: combined_score,
            output_variable: location_series,
        }
        tmy_statistics[output_variable] = (
            components
            | finkelstein_schafer_statistics_by_variable[meteorological_variable]
        )

    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    return tmy_statistics
