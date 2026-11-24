from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import polars
from xarray import DataArray

from pvgis import Latitude, Longitude
from pvgis.algorithms.tmy.assemble import assemble_typical_meteorological_year
from pvgis.algorithms.tmy.models import FinkelsteinSchaferStatisticModel
from pvgis.algorithms.tmy.pvgis_legacy.weighting_scheme_model import (
    PvgisLegacyMeteorologicalVariable,
)
from pvgis.algorithms.tmy.weighting_scheme_model import MeteorologicalVariable
from pvgis.api.datetime.frequency import require_hourly_timestamps
from pvgis.api.datetime.timezone import ZONEINFO_UTC
from pvgis.api.irradiance.direct.horizontal_to_normal import (
    calculate_direct_horizontal_from_normal_irradiance,
    calculate_direct_normal_from_horizontal_irradiance,
)
from pvgis.api.irradiance.direct.normal_from_horizontal import (
    calculate_direct_normal_from_horizontal_irradiance_series,
)
from pvgis.api.position.altitude import model_solar_altitude_series
from pvgis.api.series.select import select_time_series
from pandas import DatetimeIndex
from pvgis.api.tmy.pvgis_legacy.conversion import STANDARD_TO_LEGACY_VARIABLE
from pvgis.api.tmy.clear_sky import (
    clear_sky_direct_horizontal_irradiance,
    clear_sky_global_horizontal_irradiance,
)
from pvgis.api.tmy.meteorology import (
    calculate_dew_point_temperature_from_relative_humidity,
    calculate_surface_pressure_from_elevation,
    calculate_surface_thermal_radiation_downwards_from_meteorology,
)
from pvgis.api.tmy.time_offset import (
    DEFAULT_IRRADIANCE_TIME_OFFSET_HOURS,
    calculate_standard_timezone_offset_from_location,
    resolve_irradiance_time_offset_hours,
)
from pvgis.constants import (
    DIRECT_NORMAL_IRRADIANCE_COLUMN_NAME,
    DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    LOG_LEVEL_DEFAULT,
    RELATIVE_HUMIDITY_COLUMN_NAME,
    SOURCE_YEARS_COLUMN_NAME,
    TEMPERATURE_COLUMN_NAME,
    TMY_COLUMN_NAME,
    TYPICAL_MONTHS_COLUMN_NAME,
    WIND_SPEED_COLUMN_NAME,
)
from pvgis.log import log_function_call

EPW_DATA_FLAGS = "B8B8E8B8?1A1A1A1?0?0?0?0B8B8?0?0?0?0?0?0?0?0"
EPW_UNUSED_FIELDS = "99,99,9999,99999,9,999999999,999,0.999,999,99,999,999,99"
WIND_SPEED_2M_TO_10M = 1.0 / 0.725
DEFAULT_REFERENCE_YEAR = 2005
HOURS_IN_NON_LEAP_YEAR = 8760
MISSING_RADIATION_THRESHOLD = -9000.0
EPW_WIND_DIRECTION_MISSING = 999.0

EPW_CALENDAR_MONTH_COLUMN_NAME = "month"
EPW_CALENDAR_DAY_COLUMN_NAME = "day"
EPW_CALENDAR_HOUR_COLUMN_NAME = "hour"
EPW_SOURCE_YEAR_COLUMN_NAME = "year"
DEW_POINT_TEMPERATURE_COLUMN_NAME = "dew_point_temperature"
SURFACE_PRESSURE_COLUMN_NAME = "surface_pressure"
SURFACE_THERMAL_RADIATION_DOWNWARDS_COLUMN_NAME = "surface_thermal_radiation_downwards"
EPW_WIND_DIRECTION_COLUMN_NAME = "wind_direction"


@lru_cache(maxsize=8)
def calculate_epw_calendar(reference_year: int) -> polars.DataFrame:
    """Return month, day, and EPW hour columns for a non-leap reference year."""
    timestamps = pd.date_range(
        f"{reference_year}-01-01",
        periods=HOURS_IN_NON_LEAP_YEAR,
        freq="h",
    )
    return polars.DataFrame(
        {
            EPW_CALENDAR_MONTH_COLUMN_NAME: timestamps.month.astype(int),
            EPW_CALENDAR_DAY_COLUMN_NAME: timestamps.day.astype(int),
            EPW_CALENDAR_HOUR_COLUMN_NAME: (timestamps.hour + 1).astype(int),
        }
    )


def calculate_date_from_hour_tmy(
    hour_index: int,
    *,
    start_year: int,
    use_epw_hour: bool,
) -> tuple[int, int, int, int]:
    """Convert a sequential TMY hour index to calendar components.

    Port of ``dateFromHourTMY`` from legacy ``tmy_hourly``.
    """
    index = hour_index - (1 if use_epw_hour else 0)
    calendar = calculate_epw_calendar(start_year)
    if index < 0 or index >= len(calendar):
        raise IndexError(f"Hour index {hour_index} is outside the TMY calendar.")
    row = calendar.row(index, named=True)
    return (
        start_year,
        row[EPW_CALENDAR_MONTH_COLUMN_NAME],
        row[EPW_CALENDAR_DAY_COLUMN_NAME],
        row[EPW_CALENDAR_HOUR_COLUMN_NAME],
    )


def model_epw_irradiance_from_horizontal_beam_and_diffuse(
    *,
    horizontal_beam_irradiance: np.ndarray,
    diffuse_horizontal_irradiance: np.ndarray,
    solar_altitude_radians: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Derive EPW irradiance from horizontal beam and diffuse horizontal inputs."""
    horizontal_beam = np.maximum(
        np.asarray(horizontal_beam_irradiance, dtype=float), 0.0
    )
    diffuse_horizontal = np.maximum(
        np.asarray(diffuse_horizontal_irradiance, dtype=float),
        0.0,
    )
    global_horizontal_irradiance = horizontal_beam + diffuse_horizontal
    direct_normal_irradiance = calculate_direct_normal_from_horizontal_irradiance(
        horizontal_beam,
        solar_altitude_radians,
        clip_to_physically_possible_limits=True,
    )
    return (
        global_horizontal_irradiance,
        direct_normal_irradiance,
        diffuse_horizontal,
    )


def model_epw_irradiance_from_direct_normal_components(
    *,
    global_horizontal_irradiance: np.ndarray | None,
    direct_normal_irradiance: np.ndarray | None,
    diffuse_horizontal_irradiance: np.ndarray | None,
    solar_altitude_radians: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Derive or validate EPW irradiance from direct-normal component inputs."""
    global_horizontal = (
        None
        if global_horizontal_irradiance is None
        else np.asarray(global_horizontal_irradiance, dtype=float)
    )
    direct_normal = (
        None
        if direct_normal_irradiance is None
        else np.asarray(direct_normal_irradiance, dtype=float)
    )
    diffuse_horizontal = (
        None
        if diffuse_horizontal_irradiance is None
        else np.asarray(diffuse_horizontal_irradiance, dtype=float)
    )
    if (
        diffuse_horizontal is None
        and global_horizontal is not None
        and direct_normal is not None
    ):
        horizontal_beam = calculate_direct_horizontal_from_normal_irradiance(
            direct_normal,
            solar_altitude_radians,
        )
        diffuse_horizontal = np.maximum(global_horizontal - horizontal_beam, 0.0)
    if (
        global_horizontal is None
        and direct_normal is not None
        and diffuse_horizontal is not None
    ):
        horizontal_beam = calculate_direct_horizontal_from_normal_irradiance(
            direct_normal,
            solar_altitude_radians,
        )
        global_horizontal = horizontal_beam + diffuse_horizontal
    if global_horizontal is None or direct_normal is None or diffuse_horizontal is None:
        raise ValueError(
            "EPW export requires global horizontal, direct normal, and diffuse "
            "horizontal irradiance, or enough inputs to derive them."
        )
    return (
        np.maximum(global_horizontal, 0.0),
        np.maximum(direct_normal, 0.0),
        np.maximum(diffuse_horizontal, 0.0),
    )


@dataclass(frozen=True)
class _EpwAssemblyContext:
    statistics_by_variable: dict[MeteorologicalVariable, dict]
    typical_months: DataArray
    reference_ranked: DataArray
    source_years: DataArray
    input_hourly_series: dict[MeteorologicalVariable, DataArray] | None
    reference_year: int
    use_source_year_calendar: bool

    @classmethod
    def from_statistics(
        cls,
        statistics_by_variable: dict[MeteorologicalVariable, dict],
        *,
        input_hourly_series: dict[MeteorologicalVariable, DataArray] | None,
        reference_year: int,
        use_source_year_calendar: bool,
    ) -> _EpwAssemblyContext:
        reference_statistics = next(iter(statistics_by_variable.values()))
        return cls(
            statistics_by_variable=statistics_by_variable,
            typical_months=reference_statistics[TYPICAL_MONTHS_COLUMN_NAME],
            reference_ranked=reference_statistics[
                FinkelsteinSchaferStatisticModel.finkelsteinschafer.value
            ],
            source_years=reference_statistics[SOURCE_YEARS_COLUMN_NAME],
            input_hourly_series=input_hourly_series,
            reference_year=reference_year,
            use_source_year_calendar=use_source_year_calendar,
        )

    def series(self, variable: MeteorologicalVariable) -> DataArray | None:
        statistics = self.statistics_by_variable.get(variable)
        if statistics is not None and statistics.get(TMY_COLUMN_NAME) is not None:
            return statistics[TMY_COLUMN_NAME]
        if self.input_hourly_series is None or variable not in self.input_hourly_series:
            return None
        return assemble_typical_meteorological_year(
            self.input_hourly_series[variable],
            self.typical_months,
            self.reference_ranked,
            reference_year=self.reference_year,
            use_source_year_calendar=self.use_source_year_calendar,
        )

    def values(
        self, variable: MeteorologicalVariable, num_hours: int
    ) -> np.ndarray | None:
        series = self.series(variable)
        if series is None:
            return None
        values = np.asarray(series.values, dtype=float).reshape(-1)
        if len(values) != num_hours:
            raise ValueError(
                f"Expected {num_hours} hourly values for {variable.value}, got {len(values)}."
            )
        return values

    def values_or_simulated(
        self,
        variable: MeteorologicalVariable,
        num_hours: int,
        *,
        simulate,
    ) -> np.ndarray:
        values = self.values(variable, num_hours)
        return simulate() if values is None else values

    def source_year_by_month(self) -> dict[int, int]:
        return {
            int(month): int(self.source_years.sel(month=month).values)
            for month in self.source_years.month.values
        }


def _format_epw_header(
    *,
    latitude: float,
    longitude: float,
    elevation: float,
    timezone_offset: float,
    irradiance_time_offset: float,
    source_years_by_month: list[tuple[int, int]],
) -> list[str]:
    month_year_comment = ",".join(
        f"{month}:{year}" for month, year in source_years_by_month
    )
    return [
        (
            "LOCATION,PVGIS-TMY,Unknown,Unknown,PVGIS Typical Meteorological Year,"
            f"000000,{latitude:.6f},{longitude:.6f},{timezone_offset:.1f},{elevation:.1f}"
        ),
        "DESIGN CONDITIONS,0",
        "TYPICAL/EXTREME PERIODS,0",
        "GROUND TEMPERATURES,0",
        "HOLIDAYS/DAYLIGHT SAVING,No,0,0,0",
        f"COMMENTS 1,{month_year_comment}",
        f"COMMENTS 2,Irradiance Time Offset (h):{irradiance_time_offset:.4f}",
        "DATA PERIODS,1,1,Data,Sunday, 1/ 1,12/31",
    ]


def _add_source_years_to_calendar(
    calendar: polars.DataFrame,
    source_year_by_month: dict[int, int],
) -> polars.DataFrame:
    source_years = polars.DataFrame(
        {
            EPW_CALENDAR_MONTH_COLUMN_NAME: list(source_year_by_month.keys()),
            EPW_SOURCE_YEAR_COLUMN_NAME: list(source_year_by_month.values()),
        }
    )
    return calendar.join(source_years, on=EPW_CALENDAR_MONTH_COLUMN_NAME, how="left")


def _epw_wind_direction(values: np.ndarray | None) -> np.ndarray:
    """Return wind direction in degrees, with 999 where it is missing."""
    if values is None:
        return np.full(HOURS_IN_NON_LEAP_YEAR, EPW_WIND_DIRECTION_MISSING)
    direction = np.asarray(values, dtype=float).reshape(-1)
    missing = ~np.isfinite(direction) | (direction >= EPW_WIND_DIRECTION_MISSING)
    rounded = np.mod(np.rint(direction), 360.0)
    return np.where(missing, EPW_WIND_DIRECTION_MISSING, rounded)


def _timestamps_at_irradiance_time(
    timestamps: pd.DatetimeIndex,
    irradiance_time_offset: float,
) -> pd.DatetimeIndex:
    """Move timestamps to the satellite observation time.

    ``tmy_hourly`` adds the image time offset to solar time inside
    ``joules_onetime`` before it turns the horizontal beam into direct normal
    irradiance. Longitude and the equation of time are already part of the
    solar-position model, so only this offset is applied here.
    """
    if not irradiance_time_offset:
        return timestamps
    return timestamps + pd.to_timedelta(float(irradiance_time_offset), unit="h")


def assemble_epw_hourly_data_frame(
    context: _EpwAssemblyContext,
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    reference_year: int,
    legacy_beam_is_horizontal: bool,
    irradiance_time_offset: float = 0.0,
) -> polars.DataFrame:
    """Assemble hourly EPW meteorological data in a Polars DataFrame."""
    dry_bulb_temperature = context.values(
        MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE,
        HOURS_IN_NON_LEAP_YEAR,
    )
    if dry_bulb_temperature is None:
        raise ValueError("EPW export requires a TMY dry-bulb temperature series.")

    relative_humidity = context.values(
        MeteorologicalVariable.MEAN_RELATIVE_HUMIDITY,
        HOURS_IN_NON_LEAP_YEAR,
    )
    if relative_humidity is None:
        raise ValueError("EPW export requires relative humidity.")

    direct_normal_irradiance = context.values(
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE,
        HOURS_IN_NON_LEAP_YEAR,
    )
    horizontal_beam = context.values(
        MeteorologicalVariable.DIRECT_HORIZONTAL_IRRADIANCE,
        HOURS_IN_NON_LEAP_YEAR,
    )
    if legacy_beam_is_horizontal and horizontal_beam is not None:
        direct_normal_irradiance = horizontal_beam
    global_horizontal_irradiance = context.values(
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE,
        HOURS_IN_NON_LEAP_YEAR,
    )
    diffuse_horizontal_irradiance_input = context.values(
        MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE,
        HOURS_IN_NON_LEAP_YEAR,
    )
    if global_horizontal_irradiance is None and (
        direct_normal_irradiance is None or diffuse_horizontal_irradiance_input is None
    ):
        raise ValueError(
            "EPW export requires global horizontal irradiance or both direct normal "
            "and diffuse horizontal irradiance."
        )

    dew_point_temperature = context.values_or_simulated(
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE,
        HOURS_IN_NON_LEAP_YEAR,
        simulate=lambda: calculate_dew_point_temperature_from_relative_humidity(
            dry_bulb_temperature,
            relative_humidity,
        ),
    )
    surface_thermal_radiation_downwards = context.values_or_simulated(
        MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS,
        HOURS_IN_NON_LEAP_YEAR,
        simulate=lambda: calculate_surface_thermal_radiation_downwards_from_meteorology(
            dry_bulb_temperature,
            dew_point_temperature,
        ),
    )
    surface_pressure = context.values_or_simulated(
        MeteorologicalVariable.SURFACE_PRESSURE,
        HOURS_IN_NON_LEAP_YEAR,
        simulate=lambda: np.full(
            HOURS_IN_NON_LEAP_YEAR,
            calculate_surface_pressure_from_elevation(elevation),
            dtype=float,
        ),
    )

    timestamps = pd.DatetimeIndex(
        context.series(MeteorologicalVariable.MEAN_DRY_BULB_TEMPERATURE).get_index(
            "time"
        )
    )
    # LOCATION carries the local standard-time zone. Solar altitude uses the
    # series timestamps in UTC, shifted by the satellite image time offset.
    solar_altitude_radians = model_solar_altitude_series(
        longitude=Longitude(value=longitude, unit="degrees"),
        latitude=Latitude(value=latitude, unit="degrees"),
        timestamps=_timestamps_at_irradiance_time(
            timestamps, irradiance_time_offset
        ),
        timezone=ZONEINFO_UTC,
    ).value.reshape(-1)

    missing_radiation = np.zeros(HOURS_IN_NON_LEAP_YEAR, dtype=bool)
    if direct_normal_irradiance is not None:
        missing_radiation |= direct_normal_irradiance < MISSING_RADIATION_THRESHOLD
    if diffuse_horizontal_irradiance_input is not None:
        missing_radiation |= (
            diffuse_horizontal_irradiance_input < MISSING_RADIATION_THRESHOLD
        )

    diffuse_horizontal_irradiance = diffuse_horizontal_irradiance_input
    if legacy_beam_is_horizontal:
        if (
            diffuse_horizontal_irradiance is None
            and global_horizontal_irradiance is not None
            and direct_normal_irradiance is not None
        ):
            diffuse_horizontal_irradiance = np.maximum(
                global_horizontal_irradiance - direct_normal_irradiance,
                0.0,
            )
        if direct_normal_irradiance is None or diffuse_horizontal_irradiance is None:
            raise ValueError(
                "EPW export requires direct normal and diffuse horizontal irradiance, "
                "or global horizontal irradiance to derive diffuse horizontal irradiance."
            )
        (
            global_horizontal_irradiance,
            direct_normal_irradiance,
            diffuse_horizontal_irradiance,
        ) = model_epw_irradiance_from_horizontal_beam_and_diffuse(
            horizontal_beam_irradiance=direct_normal_irradiance,
            diffuse_horizontal_irradiance=diffuse_horizontal_irradiance,
            solar_altitude_radians=solar_altitude_radians,
        )
    else:
        (
            global_horizontal_irradiance,
            direct_normal_irradiance,
            diffuse_horizontal_irradiance,
        ) = model_epw_irradiance_from_direct_normal_components(
            global_horizontal_irradiance=global_horizontal_irradiance,
            direct_normal_irradiance=direct_normal_irradiance,
            diffuse_horizontal_irradiance=diffuse_horizontal_irradiance,
            solar_altitude_radians=solar_altitude_radians,
        )

    global_horizontal_irradiance = np.where(
        missing_radiation,
        0.0,
        global_horizontal_irradiance,
    )
    direct_normal_irradiance = np.where(
        missing_radiation,
        0.0,
        direct_normal_irradiance,
    )
    diffuse_horizontal_irradiance = np.where(
        missing_radiation,
        0.0,
        diffuse_horizontal_irradiance,
    )

    wind_speed = context.values(
        MeteorologicalVariable.MEAN_WIND_SPEED,
        HOURS_IN_NON_LEAP_YEAR,
    )
    if wind_speed is None:
        wind_speed = np.zeros(HOURS_IN_NON_LEAP_YEAR, dtype=float)
    wind_speed = np.maximum(wind_speed, 0.0) * WIND_SPEED_2M_TO_10M
    wind_direction = _epw_wind_direction(
        context.values(
            MeteorologicalVariable.WIND_DIRECTION,
            HOURS_IN_NON_LEAP_YEAR,
        )
    )

    hourly_data = polars.DataFrame(
        {
            TEMPERATURE_COLUMN_NAME: dry_bulb_temperature,
            DEW_POINT_TEMPERATURE_COLUMN_NAME: dew_point_temperature,
            RELATIVE_HUMIDITY_COLUMN_NAME: relative_humidity,
            SURFACE_PRESSURE_COLUMN_NAME: surface_pressure,
            SURFACE_THERMAL_RADIATION_DOWNWARDS_COLUMN_NAME: (
                surface_thermal_radiation_downwards
            ),
            GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME: global_horizontal_irradiance,
            DIRECT_NORMAL_IRRADIANCE_COLUMN_NAME: direct_normal_irradiance,
            DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME: diffuse_horizontal_irradiance,
            WIND_SPEED_COLUMN_NAME: wind_speed,
            EPW_WIND_DIRECTION_COLUMN_NAME: wind_direction,
        }
    )
    calendar = _add_source_years_to_calendar(
        calculate_epw_calendar(reference_year),
        context.source_year_by_month(),
    )
    return calendar.hstack(hourly_data)


def format_epw_data_rows(hourly_data: polars.DataFrame) -> list[str]:
    """Format hourly EPW data rows from a Polars DataFrame."""
    return (
        hourly_data.select(
            polars.format(
                (
                    "{},{},{},{},0,"
                    f"{EPW_DATA_FLAGS},"
                    "{},{},{},{},9999,9999,{},"
                    "{},{},{},"
                    "999999,999999,999999,9999,{},{},"
                    f"{EPW_UNUSED_FIELDS}"
                ),
                polars.col(EPW_SOURCE_YEAR_COLUMN_NAME),
                polars.col(EPW_CALENDAR_MONTH_COLUMN_NAME),
                polars.col(EPW_CALENDAR_DAY_COLUMN_NAME),
                polars.col(EPW_CALENDAR_HOUR_COLUMN_NAME),
                polars.col(TEMPERATURE_COLUMN_NAME).round(2),
                polars.col(DEW_POINT_TEMPERATURE_COLUMN_NAME).round(2),
                polars.col(RELATIVE_HUMIDITY_COLUMN_NAME).round(2),
                polars.col(SURFACE_PRESSURE_COLUMN_NAME).round(2),
                polars.col(SURFACE_THERMAL_RADIATION_DOWNWARDS_COLUMN_NAME).round(2),
                polars.col(GLOBAL_HORIZONTAL_IRRADIANCE_COLUMN_NAME).round(2),
                polars.col(DIRECT_NORMAL_IRRADIANCE_COLUMN_NAME).round(2),
                polars.col(DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME).round(2),
                polars.col(EPW_WIND_DIRECTION_COLUMN_NAME).round(0).cast(polars.Int64),
                polars.col(WIND_SPEED_COLUMN_NAME).round(1),
            ).alias("line")
        )
        .to_series()
        .to_list()
    )


def _reference_timestamps_from_epw_inputs(
    resolved: dict[MeteorologicalVariable, DataArray],
) -> DatetimeIndex | None:
    for series in resolved.values():
        return DatetimeIndex(series.get_index("time"))
    return None


def _supplement_clear_sky_irradiance_for_epw(
    resolved: dict[MeteorologicalVariable, DataArray],
    *,
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps: DatetimeIndex | None,
    log: int,
    legacy_beam_is_horizontal: bool,
) -> None:
    """Fill missing irradiance inputs for EPW from the PVGIS clear-sky model."""
    reference_timestamps = _reference_timestamps_from_epw_inputs(resolved)
    if reference_timestamps is None:
        if timestamps is None or len(timestamps) == 0:
            return
        reference_timestamps = DatetimeIndex(timestamps)

    ghi_variable = MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE
    beam_variable = MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE
    diffuse_variable = MeteorologicalVariable.DIFFUSE_HORIZONTAL_IRRADIANCE

    if ghi_variable not in resolved:
        resolved[ghi_variable] = DataArray(
            clear_sky_global_horizontal_irradiance(
                longitude=longitude,
                latitude=latitude,
                elevation=elevation,
                timestamps=reference_timestamps,
                log=log,
            ),
            coords={"time": reference_timestamps},
            dims="time",
            name=ghi_variable.value,
        )

    global_horizontal = np.asarray(resolved[ghi_variable].values, dtype=float)

    if legacy_beam_is_horizontal:
        if beam_variable not in resolved:
            resolved[beam_variable] = DataArray(
                clear_sky_direct_horizontal_irradiance(
                    longitude=longitude,
                    latitude=latitude,
                    elevation=elevation,
                    timestamps=reference_timestamps,
                    log=log,
                ),
                coords={"time": reference_timestamps},
                dims="time",
                name=beam_variable.value,
            )
        if diffuse_variable not in resolved:
            horizontal_beam = np.asarray(resolved[beam_variable].values, dtype=float)
            resolved[diffuse_variable] = DataArray(
                np.maximum(global_horizontal - horizontal_beam, 0.0),
                coords={"time": reference_timestamps},
                dims="time",
                name=diffuse_variable.value,
            )
        return

    if beam_variable not in resolved or diffuse_variable not in resolved:
        horizontal_beam = clear_sky_direct_horizontal_irradiance(
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            timestamps=reference_timestamps,
            log=log,
        )
        if beam_variable not in resolved:
            direct_normal = calculate_direct_normal_from_horizontal_irradiance_series(
                direct_horizontal_irradiance=horizontal_beam,
                longitude=longitude,
                latitude=latitude,
                timestamps=reference_timestamps,
                verbose=0,
                log=log,
            ).value
            resolved[beam_variable] = DataArray(
                np.asarray(direct_normal, dtype=float).reshape(-1),
                coords={"time": reference_timestamps},
                dims="time",
                name=beam_variable.value,
            )
        if diffuse_variable not in resolved:
            resolved[diffuse_variable] = DataArray(
                np.maximum(global_horizontal - horizontal_beam, 0.0),
                coords={"time": reference_timestamps},
                dims="time",
                name=diffuse_variable.value,
            )


def assemble_epw_input_hourly_series(
    *,
    meteorological_time_series: dict,
    global_horizontal_irradiance_series: Path | None,
    direct_horizontal_irradiance_series: Path | None,
    dew_point_temperature_series: Path | None = None,
    surface_thermal_radiation_series: Path | None = None,
    surface_pressure_series: Path | None = None,
    longitude: float,
    latitude: float,
    elevation: float,
    timestamps,
    start_time,
    end_time,
    neighbor_lookup,
    tolerance: float | None,
    mask_and_scale: bool,
    in_memory: bool,
    verbose: int,
    log: int = LOG_LEVEL_DEFAULT,
    legacy_beam_is_horizontal: bool = True,
) -> dict[MeteorologicalVariable, DataArray]:
    """Load hourly inputs required for EPW export beyond the TMY weighting scheme."""
    legacy_to_standard = {
        legacy_variable: standard_variable
        for standard_variable, legacy_variable in STANDARD_TO_LEGACY_VARIABLE.items()
    }

    def load_series(source: Path | DataArray) -> DataArray:
        if isinstance(source, DataArray):
            return source
        return select_time_series(
            time_series=source,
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

    resolved: dict[MeteorologicalVariable, DataArray] = {}
    for variable, series in meteorological_time_series.items():
        standard_variable = (
            legacy_to_standard.get(variable, variable)
            if isinstance(variable, PvgisLegacyMeteorologicalVariable)
            else variable
        )
        if isinstance(standard_variable, MeteorologicalVariable) and isinstance(
            series, Path | DataArray
        ):
            resolved[standard_variable] = load_series(series)

    supplemental_paths = {
        MeteorologicalVariable.GLOBAL_HORIZONTAL_IRRADIANCE: (
            global_horizontal_irradiance_series
        ),
        MeteorologicalVariable.DIRECT_NORMAL_IRRADIANCE: direct_horizontal_irradiance_series,
        MeteorologicalVariable.MEAN_DEW_POINT_TEMPERATURE: dew_point_temperature_series,
        MeteorologicalVariable.SURFACE_THERMAL_RADIATION_DOWNWARDS: (
            surface_thermal_radiation_series
        ),
        MeteorologicalVariable.SURFACE_PRESSURE: surface_pressure_series,
    }
    for variable, series_path in supplemental_paths.items():
        if variable not in resolved and series_path is not None:
            resolved[variable] = load_series(series_path)

    _supplement_clear_sky_irradiance_for_epw(
        resolved,
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        timestamps=DatetimeIndex(timestamps) if timestamps is not None else None,
        log=log,
        legacy_beam_is_horizontal=legacy_beam_is_horizontal,
    )

    return resolved


def _require_hourly_epw_inputs(
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    input_hourly_series: dict[MeteorologicalVariable, DataArray] | None,
) -> None:
    """EPW is an hourly format; reject non-hourly TMY or input series."""
    for statistics in statistics_by_variable.values():
        tmy_series = statistics.get(TMY_COLUMN_NAME)
        if tmy_series is not None:
            require_hourly_timestamps(
                DatetimeIndex(tmy_series.get_index("time")),
                context="EPW export of the assembled TMY",
            )
            break

    if not input_hourly_series:
        return
    for variable, series in input_hourly_series.items():
        require_hourly_timestamps(
            DatetimeIndex(series.get_index("time")),
            context=f"EPW input series for {variable.value}",
        )


@log_function_call
def build_epw_lines(
    *,
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    longitude: float,
    latitude: float,
    elevation: float,
    reference_year: int = DEFAULT_REFERENCE_YEAR,
    timezone_offset: float | None = None,
    irradiance_time_offset: (
        float | Path | DataArray
    ) = DEFAULT_IRRADIANCE_TIME_OFFSET_HOURS,
    legacy_beam_is_horizontal: bool = True,
    input_hourly_series: dict[MeteorologicalVariable, DataArray] | None = None,
    use_source_year_calendar: bool = True,
    solar_time_includes_offset: bool = False,
) -> list[str]:
    """Build EPW header and hourly data lines from TMY results."""
    _require_hourly_epw_inputs(statistics_by_variable, input_hourly_series)

    if timezone_offset is None:
        timezone_offset = calculate_standard_timezone_offset_from_location(
            longitude=longitude,
            latitude=latitude,
            reference_year=reference_year,
        )

    resolved_irradiance_time_offset = resolve_irradiance_time_offset_hours(
        irradiance_time_offset,
        longitude=longitude,
        latitude=latitude,
    )

    context = _EpwAssemblyContext.from_statistics(
        statistics_by_variable,
        input_hourly_series=input_hourly_series,
        reference_year=reference_year,
        use_source_year_calendar=use_source_year_calendar,
    )
    hourly_data = assemble_epw_hourly_data_frame(
        context,
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        reference_year=reference_year,
        legacy_beam_is_horizontal=legacy_beam_is_horizontal,
        irradiance_time_offset=(
            0.0 if solar_time_includes_offset else resolved_irradiance_time_offset
        ),
    )
    month_to_source_year = context.source_year_by_month()
    header = _format_epw_header(
        latitude=latitude,
        longitude=longitude,
        elevation=elevation,
        timezone_offset=timezone_offset,
        irradiance_time_offset=resolved_irradiance_time_offset,
        source_years_by_month=[
            (month, month_to_source_year[month])
            for month in sorted(month_to_source_year)
        ],
    )
    return header + format_epw_data_rows(hourly_data)


@log_function_call
def write_tmy_epw(
    path: Path,
    *,
    statistics_by_variable: dict[MeteorologicalVariable, dict],
    longitude: float,
    latitude: float,
    elevation: float,
    reference_year: int = DEFAULT_REFERENCE_YEAR,
    timezone_offset: float | None = None,
    irradiance_time_offset: (
        float | Path | DataArray
    ) = DEFAULT_IRRADIANCE_TIME_OFFSET_HOURS,
    legacy_beam_is_horizontal: bool = True,
    input_hourly_series: dict[MeteorologicalVariable, DataArray] | None = None,
    use_source_year_calendar: bool = True,
    solar_time_includes_offset: bool = False,
) -> Path:
    """Write a PVGIS-style EPW file for the assembled TMY."""
    lines = build_epw_lines(
        statistics_by_variable=statistics_by_variable,
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        reference_year=reference_year,
        timezone_offset=timezone_offset,
        irradiance_time_offset=irradiance_time_offset,
        legacy_beam_is_horizontal=legacy_beam_is_horizontal,
        input_hourly_series=input_hourly_series,
        use_source_year_calendar=use_source_year_calendar,
        solar_time_includes_offset=solar_time_includes_offset,
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
