"""Typical Meteorological Year (TMY) calculation API (ISO 15927-4)."""

from devtools import debug
from pvgis.algorithms.tmy.models import FinkelsteinSchaferStatisticModel
from pvgis.algorithms.tmy.models import (
    FINKELSTEIN_SCHAEFER_METHOD_DEFAULT,
    FinkelsteinSchaferMethod,
)
from pvgis.algorithms.tmy.assemble import (
    assemble_typical_meteorological_year,
    name_tmy_series,
    smooth_month_boundaries,
)
from pvgis.algorithms.tmy.finkelstein_schafer import calculate_daily_univariate_statistics
from pvgis.algorithms.tmy.month_selection import (
    combine_ranked_finkelstein_schafer_statistics,
    calculate_monthly_mean_wind_speed,
    normalize_weighting_scheme,
    select_typical_months,
    typical_month_source_years,
)
from pvgis.log import log_function_call, logger
from xarray import DataArray, Dataset
from datetime import datetime
from pathlib import Path
from pandas import DatetimeIndex, Timestamp
from typing import Mapping, Sequence
from pvgis.api.series.models import MethodForInexactMatches
from pvgis.api.series.select import select_time_series
from pvgis.api.datetime.frequency import require_at_least_daily_timestamps
from pvgis.constants import (
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    NOT_AVAILABLE,
    VERBOSE_LEVEL_DEFAULT,
)
from pvgis.constants import (
    COMBINED_SCORE_COLUMN_NAME,
    SOURCE_YEARS_COLUMN_NAME,
    TMY_COLUMN_NAME,
    TYPICAL_MONTHS_COLUMN_NAME,
)
from pvgis.constants import NEIGHBOR_LOOKUP_DEFAULT
from pvgis.constants import TOLERANCE_DEFAULT
from pvgis.constants import MASK_AND_SCALE_FLAG_DEFAULT
from pvgis.constants import IN_MEMORY_FLAG_DEFAULT
from pvgis.algorithms.tmy.weighting_scheme_model import (
    MeteorologicalVariable,
    TypicalMeteorologicalMonthWeightingScheme,
)
from pvgis.algorithms.tmy.weighting_scheme_model import (
    TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT,
)
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    coerce_pvgis_legacy_weighting_scheme,
    selection_variables_for_pvgis_legacy_scheme,
)
from pvgis.api.tmy.finkelstein_schafer import (
    model_weighted_finkelstein_schafer_statistics,
)
from pvgis.api.tmy.pvgis_legacy.conversion import (
    convert_meteorological_time_series_to_legacy,
)
from pvgis.api.tmy.pvgis_legacy.tmy import calculate_pvgis_legacy_tmy
from pvgis.api.tmy.meteorological_inputs import (
    resolve_meteorological_data_variable,
    resolve_meteorological_time_series,
)


def _select_location_series(
    time_series,
    meteorological_variable: MeteorologicalVariable,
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
        context=f"{meteorological_variable.value} series",
    )
    return location_series


def _wind_speed_daily_means(
    location_series: DataArray | Dataset,
    meteorological_variable: MeteorologicalVariable,
) -> DataArray | None:
    if meteorological_variable != MeteorologicalVariable.MEAN_WIND_SPEED:
        return None
    if isinstance(location_series, Dataset):
        if location_series.data_vars:
            wind_series = location_series[list(location_series.data_vars)[0]]
        else:
            return None
    else:
        wind_series = location_series
    return calculate_daily_univariate_statistics(wind_series)["mean"]


@log_function_call
def calculate_tmy(
    meteorological_variables: Sequence[MeteorologicalVariable],
    time_series: Path | DataArray | Dataset | None = None,
    longitude: float = float(),
    latitude: float = float(),
    timestamps: Timestamp | DatetimeIndex = Timestamp.now(),
    start_time: datetime | None = None,  # Used by a callback function
    periods: int | None = None,  # Used by a callback function
    frequency: str | None = None,  # Used by a callback function
    end_time: datetime | None = None,  # Used by a callback function
    variable_name_as_suffix: bool = True,
    neighbor_lookup: MethodForInexactMatches = NEIGHBOR_LOOKUP_DEFAULT,
    tolerance: float | None = TOLERANCE_DEFAULT,
    mask_and_scale: bool = MASK_AND_SCALE_FLAG_DEFAULT,
    in_memory: bool = IN_MEMORY_FLAG_DEFAULT,
    weighting_scheme: TypicalMeteorologicalMonthWeightingScheme = TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT,
    finkelstein_schafer_method: FinkelsteinSchaferMethod = FINKELSTEIN_SCHAEFER_METHOD_DEFAULT,
    reference_year: int | None = None,
    smooth_boundaries: bool = True,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    variable: str | None = None,
    meteorological_time_series: (
        Mapping[MeteorologicalVariable, Path | DataArray | Dataset] | None
    ) = None,
    data_variables: Mapping[MeteorologicalVariable, str] | None = None,
):
    """Calculate the Typical Meteorological Year (TMY).

    Routes to the legacy PVGIS implementation when
    ``finkelstein_schafer_method`` is ``PVGIS-legacy-sorted``; otherwise uses
    the ISO 15927-4 ECDF method.
    """
    if finkelstein_schafer_method == FinkelsteinSchaferMethod.PVGIS_LEGACY_SORTED:
        legacy_scheme = coerce_pvgis_legacy_weighting_scheme(weighting_scheme)
        legacy_variables = selection_variables_for_pvgis_legacy_scheme(legacy_scheme)
        if meteorological_time_series is None:
            raise ValueError(
                "PVGIS legacy TMY requires per-variable meteorological time series."
            )
        legacy_time_series, legacy_data_variables = (
            convert_meteorological_time_series_to_legacy(
                meteorological_time_series,
                data_variables,
            )
        )
        return calculate_pvgis_legacy_tmy(
            meteorological_variables=legacy_variables,
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            start_time=start_time,
            end_time=end_time,
            variable_name_as_suffix=variable_name_as_suffix,
            neighbor_lookup=neighbor_lookup,
            tolerance=tolerance,
            mask_and_scale=mask_and_scale,
            in_memory=in_memory,
            weighting_scheme=legacy_scheme,
            reference_year=reference_year,
            smooth_boundaries=smooth_boundaries,
            verbose=verbose,
            variable=variable,
            meteorological_time_series=legacy_time_series,
            data_variables=legacy_data_variables,
        )

    return _calculate_iso_tmy(
        meteorological_variables=meteorological_variables,
        time_series=time_series,
        longitude=longitude,
        latitude=latitude,
        timestamps=timestamps,
        start_time=start_time,
        periods=periods,
        frequency=frequency,
        end_time=end_time,
        variable_name_as_suffix=variable_name_as_suffix,
        neighbor_lookup=neighbor_lookup,
        tolerance=tolerance,
        mask_and_scale=mask_and_scale,
        in_memory=in_memory,
        weighting_scheme=weighting_scheme,
        reference_year=reference_year,
        smooth_boundaries=smooth_boundaries,
        verbose=verbose,
        variable=variable,
        meteorological_time_series=meteorological_time_series,
        data_variables=data_variables,
    )


@log_function_call
def _calculate_iso_tmy(
    meteorological_variables: Sequence[MeteorologicalVariable],
    time_series: Path | DataArray | Dataset | None = None,
    longitude: float = float(),
    latitude: float = float(),
    timestamps: Timestamp | DatetimeIndex = Timestamp.now(),
    start_time: datetime | None = None,
    periods: int | None = None,
    frequency: str | None = None,
    end_time: datetime | None = None,
    variable_name_as_suffix: bool = True,
    neighbor_lookup: MethodForInexactMatches = NEIGHBOR_LOOKUP_DEFAULT,
    tolerance: float | None = TOLERANCE_DEFAULT,
    mask_and_scale: bool = MASK_AND_SCALE_FLAG_DEFAULT,
    in_memory: bool = IN_MEMORY_FLAG_DEFAULT,
    weighting_scheme: TypicalMeteorologicalMonthWeightingScheme = TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT,
    reference_year: int | None = None,
    smooth_boundaries: bool = True,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    variable: str | None = None,
    meteorological_time_series: (
        Mapping[MeteorologicalVariable, Path | DataArray | Dataset] | None
    ) = None,
    data_variables: Mapping[MeteorologicalVariable, str] | None = None,
):
    """Calculate TMY using the ISO 15927-4 ECDF Finkelstein-Schafer method."""
    scheme = normalize_weighting_scheme(weighting_scheme)
    logger.info(
        f"TMY weighting scheme: {scheme.value}; variables: "
        f"{[variable.value for variable in meteorological_variables]}"
    )
    ranked_statistics: dict[MeteorologicalVariable, DataArray] = {}
    weighted_statistics: dict[MeteorologicalVariable, DataArray] = {}
    finkelstein_schafer_statistics_by_variable: dict[MeteorologicalVariable, dict] = {}
    reference_ranked: DataArray | None = None
    yearly_monthly_wind = None
    long_term_monthly_wind = None
    wind_requested = MeteorologicalVariable.MEAN_WIND_SPEED in meteorological_variables
    wind_for_tiebreak = (
        meteorological_time_series is not None
        and MeteorologicalVariable.MEAN_WIND_SPEED in meteorological_time_series
        and not wind_requested
    )

    for meteorological_variable in meteorological_variables:
        logger.debug(f"Calculating FS statistics for {meteorological_variable.value}")
        variable_time_series = resolve_meteorological_time_series(
            meteorological_variable,
            time_series=time_series,
            meteorological_time_series=meteorological_time_series,
        )
        variable_name = resolve_meteorological_data_variable(
            meteorological_variable,
            variable=variable,
            data_variables=data_variables,
        )
        if isinstance(variable_time_series, DataArray | Dataset):
            require_at_least_daily_timestamps(
                DatetimeIndex(variable_time_series.get_index("time")),
                context=f"{meteorological_variable.value} series",
            )
        finkelstein_schafer_statistics = model_weighted_finkelstein_schafer_statistics(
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
            variable_name_as_suffix=variable_name_as_suffix,
            variable=variable_name,
            verbose=verbose,
        )
        ranked_finkelstein_schafer_statistic = finkelstein_schafer_statistics.get(
            FinkelsteinSchaferStatisticModel.ranked, NOT_AVAILABLE
        )
        ranked_statistics[meteorological_variable] = (
            ranked_finkelstein_schafer_statistic
        )
        weighted_statistics[meteorological_variable] = (
            finkelstein_schafer_statistics.get(
                FinkelsteinSchaferStatisticModel.weighted, NOT_AVAILABLE
            )
        )
        finkelstein_schafer_statistics_by_variable[meteorological_variable] = (
            finkelstein_schafer_statistics
        )
        reference_ranked = ranked_finkelstein_schafer_statistic

        if meteorological_variable == MeteorologicalVariable.MEAN_WIND_SPEED:
            location_series = _select_location_series(
                variable_time_series,
                meteorological_variable,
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
            )
            daily_wind_means = _wind_speed_daily_means(
                location_series,
                meteorological_variable,
            )
            if daily_wind_means is not None:
                yearly_monthly_wind, long_term_monthly_wind = (
                    calculate_monthly_mean_wind_speed(daily_wind_means)
                )

    if wind_for_tiebreak and yearly_monthly_wind is None:
        wind_time_series = meteorological_time_series[
            MeteorologicalVariable.MEAN_WIND_SPEED
        ]
        wind_variable = resolve_meteorological_data_variable(
            MeteorologicalVariable.MEAN_WIND_SPEED,
            variable=variable,
            data_variables=data_variables,
        )
        location_series = _select_location_series(
            wind_time_series,
            MeteorologicalVariable.MEAN_WIND_SPEED,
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
        daily_wind_means = _wind_speed_daily_means(
            location_series,
            MeteorologicalVariable.MEAN_WIND_SPEED,
        )
        if daily_wind_means is not None:
            yearly_monthly_wind, long_term_monthly_wind = (
                calculate_monthly_mean_wind_speed(daily_wind_means)
            )

    if reference_ranked is None:
        raise ValueError("At least one meteorological variable is required.")

    combined_score = combine_ranked_finkelstein_schafer_statistics(
        ranked_statistics,
        scheme,
        weighted_statistics=weighted_statistics,
    )
    typical_month_indices = select_typical_months(
        combined_score,
        weighting_scheme=scheme,
        yearly_monthly_wind=yearly_monthly_wind,
        long_term_monthly_wind=long_term_monthly_wind,
    )
    logger.debug(f"Combined score dimensions: {dict(combined_score.sizes)}")
    logger.debug(
        f"Typical month source indices: {typical_month_indices.values.tolist()}"
    )
    source_years = typical_month_source_years(typical_month_indices, reference_ranked)
    logger.info(f"Typical month source years: {source_years.values.tolist()}")

    tmy_statistics = {}
    for meteorological_variable in meteorological_variables:
        variable_time_series = resolve_meteorological_time_series(
            meteorological_variable,
            time_series=time_series,
            meteorological_time_series=meteorological_time_series,
        )
        variable_name = resolve_meteorological_data_variable(
            meteorological_variable,
            variable=variable,
            data_variables=data_variables,
        )
        location_series = _select_location_series(
            variable_time_series,
            meteorological_variable,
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
        )

        tmy = assemble_typical_meteorological_year(
            location_series,
            typical_month_indices,
            reference_ranked,
            reference_year=reference_year,
            use_source_year_calendar=True,
        )
        if smooth_boundaries:
            tmy = smooth_month_boundaries(tmy)
        tmy = name_tmy_series(tmy, meteorological_variable.value)

        components_container = {
            "metadata": lambda: {},
            "tmy_results": lambda: {
                TMY_COLUMN_NAME: tmy,
                TYPICAL_MONTHS_COLUMN_NAME: typical_month_indices,
                SOURCE_YEARS_COLUMN_NAME: source_years,
                COMBINED_SCORE_COLUMN_NAME: combined_score,
            },
            "input_data": lambda: {
                meteorological_variable: location_series,
            },
        }
        components: dict = {}
        for _, component in components_container.items():
            components.update(component())

        tmy_statistics[meteorological_variable] = (
            components
            | finkelstein_schafer_statistics_by_variable[meteorological_variable]
        )

    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    return tmy_statistics
