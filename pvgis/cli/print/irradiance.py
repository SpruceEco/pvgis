from pvgis.log import logger
from numpy import nansum, nanmean, ndarray, full
from rich.box import SIMPLE_HEAD
from xarray import DataArray
from pandas import DatetimeIndex, Timestamp, to_datetime
from zoneinfo import ZoneInfo
from pvgis.cli.print.caption import format_timezone_caption
from rich.cells import cell_len
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from pvgis.api.utilities.conversions import round_float_values
from pvgis.cli.formatting import (
    format_angle_units_caption,
    format_enum_value,
    format_reference_selection,
    format_shading_states_reference,
    format_sun_horizon_positions_reference,
    get_column_symbols,
    get_display_column_name,
    get_symbolized_column_name,
    get_table_column_header,
    resolve_angle_output_units,
    style_for_shading_state,
)
from pvgis.cli.print.legend import build_legend_table
from pvgis.core.labels import parse_individual_surface_series_key

from pvgis.constants import (
    CONSUMPTION_COLUMN_NAME,
    EFFICIENCY_COLUMN_NAME,
    ENERGY_SURPLUS_COLUMN_NAME,
    ENERGY_DEFICIT_COLUMN_NAME,
    ENERGY_USED_COLUMN_NAME,
    PEAK_POWER_UNIT_NAME,
    PHOTOVOLTAIC_POWER_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    PRODUCED_ENERGY_COLUMN_NAME,
    STATE_OF_CHARGE_COLUMN_NAME,
    REAR_SIDE_EFFICIENCY_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_FACTOR_COLUMN_NAME,
    REFLECTIVITY_FACTOR_COLUMN_NAME,
    SPECTRAL_EFFECT_COLUMN_NAME,
    SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME,
    SPECTRAL_FACTOR_COLUMN_NAME,
    SUN_HORIZON_POSITIONS_NAME,
    SUN_HORIZON_POSITION_COLUMN_NAME,
    SYMBOL_LOSS,
    ANGLE_UNITS_COLUMN_NAME,
    AZIMUTH_ORIGIN_COLUMN_NAME,
    ECCENTRICITY_CORRECTION_FACTOR_COLUMN_NAME,
    EFFECTIVE_GLOBAL_IRRADIANCE_COLUMN_NAME,
    EFFECTIVE_DIRECT_IRRADIANCE_COLUMN_NAME,
    EFFECTIVE_DIFFUSE_IRRADIANCE_COLUMN_NAME,
    EFFECTIVE_GROUND_REFLECTED_IRRADIANCE_COLUMN_NAME,
    REFLECTIVITY_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    FINGERPRINT_COLUMN_NAME,
    INCIDENCE_ALGORITHM_COLUMN_NAME,
    INCIDENCE_DEFINITION,
    IRRADIANCE_SOURCE_COLUMN_NAME,
    LATITUDE_COLUMN_NAME,
    LOCAL_TIME_COLUMN_NAME,
    LONGITUDE_COLUMN_NAME,
    NOT_AVAILABLE,
    PEAK_POWER_COLUMN_NAME,
    PERIGEE_OFFSET_COLUMN_NAME,
    PHOTOVOLTAIC_MODULE_TYPE_NAME,
    POSITIONING_ALGORITHM_COLUMN_NAME,
    POSITION_ALGORITHM_COLUMN_NAME,
    POWER_MODEL_COLUMN_NAME,
    RADIATION_MODEL_COLUMN_NAME,
    ROUNDING_PLACES_DEFAULT,
    SHADING_ALGORITHM_COLUMN_NAME,
    SHADING_STATE_COLUMN_NAME,
    SHADING_STATES_COLUMN_NAME,
    SOLAR_CONSTANT_COLUMN_NAME,
    SOLAR_POSITIONS_TO_HORIZON_COLUMN_NAME,
    AXIS_TILT_COLUMN_NAME,
    MOUNTING_COLUMN_NAME,
    SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_TILT_COLUMN_NAME,
    TRACKING_TYPE_COLUMN_NAME,
    SYMBOL_LOSS,
    SYMBOL_LOSS_NAME,
    SYMBOL_MEAN,
    SYMBOL_MEAN_NAME,
    SYMBOL_POWER_NAME,
    SYMBOL_SUMMATION,
    SYMBOL_SUMMATION_NAME,
    SYSTEM_EFFICIENCY_COLUMN_NAME,
    TECHNOLOGY_COLUMN_NAME,
    TECHNOLOGY_NAME,
    TEMPERATURE_COLUMN_NAME,
    TEMPERATURE_NAME,
    TIME_ALGORITHM_COLUMN_NAME,
    TIME_COLUMN_NAME,
    TITLE_KEY_NAME,
    UNIT_NAME,
    UNITS_COLUMN_NAME,
    UNITLESS,
    WIND_SPEED_COLUMN_NAME,
    WIND_SPEED_NAME,
    SYMBOL_UNIT_TEMPERATURE,
    SYMBOL_UNIT_WIND_SPEED,
)
from pvgis.constants import (
    REAR_SIDE_SURFACE_ORIENTATION_COLUMN_NAME,
    REAR_SIDE_SURFACE_TILT_COLUMN_NAME,
    REAR_SIDE_PHOTOVOLTAIC_POWER_COLUMN_NAME,
    REAR_SIDE_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_GLOBAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_DIRECT_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_DIFFUSE_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_GROUND_REFLECTED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_EFFECT_COLUMN_NAME,
    REAR_SIDE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
)

KEYS_TO_EXCLUDE = {
    UNIT_NAME,
    SURFACE_ORIENTATION_COLUMN_NAME,
    REAR_SIDE_SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_TILT_COLUMN_NAME,
    REAR_SIDE_SURFACE_TILT_COLUMN_NAME,
    ANGLE_UNITS_COLUMN_NAME,
    TIME_ALGORITHM_COLUMN_NAME,
    POSITIONING_ALGORITHM_COLUMN_NAME,
    POSITION_ALGORITHM_COLUMN_NAME,
    UNITS_COLUMN_NAME,
    SOLAR_CONSTANT_COLUMN_NAME,
    PERIGEE_OFFSET_COLUMN_NAME,
    PHOTOVOLTAIC_MODULE_TYPE_NAME,
    ECCENTRICITY_CORRECTION_FACTOR_COLUMN_NAME,
    AZIMUTH_ORIGIN_COLUMN_NAME,
    INCIDENCE_ALGORITHM_COLUMN_NAME,
    INCIDENCE_DEFINITION,
    SUN_HORIZON_POSITIONS_NAME,
    SHADING_ALGORITHM_COLUMN_NAME,
    SHADING_STATES_COLUMN_NAME,
    IRRADIANCE_SOURCE_COLUMN_NAME,
    RADIATION_MODEL_COLUMN_NAME,
    TECHNOLOGY_NAME,
    TECHNOLOGY_COLUMN_NAME,
    PEAK_POWER_UNIT_NAME,
    POWER_MODEL_COLUMN_NAME,
    FINGERPRINT_COLUMN_NAME,
}
KEYS_TO_SUM = {
    PHOTOVOLTAIC_POWER_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    STATE_OF_CHARGE_COLUMN_NAME,
    PRODUCED_ENERGY_COLUMN_NAME,
    CONSUMPTION_COLUMN_NAME,
    ENERGY_USED_COLUMN_NAME,
    ENERGY_SURPLUS_COLUMN_NAME,
    ENERGY_DEFICIT_COLUMN_NAME,
    EFFECTIVE_GLOBAL_IRRADIANCE_COLUMN_NAME,
    EFFECTIVE_DIRECT_IRRADIANCE_COLUMN_NAME,
    EFFECTIVE_DIFFUSE_IRRADIANCE_COLUMN_NAME,
    EFFECTIVE_GROUND_REFLECTED_IRRADIANCE_COLUMN_NAME,
    SPECTRAL_EFFECT_COLUMN_NAME,
    REFLECTIVITY_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME,
    DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
}
REAR_SIDE_KEYS_TO_SUM = {
    REAR_SIDE_PHOTOVOLTAIC_POWER_COLUMN_NAME,
    REAR_SIDE_PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_GLOBAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_DIRECT_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_DIFFUSE_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_EFFECTIVE_GROUND_REFLECTED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_EFFECT_COLUMN_NAME,
    REAR_SIDE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_EFFECT_COLUMN_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIRECT_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_HORIZONTAL_IRRADIANCE_COLUMN_NAME,
    REAR_SIDE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
}
KEYS_TO_AVERAGE = {
    PEAK_POWER_COLUMN_NAME,
    EFFICIENCY_COLUMN_NAME,
    REAR_SIDE_EFFICIENCY_COLUMN_NAME,
    SYSTEM_EFFICIENCY_COLUMN_NAME,
    SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_EFFECT_PERCENTAGE_COLUMN_NAME,
    SPECTRAL_FACTOR_COLUMN_NAME,
    REAR_SIDE_SPECTRAL_FACTOR_COLUMN_NAME,
    REFLECTIVITY_FACTOR_COLUMN_NAME,
    DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REAR_SIDE_DIRECT_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REAR_SIDE_DIFFUSE_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    REAR_SIDE_GROUND_REFLECTED_INCLINED_IRRADIANCE_REFLECTIVITY_FACTOR_COLUMN_NAME,
    TEMPERATURE_COLUMN_NAME,
    WIND_SPEED_COLUMN_NAME,
}


# Soft upper bound when the terminal is wide enough for more columns.
WIDE_TABLE_COLUMNS_PER_CHUNK = 8
_TIME_VALUE_WIDTH = 19  # YYYY-MM-DD HH:MM:SS
_INDEX_COLUMN_WIDTH = 5
_MIN_VALUE_WIDTH = 8
_COLUMN_CHROME = 4  # left/right padding + inter-column separator
_TABLE_EDGE_CHROME = 2  # left/right table border
_VALUE_SAMPLE_LIMIT = 32
_MAX_NUMERIC_WIDTH = 12


def _header_display_width(header: str) -> int:
    """Return the printable width of a (possibly multi-line) header."""
    return max((cell_len(line) for line in header.splitlines()), default=0)


def _series_value_width(value) -> int:
    """Estimate the printable width needed for values in a column."""
    if isinstance(value, ndarray):
        sample = value[:_VALUE_SAMPLE_LIMIT]
        if sample.dtype.kind in "if":
            return min(
                _MAX_NUMERIC_WIDTH,
                max(
                    _MIN_VALUE_WIDTH,
                    max((len(f"{float(item):.3f}") for item in sample), default=_MIN_VALUE_WIDTH),
                ),
            )
        return max(
            (_header_display_width(str(item)) for item in sample),
            default=_MIN_VALUE_WIDTH,
        )
    if isinstance(value, (list, tuple)):
        sample = value[:_VALUE_SAMPLE_LIMIT]
        return max(
            (_header_display_width(str(item)) for item in sample),
            default=_MIN_VALUE_WIDTH,
        )
    if isinstance(value, (float, int)):
        return min(_MAX_NUMERIC_WIDTH, max(_MIN_VALUE_WIDTH, len(f"{float(value):.3f}")))
    if value is None:
        return _MIN_VALUE_WIDTH
    return max(_MIN_VALUE_WIDTH, _header_display_width(str(value)))


def _column_content_width(
    column_name: str,
    *,
    compact: bool,
    value=None,
) -> int:
    """Estimate the width a column needs for its header and values."""
    header_width = _header_display_width(
        get_table_column_header(column_name, compact=compact)
    )
    value_width = (
        _series_value_width(value) if value is not None else _MIN_VALUE_WIDTH
    )
    return max(header_width, value_width) + _COLUMN_CHROME


def _base_table_width(
    *,
    time_column_name: str,
    compact: bool,
    show_index: bool = False,
) -> int:
    width = max(
        _header_display_width(
            get_table_column_header(time_column_name, compact=compact)
        ),
        _TIME_VALUE_WIDTH,
    ) + _COLUMN_CHROME
    if show_index:
        width += _INDEX_COLUMN_WIDTH + _COLUMN_CHROME
    return width + _TABLE_EDGE_CHROME


def _pack_column_chunks(
    column_keys: list[str],
    terminal_width: int,
    *,
    time_column_name: str,
    compact: bool,
    show_index: bool = False,
    dictionary: dict | None = None,
) -> list[list[str]]:
    """Pack columns into chunks that fit the terminal without truncating headers."""
    available_width = max(1, terminal_width)
    base_width = _base_table_width(
        time_column_name=time_column_name,
        compact=compact,
        show_index=show_index,
    )

    chunks: list[list[str]] = []
    current_chunk: list[str] = []
    used_width = base_width

    for key in column_keys:
        value = None if dictionary is None else dictionary.get(key)
        column_width = _column_content_width(key, compact=compact, value=value)
        would_exceed = (
            current_chunk
            and used_width + column_width > available_width
        )
        would_exceed_cap = len(current_chunk) >= WIDE_TABLE_COLUMNS_PER_CHUNK
        if would_exceed or would_exceed_cap:
            chunks.append(current_chunk)
            current_chunk = []
            used_width = base_width
        current_chunk.append(key)
        used_width += column_width

    if current_chunk:
        chunks.append(current_chunk)
    return chunks or [[]]


def _column_fits_with_time(
    column_name: str,
    terminal_width: int,
    *,
    time_column_name: str,
    compact: bool,
    show_index: bool = False,
    value=None,
) -> bool:
    """Return whether time + one data column fit without truncation."""
    width = _base_table_width(
        time_column_name=time_column_name,
        compact=compact,
        show_index=show_index,
    )
    width += _column_content_width(column_name, compact=compact, value=value)
    return width <= terminal_width


def _resolve_table_layout(
    column_keys: list[str],
    terminal_width: int,
    *,
    time_column_name: str,
    show_index: bool = False,
    dictionary: dict | None = None,
) -> tuple[bool, list[list[str]]]:
    """Return (compact_headers, column_chunks) sized for the terminal.

    Prefer full symbolized headers. Use compact abbreviations when any full
    header cannot fit beside the time column.
    """
    pack_kwargs = dict(
        time_column_name=time_column_name,
        show_index=show_index,
        dictionary=dictionary,
    )
    needs_compact = any(
        not _column_fits_with_time(
            key,
            terminal_width,
            time_column_name=time_column_name,
            compact=False,
            show_index=show_index,
            value=None if dictionary is None else dictionary.get(key),
        )
        for key in column_keys
    )
    compact = needs_compact
    return compact, _pack_column_chunks(
        column_keys,
        terminal_width,
        compact=compact,
        **pack_kwargs,
    )


def _peak_power_values(peak_power):
    """Return peak-power values as a list of floats, or None."""
    if peak_power is None:
        return None
    if isinstance(peak_power, ndarray):
        if peak_power.ndim == 0:
            return [float(peak_power)]
        return [float(value) for value in peak_power.tolist()]
    if isinstance(peak_power, (list, tuple)):
        return [float(value) for value in peak_power]
    if isinstance(peak_power, (float, int)):
        return [float(peak_power)]
    return None


def _expand_peak_power_table_columns(peak_power) -> dict:
    """Map peak power to table columns: one column, or one per surface."""
    values = _peak_power_values(peak_power)
    if not values:
        return {}
    if len(values) == 1:
        return {PEAK_POWER_COLUMN_NAME: values[0]}
    return {
        f"{PEAK_POWER_COLUMN_NAME}_{index}": value
        for index, value in enumerate(values, start=1)
    }


def _is_peak_power_table_column(key: str) -> bool:
    if key == PEAK_POWER_COLUMN_NAME:
        return True
    prefix = f"{PEAK_POWER_COLUMN_NAME}_"
    return key.startswith(prefix) and key[len(prefix) :].isdigit()


def _individual_surface_series_quantity(key: str) -> str | None:
    parsed = parse_individual_surface_series_key(key)
    if parsed is None:
        return None
    return parsed[1]


def _is_individual_surface_series_to_sum(key: str) -> bool:
    quantity = _individual_surface_series_quantity(key)
    if quantity is None:
        return False
    return (
        quantity == PHOTOVOLTAIC_POWER_COLUMN_NAME
        or quantity in KEYS_TO_SUM
        or quantity in REAR_SIDE_KEYS_TO_SUM
    )


def _is_individual_surface_series_to_average(key: str) -> bool:
    quantity = _individual_surface_series_quantity(key)
    if quantity is None:
        return False
    return quantity in KEYS_TO_AVERAGE


def _format_peak_power_caption(peak_power, unit) -> str:
    values = _peak_power_values(peak_power)
    unit_suffix = ""
    if unit not in (None, "None"):
        unit_suffix = f" [dim]{unit}[/dim]"
    if values is None:
        return f"{peak_power}{unit_suffix}"
    return f"{', '.join(str(value) for value in values)}{unit_suffix}"


def _insert_peak_power_table_columns(dictionary: dict, verbose: int) -> dict:
    """Replace a peak-power list with per-surface columns for the table."""
    table_data = dict(dictionary)
    if verbose <= 1:
        return table_data
    expanded = _expand_peak_power_table_columns(
        table_data.get(PEAK_POWER_COLUMN_NAME)
    )
    if not expanded:
        return table_data
    rebuilt = {}
    inserted = False
    for key, value in table_data.items():
        if key == PEAK_POWER_COLUMN_NAME:
            rebuilt.update(expanded)
            inserted = True
        else:
            rebuilt[key] = value
    if not inserted:
        rebuilt.update(expanded)
    return rebuilt


def _is_per_timestamp_series(value, n_timestamps: int) -> bool:
    if isinstance(value, (float, int, str)):
        return True
    if isinstance(value, ndarray):
        return value.ndim >= 1 and len(value) == n_timestamps
    if isinstance(value, (list, tuple)):
        return len(value) == n_timestamps
    return False


def _style_for_sun_horizon_position(position: str | None) -> str | None:
    from pvgis.api.position.models import SunHorizonPositionModel

    if position is None:
        return None

    position_label = str(position)
    if position_label == SunHorizonPositionModel.above.value:
        return "bold yellow"
    if position_label == SunHorizonPositionModel.low_angle.value:
        return "dark_orange"
    if position_label == SunHorizonPositionModel.below.value:
        return "red"
    return None


def _normalize_cell_value(value):
    if isinstance(value, (list, tuple)) and len(value) == 1:
        return value[0]
    return value


def _style_for_row(
    row_sun_horizon_position: str | None,
    row_shading_state: str | None,
) -> str | None:
    row_style = _style_for_sun_horizon_position(row_sun_horizon_position)
    if row_style is not None:
        return row_style
    return style_for_shading_state(row_shading_state)


def _append_series_value_cell(
    row: list,
    column_name: str,
    value,
    rounding_places: int,
    *,
    emphasize: bool,
    row_sun_horizon_position: str | None = None,
    row_shading_state: str | None = None,
) -> None:
    value = _normalize_cell_value(value)

    if emphasize:
        row.append(
            Text(
                str(round_float_values(value, rounding_places)),
                style="bold dark_orange",
            )
        )
        return

    if value is None:
        row.append("")
        return

    if isinstance(value, str):
        if column_name in (MOUNTING_COLUMN_NAME, TRACKING_TYPE_COLUMN_NAME):
            from pvgis.cli.formatting import format_mounting_or_tracking_label

            row.append(format_mounting_or_tracking_label(value))
            return
        position_style = _style_for_sun_horizon_position(value)
        if position_style is not None:
            row.append(Text(value, style=position_style))
            return
        shading_style = style_for_shading_state(value)
        if shading_style is not None:
            row.append(Text(value, style=shading_style))
            return
        row.append(value)
        return

    formatted_value = str(round_float_values(value, rounding_places))
    row_style = _style_for_row(row_sun_horizon_position, row_shading_state)
    if row_style is not None:
        row.append(Text(formatted_value, style=row_style))
        return

    if SYMBOL_LOSS in get_column_symbols(column_name) or value < 0:
        row.append(
            Text(
                formatted_value,
                style="bold red",
            )
        )
    else:
        row.append(formatted_value)


def print_irradiance_table_2(
    longitude=None,
    latitude=None,
    elevation=None,
    timestamps: Timestamp | DatetimeIndex = Timestamp.now(),
    timezone: ZoneInfo | None = None,
    dictionary: dict = dict(),
    title: str | None = "Power & Irradiance",
    rounding_places: int = ROUNDING_PLACES_DEFAULT,
    user_requested_timestamps=None,
    user_requested_timezone=None,
    verbose=1,
    index: bool = False,
    angle_output_units: str = UNITLESS,
    surface_orientation=True,
    surface_tilt=True,
) -> None:
    """ """
    longitude = round_float_values(longitude, rounding_places)
    latitude = round_float_values(latitude, rounding_places)
    elevation = round_float_values(elevation, 0)
    caption = str()
    if longitude or latitude or elevation:
        caption = "[underline]Location[/underline]  "
    if longitude and latitude:
        caption += (
            f"{get_display_column_name(LONGITUDE_COLUMN_NAME)}, "
            f"{get_display_column_name(LATITUDE_COLUMN_NAME)} = "
            f"[bold]{longitude}[/bold], [bold]{latitude}[/bold]"
        )
    if elevation:
        caption += f", Elevation: [bold]{elevation} m[/bold]"

    from pvgis.api.surface.mounting import MountingType, TrackingType

    mounting = dictionary.get(MOUNTING_COLUMN_NAME)
    tracking_type = dictionary.get(TRACKING_TYPE_COLUMN_NAME)
    is_tracking = mounting in (MountingType.tracking.value, MountingType.tracking)
    include_axis_tilt = tracking_type in {
        TrackingType.vertical.value,
        TrackingType.inclined.value,
        TrackingType.vertical,
        TrackingType.inclined,
    }

    surface_orientation_value = round_float_values(
        (
            dictionary.get(SURFACE_ORIENTATION_COLUMN_NAME, None)
            if surface_orientation and not is_tracking
            else None
        ),
        rounding_places,
    )
    surface_tilt_value = round_float_values(
        (
            dictionary.get(SURFACE_TILT_COLUMN_NAME, None)
            if surface_tilt and not is_tracking
            else None
        ),
        rounding_places,
    )
    axis_tilt_value = None
    if is_tracking and include_axis_tilt:
        axis_tilt_value = round_float_values(
            dictionary.get(AXIS_TILT_COLUMN_NAME, None),
            rounding_places,
        )

    effective_angle_output_units = resolve_angle_output_units(
        angle_output_units, dictionary
    )

    if is_tracking or any(
        val is not None
        for val in [surface_orientation_value, surface_tilt_value, axis_tilt_value]
    ):
        caption += "\n[underline]Position[/underline]  "

    if is_tracking:
        from pvgis.cli.formatting import format_mounting_or_tracking_label

        caption += (
            f"{get_display_column_name(MOUNTING_COLUMN_NAME)}: "
            f"[bold]{format_mounting_or_tracking_label(mounting)}[/bold], "
        )
        if tracking_type is not None:
            caption += (
                f"{get_display_column_name(TRACKING_TYPE_COLUMN_NAME)}: "
                f"[bold]{format_mounting_or_tracking_label(tracking_type)}[/bold]"
            )
            if axis_tilt_value is not None:
                caption += (
                    f", {get_display_column_name(AXIS_TILT_COLUMN_NAME)}: "
                    f"[bold]{axis_tilt_value}[/bold] "
                )
            else:
                caption += " "
    else:
        if surface_orientation_value is not None:
            caption += (
                f"{get_display_column_name(SURFACE_ORIENTATION_COLUMN_NAME)}: "
                f"[bold]{surface_orientation_value}[/bold], "
            )

        if surface_tilt_value is not None:
            caption += (
                f"{get_display_column_name(SURFACE_TILT_COLUMN_NAME)}: "
                f"[bold]{surface_tilt_value}[/bold] "
            )

    # Units for both front-side and rear-side too !  Should _be_ the same !
    if (
        longitude
        or latitude
        or elevation
        or is_tracking
        or surface_orientation_value
        or surface_tilt_value
    ):
        caption = (
            f"[underline]Angular units[/underline] "
            f"[dim]{format_angle_units_caption(effective_angle_output_units)}[/dim]\n"
            + caption
        )

    photovoltaic_module_type = dictionary.get(PHOTOVOLTAIC_MODULE_TYPE_NAME, None)
    technology_name_and_type = dictionary.get(TECHNOLOGY_NAME) or dictionary.get(
        TECHNOLOGY_COLUMN_NAME
    )
    photovoltaic_module, mount_type = (
        technology_name_and_type.split(":")
        if isinstance(technology_name_and_type, str) and ":" in technology_name_and_type
        else (technology_name_and_type, None)
    )
    peak_power = _format_peak_power_caption(
        dictionary.get(PEAK_POWER_COLUMN_NAME),
        dictionary.get(PEAK_POWER_UNIT_NAME),
    )

    algorithms = dictionary.get(POWER_MODEL_COLUMN_NAME, None)
    irradiance_data_source = dictionary.get(IRRADIANCE_SOURCE_COLUMN_NAME, None)
    radiation_model = dictionary.get(RADIATION_MODEL_COLUMN_NAME, None)
    timing_algorithm = format_enum_value(
        dictionary.get(TIME_ALGORITHM_COLUMN_NAME, None)
    )
    position_algorithm = format_enum_value(
        dictionary.get(POSITIONING_ALGORITHM_COLUMN_NAME, None)
    )
    if position_algorithm is None:
        position_algorithm = format_enum_value(
            dictionary.get(POSITION_ALGORITHM_COLUMN_NAME, None)
        )
    azimuth_origin = dictionary.get(AZIMUTH_ORIGIN_COLUMN_NAME, None)
    if dictionary.get(SOLAR_POSITIONS_TO_HORIZON_COLUMN_NAME) is not None:
        solar_positions_to_horizon = [
            position.value if hasattr(position, "value") else position
            for position in dictionary.get(SOLAR_POSITIONS_TO_HORIZON_COLUMN_NAME, None)
        ]
    else:
        solar_positions_to_horizon = None
    incidence_algorithm = format_enum_value(
        dictionary.get(INCIDENCE_ALGORITHM_COLUMN_NAME, None)
    )
    shading_algorithm = dictionary.get(SHADING_ALGORITHM_COLUMN_NAME, None)
    if dictionary.get(SHADING_STATES_COLUMN_NAME) is not None:
        shading_states = [
            state.value if hasattr(state, "value") else state
            for state in dictionary.get(SHADING_STATES_COLUMN_NAME, None)
        ]
    else:
        shading_states = None
    if dictionary.get(SUN_HORIZON_POSITIONS_NAME) is not None:
        sun_horizon_positions = [
            position.value if hasattr(position, "value") else position
            for position in dictionary.get(SUN_HORIZON_POSITIONS_NAME, None)
        ]
    else:
        sun_horizon_positions = None

    # Review Me : What does and what does NOT make sense to have separately ?
    # if rear_side_dictionary:
    #    rear_side_peak_power = str(dictionary.get(PEAK_POWER_COLUMN_NAME, None))
    #    rear_side_peak_power += (
    #        f" [dim]{dictionary.get(PEAK_POWER_UNIT_NAME, None)}[/dim]"
    #    )
    #    rear_side_algorithms = dictionary.get(POWER_MODEL_COLUMN_NAME, None)
    # ------------------------------------------------------------------------

    # Photovoltaic Module

    if photovoltaic_module or dictionary.get(PEAK_POWER_COLUMN_NAME) is not None:
        caption += "\n[underline]Module[/underline]  "
        if photovoltaic_module_type:
            caption += f"Type: [bold]{photovoltaic_module_type}[/bold], "
        if photovoltaic_module:
            caption += f"{TECHNOLOGY_NAME}: [bold]{photovoltaic_module}[/bold], "
        if mount_type:
            caption += f"Mount: [bold]{mount_type}[/bold], "
        caption += (
            f"{get_display_column_name(PEAK_POWER_COLUMN_NAME)}: [bold]{peak_power}[/bold]"
        )

    # Fundamental Definitions

    if surface_orientation or surface_tilt:
        caption += "\n[underline]Definitions[/underline]  "

    if azimuth_origin:
        caption += f"Azimuth origin : [bold blue]{azimuth_origin}[/bold blue], "

    caption += format_timezone_caption(
        timezone=timezone,
        user_requested_timezone=user_requested_timezone,
        timestamps=timestamps,
    )

    solar_incidence_definition = dictionary.get(INCIDENCE_DEFINITION, None)
    if solar_incidence_definition is not None:
        caption += (
            f"{INCIDENCE_DEFINITION}: [bold yellow]{solar_incidence_definition}[/bold yellow], "
        )

    solar_constant = dictionary.get(SOLAR_CONSTANT_COLUMN_NAME, None)
    perigee_offset = dictionary.get(PERIGEE_OFFSET_COLUMN_NAME, None)
    eccentricity_correction_factor = dictionary.get(
        ECCENTRICITY_CORRECTION_FACTOR_COLUMN_NAME, None
    )

    if solar_positions_to_horizon:
        positions_to_horizon = format_reference_selection(solar_positions_to_horizon)
        if positions_to_horizon:
            caption += f"Positions to horizon: [bold]{positions_to_horizon}[/bold], "

    if sun_horizon_positions:
        horizon_positions = format_sun_horizon_positions_reference(
            sun_horizon_positions
        )
        if horizon_positions:
            caption += (
                f"{get_display_column_name(SUN_HORIZON_POSITIONS_NAME)}: "
                f"{horizon_positions}, "
            )

    if shading_states:
        requested_shading_states = format_shading_states_reference(shading_states)
        if requested_shading_states:
            caption += (
                f"{get_display_column_name(SHADING_STATES_COLUMN_NAME)}: "
                f"{requested_shading_states}, "
            )

    # Algorithms
    if algorithms or radiation_model or timing_algorithm or position_algorithm:
        caption += "\n[underline]Algorithms[/underline]  "

    if algorithms:
        caption += (
            f"{get_display_column_name(POWER_MODEL_COLUMN_NAME)}: "
            f"[bold]{algorithms}[/bold], "
        )

    if radiation_model:
        caption += (
            f"{get_display_column_name(RADIATION_MODEL_COLUMN_NAME)}: "
            f"[bold]{radiation_model}[/bold], "
        )

    if timing_algorithm:
        caption += f"Timing : [bold]{timing_algorithm}[/bold], "

    if position_algorithm:
        caption += f"Positioning : [bold]{position_algorithm}[/bold], "

    if incidence_algorithm:
        caption += f"Incidence : [bold yellow]{incidence_algorithm}[/bold yellow], "

    if shading_algorithm and shading_algorithm not in {"Not performed", NOT_AVAILABLE}:
        caption += (
            f"{get_display_column_name(SHADING_ALGORITHM_COLUMN_NAME)}: "
            f"[bold]{shading_algorithm}[/bold], "
        )

    if solar_constant and perigee_offset and eccentricity_correction_factor:
        caption += "\n[underline]Constants[/underline] "
        caption += (
            f"{get_display_column_name(SOLAR_CONSTANT_COLUMN_NAME)} : {solar_constant}, "
        )
        caption += (
            f"{get_display_column_name(PERIGEE_OFFSET_COLUMN_NAME)} : {perigee_offset}, "
        )
        caption += (
            f"{get_display_column_name(ECCENTRICITY_CORRECTION_FACTOR_COLUMN_NAME)} : "
            f"{eccentricity_correction_factor}, "
        )

    # Sources ?

    if irradiance_data_source:
        caption += (
            f"\n{get_display_column_name(IRRADIANCE_SOURCE_COLUMN_NAME)}: "
            f"[bold]{irradiance_data_source}[/bold], "
        )

    has_temperature = TEMPERATURE_COLUMN_NAME in dictionary
    has_wind_speed = WIND_SPEED_COLUMN_NAME in dictionary
    if has_temperature or has_wind_speed:
        meteorological_units: list[str] = []
        if has_temperature:
            meteorological_units.append(
                f"{TEMPERATURE_NAME}: [dim]{SYMBOL_UNIT_TEMPERATURE}[/dim]"
            )
        if has_wind_speed:
            meteorological_units.append(
                f"{WIND_SPEED_NAME}: [dim]{SYMBOL_UNIT_WIND_SPEED}[/dim]"
            )
        caption += (
            f"\n[underline]Meteorological[/underline]  "
            + ", ".join(meteorological_units)
        )

    caption = caption.rstrip(", ")  # Remove trailing comma + space

    n_timestamps = len(timestamps)
    dictionary.pop(TITLE_KEY_NAME, NOT_AVAILABLE)
    dictionary = _insert_peak_power_table_columns(dictionary, verbose)
    excluded_keys = KEYS_TO_EXCLUDE
    if verbose <= 1:
        excluded_keys = KEYS_TO_EXCLUDE | {PEAK_POWER_COLUMN_NAME}
    visible_column_keys = [
        key
        for key in dictionary
        if key not in excluded_keys
        and _is_per_timestamp_series(dictionary[key], n_timestamps)
    ]

    time_column_name = (
        TIME_COLUMN_NAME
        if user_requested_timestamps is None
        else LOCAL_TIME_COLUMN_NAME
    )

    for key in visible_column_keys:
        value = dictionary[key]
        if isinstance(value, (float, int)):
            dictionary[key] = full(n_timestamps, value)
        elif isinstance(value, str):
            dictionary[key] = full(n_timestamps, str(value))

    from shutil import get_terminal_size

    terminal_width = get_terminal_size(fallback=(80, 24)).columns
    compact_headers, column_chunks = _resolve_table_layout(
        visible_column_keys,
        terminal_width,
        time_column_name=time_column_name,
        show_index=index,
        dictionary=dictionary,
    )

    legend = build_legend_table(
        dictionary=dictionary,
        caption=caption,
        column_names=[time_column_name, *visible_column_keys],
        show_sum=True,
        show_mean=True,
        show_header=False,
        box=None,
    )

    tables: list[Table] = []
    for chunk_index, chunk_keys in enumerate(column_chunks):
        chunk_title = title
        if len(column_chunks) > 1:
            chunk_title = f"{title} ({chunk_index + 1}/{len(column_chunks)})"

        table = Table(
            title=chunk_title,
            caption_justify="left",
            expand=False,
            padding=(0, 1),
            box=SIMPLE_HEAD,
            header_style="bold gray50",
            show_footer=True,
            footer_style="white",
            row_styles=["none", "dim"],
            highlight=True,
        )

        if index:
            table.add_column("Index", no_wrap=True, min_width=_INDEX_COLUMN_WIDTH)

        time_header = get_table_column_header(
            time_column_name, compact=compact_headers
        )
        table.add_column(
            time_header,
            no_wrap=True,
            min_width=max(_TIME_VALUE_WIDTH, _header_display_width(time_header)),
            footer=f"{SYMBOL_SUMMATION} / [blue]{SYMBOL_MEAN}[/blue]",
            footer_style="purple",
        )

        for key in chunk_keys:
            value = dictionary[key]
            header = get_table_column_header(key, compact=compact_headers)
            header_width = _header_display_width(header)
            if (
                key in KEYS_TO_SUM
                or key in REAR_SIDE_KEYS_TO_SUM
                or _is_individual_surface_series_to_sum(key)
            ):
                if isinstance(value, ndarray) and value.dtype.kind in "if":
                    table.add_column(
                        header,
                        footer=Text(
                            str(round_float_values(nansum(value), rounding_places)),
                            style="bold purple",
                        ),
                        footer_style="white",
                        no_wrap=True,
                        min_width=header_width,
                    )
            elif (
                key in KEYS_TO_AVERAGE
                or _is_peak_power_table_column(key)
                or _is_individual_surface_series_to_average(key)
            ):
                if (isinstance(value, ndarray) and value.dtype.kind in "if") | isinstance(
                    value, float
                ):
                    table.add_column(
                        header,
                        footer=Text(
                            str(round_float_values(nanmean(value), rounding_places))
                        ),
                        footer_style="italic blue",
                        no_wrap=True,
                        min_width=header_width,
                    )
            else:
                table.add_column(header, no_wrap=True, min_width=header_width)

        index_counter = 1
        sun_horizon_position_series = dictionary.get(
            SUN_HORIZON_POSITION_COLUMN_NAME
        )
        shading_state_series = dictionary.get(SHADING_STATE_COLUMN_NAME)
        for row_index, timestamp in enumerate(timestamps):
            row: list = []
            if index:
                row.append(str(index_counter))
                index_counter += 1

            row.append(to_datetime(timestamp).strftime("%Y-%m-%d %H:%M:%S"))

            row_sun_horizon_position = None
            if sun_horizon_position_series is not None:
                if isinstance(
                    sun_horizon_position_series, (ndarray, list, tuple)
                ):
                    row_sun_horizon_position = sun_horizon_position_series[
                        row_index
                    ]
                else:
                    row_sun_horizon_position = sun_horizon_position_series

            row_shading_state = None
            if shading_state_series is not None:
                if isinstance(shading_state_series, (ndarray, list, tuple)):
                    row_shading_state = shading_state_series[row_index]
                else:
                    row_shading_state = shading_state_series
            row_shading_state = _normalize_cell_value(row_shading_state)

            for column_index, key in enumerate(chunk_keys):
                series_value = dictionary[key]
                if isinstance(series_value, (ndarray, list, tuple)):
                    cell_value = series_value[row_index]
                else:
                    cell_value = series_value

                _append_series_value_cell(
                    row,
                    key,
                    cell_value,
                    rounding_places,
                    emphasize=chunk_index == 0 and column_index == 0,
                    row_sun_horizon_position=row_sun_horizon_position,
                    row_shading_state=row_shading_state,
                )

            table.add_row(*row)

        tables.append(table)

    if verbose:
        # Match the real terminal width. Forcing a wider console (e.g. 240)
        # makes Rich paint past the viewport; the terminal then wraps lines
        # and the table looks crushed when resized.
        console = Console(width=terminal_width)
        for table in tables:
            console.print(table)

        # Create Panels for both caption and legend
        caption_panel = Panel(
            caption,
            subtitle="[gray]Reference[/gray]",
            subtitle_align="right",
            border_style="dim",
            expand=False,
        )
        reference_columns = [caption_panel]
        if legend is not None:
            legend_panel = Panel(
                legend,
                subtitle="[dim]Legend[/dim]",
                subtitle_align="right",
                border_style="dim",
                expand=False,
                padding=(0, 1),
                # style="dim",
            )
            reference_columns.append(legend_panel)

        # Use Columns to place them side-by-side
        from rich.columns import Columns

        console.print(Columns(reference_columns))


def print_irradiance_xarray(
    location_time_series: DataArray,
    longitude=None,
    latitude=None,
    elevation=None,
    coordinate: str = None,
    title: str | None = "Irradiance data",
    rounding_places: int = 3,
    verbose: int = 1,
    index: bool = False,
) -> None:
    """
    Print the irradiance time series in a formatted table with each center wavelength as a column.

    Parameters
    ----------
    location_time_series : xr.DataArray
        The time series data with dimensions (time, center_wavelength).
    longitude : float, optional
        The longitude of the location.
    latitude : float, optional
        The latitude of the location.
    elevation : float, optional
        The elevation of the location.
    title : str, optional
        The title of the table.
    rounding_places : int, optional
        The number of decimal places to round to.
    verbose : int, optional
        Verbosity level.
    index : bool, optional
        Whether to show an index column.
    """
    console = Console()
    # Extract relevant data from the location_time_series

    # Prepare the table
    table = Table(
        title=title,
        caption_justify="left",
        expand=False,
        padding=(0, 1),
        box=SIMPLE_HEAD,
        show_footer=True,
    )

    if index:
        table.add_column("Index")

    if "time" in location_time_series.dims:
        table.add_column("Time", footer=f"{SYMBOL_SUMMATION}")

    # Add columns for each center wavelength (irradiance wavelength)
    if "center_wavelength" in location_time_series.coords:
        center_wavelengths = location_time_series.coords["center_wavelength"].values
        if center_wavelengths.size > 0:
            for wavelength in center_wavelengths:
                table.add_column(f"{wavelength:.0f} nm", justify="right")
        else:
            logger.warning("No center_wavelengths found in the dataset.")
    else:
        logger.warning("No 'center_wavelength' coordinate found in the dataset.")

    # Populate the table with the irradiance data

    # case of scalar data
    if "time" not in location_time_series.dims:
        row = []
        if index:
            row.append("1")  # Single row for scalar data

        # Handle the presence of a coordinate (like center_wavelength)
        # if coordinate ... ?
        if "center_wavelength" in location_time_series.coords:
            for irradiance_value in location_time_series.values:
                row.append(
                    f"{round(irradiance_value, rounding_places):.{rounding_places}f}"
                )
        else:
            row.append(
                f"{round(location_time_series.item(), rounding_places):.{rounding_places}f}"
            )

        table.add_row(*row)

    else:
        irradiance_values = location_time_series.values
        for idx, timestamp in enumerate(location_time_series.time.values):
            row = []

            if index:
                row.append(str(idx + 1))

            # Convert timestamp to string format
            try:
                row.append(to_datetime(timestamp).strftime("%Y-%m-%d %H:%M:%S"))
            except Exception as e:
                logger.error(f"Invalid timestamp at index {idx}: {e}")
                row.append("Invalid timestamp")

            if "center_wavelength" in location_time_series.coords:
                # add data variable values for each "coordinate" value at this timestamp
                # i.e. : irradiance values for each "center_wavelength" at this timestamp
                for irradiance_value in irradiance_values[idx]:
                    row.append(
                        f"{round(irradiance_value, rounding_places):.{rounding_places}f}"
                    )
            else:
                #  a scalar, i.e. no Xarray "coordinate"
                row.append(
                    f"{round(irradiance_values[idx], rounding_places):.{rounding_places}f}"
                )

            table.add_row(*row)

    # Prepare a caption with the location information
    caption = str()
    if longitude is not None and latitude is not None:
        caption += f"Location  Longitude ϑ, Latitude ϕ = {longitude}, {latitude}"

    if elevation is not None:
        caption += f", Elevation: {elevation} m"

    caption += "\nLegend: Center Wavelengths (nm)"

    if verbose:
        console.print(table)
        console.print(Panel(caption, expand=False))
