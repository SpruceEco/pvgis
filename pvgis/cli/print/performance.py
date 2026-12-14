import re

import numpy
from numpy import ndarray
from pandas import DatetimeIndex
from rich.box import SIMPLE_HEAD
from rich.columns import Columns
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from zoneinfo import ZoneInfo

from pvgis.api.performance.report import report_photovoltaic_performance
from pvgis.api.utilities.conversions import round_float_values
from pvgis.cli.formatting import get_symbolized_column_name
from pvgis.cli.print.helpers import (
    determine_frequency,
    format_time_frequency_display,
    resolve_frequency_from_data,
)
from pvgis.cli.print.panels import build_version_and_fingerprint_columns
from pvgis.cli.print.sparklines import convert_series_to_sparkline
from pvgis.cli.print.time import (
    build_time_panel,
    build_time_table,
    format_time_offset_hours,
)
from pvgis.constants import (
    AZIMUTH_ORIGIN_COLUMN_NAME,
    AZIMUTH_ORIGIN_NAME,
    COLUMN_NAME_TO_COLUMN_NAME_WITH_SYMBOL_MAP,
    ELEVATION_COLUMN_NAME_WITH_SYMBOL,
    ENERGY_NAME_WITH_SYMBOL,
    FINGERPRINT_COLUMN_NAME,
    INCIDENCE_ALGORITHM_COLUMN_NAME,
    INCIDENCE_DEFINITION,
    LATITUDE_COLUMN_NAME_WITH_SYMBOL,
    LONGITUDE_COLUMN_NAME_WITH_SYMBOL,
    MOUNT_TYPE_COLUMN_NAME_WITH_SYMBOL,
    NET_EFFECT,
    PEAK_POWER_COLUMN_NAME,
    PEAK_POWER_COLUMN_NAME_WITH_SYMBOL,
    PEAK_POWER_UNIT_NAME,
    PHOTOVOLTAIC_MODULE_TYPE_NAME,
    PHOTOVOLTAIC_MODULE_TYPE_NAME_WITH_SYMBOL,
    POSITIONING_ALGORITHM_COLUMN_NAME,
    POSITIONING_ALGORITHM_NAME,
    REFLECTIVITY,
    SHADING_ALGORITHM_COLUMN_NAME,
    SHADING_ALGORITHM_NAME,
    SPECTRAL_EFFECT_NAME,
    AXIS_TILT_COLUMN_NAME,
    AXIS_TILT_COLUMN_NAME_WITH_SYMBOL,
    MOUNTING_COLUMN_NAME,
    MOUNTING_COLUMN_NAME_WITH_SYMBOL,
    SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_ORIENTATION_COLUMN_NAME_WITH_SYMBOL,
    SURFACE_TILT_COLUMN_NAME,
    SURFACE_TILT_COLUMN_NAME_WITH_SYMBOL,
    TRACKING_TYPE_COLUMN_NAME,
    TRACKING_TYPE_COLUMN_NAME_WITH_SYMBOL,
    SYSTEM_LOSS,
    TECHNOLOGY_COLUMN_NAME,
    TECHNOLOGY_COLUMN_NAME_WITH_SYMBOL,
    TEMPERATURE_AND_LOW_IRRADIANCE_COLUMN_NAME,
    TEMPERATURE_AND_LOW_IRRADIANCE_NAME,
    TIMING_ALGORITHM_COLUMN_NAME,
    TIMING_ALGORITHM_NAME,
)

_RICH_MARKUP_PREFIX = re.compile(r"^(\[[^\]]*\])+")

_PERFORMANCE_QUANTITY_LABEL_OVERRIDES: dict[str, str] = {
    TEMPERATURE_AND_LOW_IRRADIANCE_COLUMN_NAME: TEMPERATURE_AND_LOW_IRRADIANCE_NAME,
}


def _strip_rich_markup(label: str) -> str:
    return re.sub(r"\[/?[^\]]*\]", "", label).strip()


def format_performance_quantity_label(label: str) -> str:
    """Return a human-readable performance-table quantity label, keeping Rich markup."""
    if not label:
        return label

    prefix_match = _RICH_MARKUP_PREFIX.match(label)
    prefix = prefix_match.group(0) if prefix_match else ""
    plain = label[len(prefix) :]

    if plain in _PERFORMANCE_QUANTITY_LABEL_OVERRIDES:
        display = _PERFORMANCE_QUANTITY_LABEL_OVERRIDES[plain]
    elif plain in COLUMN_NAME_TO_COLUMN_NAME_WITH_SYMBOL_MAP:
        display = COLUMN_NAME_TO_COLUMN_NAME_WITH_SYMBOL_MAP[plain]
    elif "_" in plain and plain == plain.lower():
        display = get_symbolized_column_name(plain)
    else:
        display = plain

    return f"{prefix}{display}"


def build_performance_table(
    frequency_label: str,
    quantity_style: str,
    value_style: str,
    unit_style: str,
    mean_value_unit_style: str,
    percentage_style: str,
) -> Table:
    """Set up the main performance table with appropriate columns."""
    table = Table(
        show_header=True,
        header_style="bold magenta",
        box=SIMPLE_HEAD,
        highlight=True,
    )
    table.add_column("Quantity", justify="left", style=quantity_style, no_wrap=True)
    table.add_column("Total", justify="right", style=value_style)
    table.add_column("Unit", justify="left", style=unit_style)
    table.add_column("%", justify="right", style=percentage_style)
    table.add_column("of", justify="left", style="dim")
    table.add_column(f"{frequency_label} Sums", style="dim", justify="center")
    table.add_column("Mean", justify="right", style="white dim")
    table.add_column("Unit", justify="left", style=mean_value_unit_style)
    table.add_column("Variability", justify="right", style="dim")
    table.add_column("Source", style="dim", justify="left")
    return table


def build_position_table(
    *,
    tracking: bool = False,
    include_axis_tilt: bool = False,
) -> Table:
    position_table = Table(
        box=None,
        show_header=True,
        header_style="bold dim",
        show_edge=False,
        pad_edge=False,
    )
    position_table.add_column(
        LATITUDE_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold", no_wrap=True
    )
    position_table.add_column(
        LONGITUDE_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold", no_wrap=True
    )
    position_table.add_column(
        ELEVATION_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold", no_wrap=True
    )
    if tracking:
        position_table.add_column(
            MOUNTING_COLUMN_NAME_WITH_SYMBOL,
            justify="center",
            style="bold",
            no_wrap=True,
        )
        position_table.add_column(
            TRACKING_TYPE_COLUMN_NAME_WITH_SYMBOL,
            justify="center",
            style="bold",
            no_wrap=True,
        )
        if include_axis_tilt:
            position_table.add_column(
                AXIS_TILT_COLUMN_NAME_WITH_SYMBOL,
                justify="center",
                style="bold",
                no_wrap=True,
            )
    else:
        position_table.add_column(
            SURFACE_ORIENTATION_COLUMN_NAME_WITH_SYMBOL,
            justify="center",
            style="bold",
            no_wrap=True,
        )
        position_table.add_column(
            SURFACE_TILT_COLUMN_NAME_WITH_SYMBOL,
            justify="center",
            style="bold",
            no_wrap=True,
        )
    return position_table


def build_algorithmic_metadata_table() -> Table:
    algorithmic_metadata_table = Table(
        box=None,
        show_header=True,
        header_style="bold dim",
        show_edge=False,
        pad_edge=False,
    )
    algorithmic_metadata_table.add_column(
        TIMING_ALGORITHM_NAME, justify="center", style="bold", no_wrap=True
    )
    algorithmic_metadata_table.add_column(
        POSITIONING_ALGORITHM_NAME, justify="center", style="bold", no_wrap=True
    )
    algorithmic_metadata_table.add_column(
        AZIMUTH_ORIGIN_NAME, justify="center", style="bold", no_wrap=True
    )
    algorithmic_metadata_table.add_column(
        INCIDENCE_DEFINITION, justify="center", style="bold", no_wrap=True
    )
    algorithmic_metadata_table.add_column(
        SHADING_ALGORITHM_NAME, justify="center", style="bold", no_wrap=True
    )
    return algorithmic_metadata_table


def build_position_panel(position_table) -> Panel:
    return Panel(
        position_table,
        subtitle="Solar Surface",
        subtitle_align="right",
        safe_box=True,
        border_style="dim",
        padding=(0, 2),
    )


def build_algorithmic_metadata_panel(algorithmic_metadata_table) -> Panel:
    return Panel(
        algorithmic_metadata_table,
        subtitle="Algorithmic metadata",
        subtitle_align="right",
        safe_box=True,
        expand=False,
        padding=(0, 3),
    )


def build_photovoltaic_module_table() -> Table:
    photovoltaic_module_table = Table(
        box=None,
        show_header=True,
        header_style=None,
        show_edge=False,
        pad_edge=False,
    )
    photovoltaic_module_table.add_column(
        TECHNOLOGY_COLUMN_NAME_WITH_SYMBOL, justify="right", style="bold"
    )
    photovoltaic_module_table.add_column(
        PEAK_POWER_COLUMN_NAME_WITH_SYMBOL, justify="center", style="bold"
    )
    photovoltaic_module_table.add_column(
        PHOTOVOLTAIC_MODULE_TYPE_NAME_WITH_SYMBOL, justify="left", style="bold"
    )
    photovoltaic_module_table.add_column(
        MOUNT_TYPE_COLUMN_NAME_WITH_SYMBOL, justify="left", style="bold"
    )
    return photovoltaic_module_table


def build_photovoltaic_module_panel(photovoltaic_module_table) -> Panel:
    return Panel(
        photovoltaic_module_table,
        subtitle="PV Module",
        subtitle_align="right",
        safe_box=True,
        expand=True,
        padding=(0, 2),
    )


def add_table_row(
    table,
    quantity,
    value,
    unit,
    mean_value,
    mean_value_unit,
    standard_deviation=None,
    percentage=None,
    reference_quantity=None,
    series: ndarray = numpy.array([]),
    timestamps: DatetimeIndex | None = None,
    frequency: str = "YE",
    dictionary: dict | None = None,
    source: str | None = None,
    quantity_style=None,
    quantity_key: str | None = None,
    value_style: str = "cyan",
    unit_style: str = "cyan",
    mean_value_style: str = "cyan",
    mean_value_unit_style: str = "cyan",
    percentage_style: str = "dim",
    reference_quantity_style: str = "white",
    rounding_places: int = 1,
):
    """Add a row to the performance table."""
    effects = {
        REFLECTIVITY,
        SPECTRAL_EFFECT_NAME,
        TEMPERATURE_AND_LOW_IRRADIANCE_COLUMN_NAME,
        SYSTEM_LOSS,
        NET_EFFECT,
    }
    quantity_key = quantity_key if quantity_key is not None else _strip_rich_markup(quantity)

    if value is None or numpy.isnan(value):
        signed_value = "-"
    elif isinstance(
        value, (float, numpy.float32, numpy.float64, int, numpy.int32, numpy.int64)
    ):
        styled_value = (
            f"[{value_style}]{value:.{rounding_places}f}"
            if value_style
            else f"{value:.{rounding_places}f}"
        )
        signed_value = (
            f"[{quantity_style}]+{styled_value}"
            if quantity_key in effects and value > 0
            else styled_value
        )
    else:
        raise TypeError(f"Unexpected type for value: {type(value)}")

    quantity = f"[{quantity_style}]{quantity}" if quantity_style else quantity

    mean_value = (
        f"[{mean_value_style}]{mean_value:.{rounding_places}f}"
        if mean_value_style
        else f"{mean_value:.{rounding_places}f}"
    )
    if standard_deviation:
        standard_deviation = (
            f"[{mean_value_style}]{standard_deviation:.{rounding_places}f}"
            if mean_value_style
            else f"{standard_deviation:.{rounding_places}f }"
        )
    else:
        standard_deviation = ""

    unit = f"[{unit_style}]{unit}" if unit_style else unit

    if reference_quantity:
        reference_quantity = format_performance_quantity_label(reference_quantity)
    reference_quantity = (
        f"[{reference_quantity_style}]{reference_quantity}"
        if reference_quantity_style and reference_quantity
        else reference_quantity
    )

    sparkline = (
        convert_series_to_sparkline(series, timestamps, frequency, dictionary)
        if series.size > 0
        else ""
    )

    row = [quantity, signed_value, unit]

    if percentage is not None:
        percentage = (
            f"[red bold]{percentage:.{rounding_places}f}"
            if percentage < 0
            else f"[green bold]+{percentage:.{rounding_places}f}"
        )
        row.extend([percentage, reference_quantity or ""])
    else:
        row.extend(["", ""])

    if sparkline:
        row.extend([sparkline])
    if mean_value:
        if not sparkline:
            row.extend([""])
        row.extend([mean_value, mean_value_unit, standard_deviation])
    else:
        row.extend([""])
    if source:
        row.extend([source])

    table.add_row(*row)


def print_change_percentages_panel(
    longitude=None,
    latitude=None,
    elevation=None,
    timestamps: DatetimeIndex | None = None,
    timezone: ZoneInfo | None = None,
    dictionary: dict | None = None,
    title: str = "Analysis of Energy",
    rounding_places: int = 1,
    verbose: int = 1,
    version: bool = False,
    fingerprint: bool = False,
    time_offset_hours: float = 0.0,
    include_analysis_table: bool = True,
    quantity_style="magenta",
    value_style="cyan",
    unit_style="cyan",
    percentage_style="dim",
    reference_quantity_style="white",
):
    """Print location / module context and optional performance metrics."""
    if dictionary is None:
        dictionary = {}

    performance_panel = None
    if include_analysis_table:
        aggregation_frequency, aggregation_label = determine_frequency(timestamps)
        add_empty_row_before = {
            REFLECTIVITY,
            SPECTRAL_EFFECT_NAME,
            TEMPERATURE_AND_LOW_IRRADIANCE_COLUMN_NAME,
            SYSTEM_LOSS,
            f"[green bold]{ENERGY_NAME_WITH_SYMBOL}",
        }
        performance_table = build_performance_table(
            frequency_label=aggregation_label,
            quantity_style=quantity_style,
            value_style=value_style,
            unit_style=unit_style,
            mean_value_unit_style="white dim",
            percentage_style=percentage_style,
        )
        results = report_photovoltaic_performance(
            dictionary=dictionary,
            timestamps=timestamps,
            frequency=aggregation_frequency,
            verbose=verbose,
        )

        for label, (
            (value, _value_style),
            (unit, _unit_style),
            (mean_value, mean_value_style),
            (mean_value_unit, mean_value_unit_style),
            standard_deviation,
            percentage,
            _style,
            reference_quantity,
            input_series,
            source,
        ) in results.items():
            if label in add_empty_row_before:
                performance_table.add_row()
            add_table_row(
                table=performance_table,
                quantity=format_performance_quantity_label(label),
                quantity_key=_strip_rich_markup(label),
                value=value,
                unit=unit,
                mean_value=mean_value,
                mean_value_unit=mean_value_unit,
                standard_deviation=standard_deviation,
                percentage=percentage,
                reference_quantity=reference_quantity,
                series=input_series,
                timestamps=timestamps,
                frequency=aggregation_frequency,
                dictionary=dictionary,
                source=source,
                quantity_style=quantity_style,
                value_style=value_style,
                unit_style=unit_style,
                mean_value_style=mean_value_style,
                mean_value_unit_style=mean_value_unit_style,
                percentage_style=percentage_style,
                reference_quantity_style=reference_quantity_style,
                rounding_places=rounding_places,
            )
        performance_panel = Panel(performance_table, title=title, expand=False)

    positioning_rounding_places = 3
    latitude = round_float_values(latitude, positioning_rounding_places)
    longitude = round_float_values(longitude, positioning_rounding_places)

    from pvgis.api.surface.mounting import MountingType, TrackingType

    mounting = dictionary.get(MOUNTING_COLUMN_NAME)
    tracking_type = dictionary.get(TRACKING_TYPE_COLUMN_NAME)
    is_tracking = mounting == MountingType.tracking.value or (
        mounting == MountingType.tracking
    )
    include_axis_tilt = tracking_type in {
        TrackingType.vertical.value,
        TrackingType.inclined.value,
        TrackingType.vertical,
        TrackingType.inclined,
    }

    if is_tracking:
        from pvgis.cli.formatting import format_mounting_or_tracking_label

        position_table = build_position_table(
            tracking=True, include_axis_tilt=include_axis_tilt
        )
        row = [
            f"{latitude}",
            f"{longitude}",
            f"{elevation}",
            format_mounting_or_tracking_label(mounting),
            format_mounting_or_tracking_label(tracking_type),
        ]
        if include_axis_tilt:
            axis_tilt = dictionary.get(AXIS_TILT_COLUMN_NAME)
            if axis_tilt is not None:
                axis_tilt = round_float_values(
                    axis_tilt, positioning_rounding_places
                )
            row.append(f"{axis_tilt}")
        position_table.add_row(*row)
    else:
        surface_orientation = dictionary.get(SURFACE_ORIENTATION_COLUMN_NAME)
        if surface_orientation is not None:
            surface_orientation = round_float_values(
                surface_orientation, positioning_rounding_places
            )

        surface_tilt = dictionary.get(SURFACE_TILT_COLUMN_NAME)
        if surface_tilt is not None:
            surface_tilt = round_float_values(
                surface_tilt, positioning_rounding_places
            )

        position_table = build_position_table()
        position_table.add_row(
            f"{latitude}",
            f"{longitude}",
            f"{elevation}",
            f"{surface_orientation}",
            f"{surface_tilt}",
        )
    position_panel = build_position_panel(position_table)

    timing_algorithm = dictionary.get(TIMING_ALGORITHM_COLUMN_NAME)
    position_algorithm = dictionary.get(POSITIONING_ALGORITHM_COLUMN_NAME)
    incidence_algorithm = dictionary.get(INCIDENCE_ALGORITHM_COLUMN_NAME)
    azimuth_origin = dictionary.get(AZIMUTH_ORIGIN_COLUMN_NAME)
    incidence_angle_definition = dictionary.get(INCIDENCE_DEFINITION)
    shading_algorithm = dictionary.get(SHADING_ALGORITHM_COLUMN_NAME)
    algorithmic_metadata_panel = None
    if all(
        [
            timing_algorithm,
            position_algorithm,
            incidence_algorithm,
            azimuth_origin,
            incidence_angle_definition,
        ]
    ):
        algorithmic_metadata_table = build_algorithmic_metadata_table()
        algorithmic_metadata_table.add_row(
            f"{timing_algorithm}",
            f"{position_algorithm}",
            f"{azimuth_origin}",
            f"{incidence_angle_definition}, {incidence_algorithm}",
            f"{shading_algorithm}",
        )
        algorithmic_metadata_panel = build_algorithmic_metadata_panel(
            algorithmic_metadata_table
        )

    time_table = build_time_table(include_time_offset=True)
    time_step_frequency, time_step_frequency_label = resolve_frequency_from_data(
        timestamps, dictionary
    )
    time_table.add_row(
        str(timestamps.strftime("%Y-%m-%d %H:%M").values[0]),
        format_time_frequency_display(time_step_frequency, time_step_frequency_label),
        str(timestamps.strftime("%Y-%m-%d %H:%M").values[-1]),
        str(timezone),
        format_time_offset_hours(time_offset_hours),
    )
    time_panel = build_time_panel(time_table)

    technology_name_and_type = dictionary.get(TECHNOLOGY_COLUMN_NAME)
    if technology_name_and_type:
        technology_parts = str(technology_name_and_type).split(":", 1)
        photovoltaic_module = technology_parts[0]
        mount_type = technology_parts[1] if len(technology_parts) > 1 else None
    else:
        photovoltaic_module, mount_type = None, None
    photovoltaic_module_type = dictionary.get(PHOTOVOLTAIC_MODULE_TYPE_NAME)
    peak_power = dictionary.get(PEAK_POWER_COLUMN_NAME)
    peak_power_unit = dictionary.get(PEAK_POWER_UNIT_NAME) or ""

    photovoltaic_module_table = build_photovoltaic_module_table()
    photovoltaic_module_table.add_row(
        photovoltaic_module,
        f"[green]{peak_power}[/green] {peak_power_unit}".rstrip(),
        f"[yellow]{photovoltaic_module_type}[/yellow]",
        f"{mount_type}" if mount_type is not None else "",
    )
    photovoltaic_module_panel = build_photovoltaic_module_panel(photovoltaic_module_table)

    photovoltaic_module_columns = Columns(
        [position_panel, time_panel, photovoltaic_module_panel],
        padding=3,
    )

    fingerprint_value = dictionary.get(FINGERPRINT_COLUMN_NAME) if fingerprint else None
    version_and_fingerprint_columns = build_version_and_fingerprint_columns(
        version=version,
        fingerprint=fingerprint_value,
    )

    group = Group(
        *[
            panel
            for panel in [
                photovoltaic_module_columns,
                performance_panel,
                algorithmic_metadata_panel,
                version_and_fingerprint_columns,
            ]
            if panel is not None
        ]
    )
    Console().print(group)
