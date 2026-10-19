import numpy
from pandas import DatetimeIndex
from rich.box import SIMPLE_HEAD
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
import calendar
from pvgis.api.statistics.fields import (
    COUNT_STAT_NAME,
    END_STAT_NAME,
    INDEX_OF_MAXIMUM_STAT_NAME,
    INDEX_OF_MINIMUM_STAT_NAME,
    START_STAT_NAME,
    TIME_OF_MAXIMUM_STAT_NAME,
    TIME_OF_MINIMUM_STAT_NAME,
)
from pvgis.core.labels import get_display_statistic_name
from pvgis.api.statistics.xarray import calculate_series_statistics
from pvgis.constants import VERBOSE_LEVEL_DEFAULT
from pvgis.constants import POWER_UNIT, ENERGY_UNIT, IRRADIANCE_UNIT


def add_statistic_row(table, key, value, rounding_places=None):
    if isinstance(value, dict):
        for k, v in value.items():
            if k == "value":
                if isinstance(v, numpy.ndarray):
                    output_value = v.tolist()
                    output_value = ", ".join(
                        [
                            (
                                str(round(v, rounding_places))
                                if rounding_places is not None
                                else str(v)
                            )
                            for v in output_value
                        ]
                    )
                else:
                    output_value = (
                        str(round(v, rounding_places))
                        if rounding_places is not None
                        else str(v)
                    )
            if k == "units":
                units = v
        table.add_row(get_display_statistic_name(key), str(output_value), units)
    else:
        if rounding_places is not None and isinstance(value, float):
            value = round(value, rounding_places)
        table.add_row(get_display_statistic_name(key), str(value))


def format_group_statistics(statistics, groupby_label):
    group_rows = []
    if groupby_label == "Yearly means":
        for year, value in enumerate(statistics.get(groupby_label, [])):
            group_rows.append((str(year), value))
    elif groupby_label == "Monthly means":
        for idx, value in enumerate(statistics.get(groupby_label, []), start=1):
            month_name = calendar.month_name[idx]
            group_rows.append((month_name, value))
    elif groupby_label == "Seasonal means":
        seasons = ["DJF", "MAM", "JJA", "SON"]
        for season, value in zip(seasons, statistics.get(groupby_label, [])):
            group_rows.append((season, value))
    elif groupby_label == "Weekly means":
        for week_number, value in enumerate(statistics.get(groupby_label, []), start=1):
            group_rows.append((f"Week {week_number}", value))
    elif (
        groupby_label == "Daily means"
    ):  # REVIEW-ME : We want Day-of-Year, not of-Month!
        for day_of_year, value in enumerate(statistics.get(groupby_label, []), start=1):
            group_rows.append((f"Day {day_of_year}", value))
    group_rows.append(["", ""])  # --%<--- Separate ------------------

    return group_rows


def print_series_statistics(
    timestamps: DatetimeIndex,
    data_array: numpy.ndarray,
    data_units: str = POWER_UNIT,
    energy_array: numpy.ndarray | None = None,
    energy_units: str = ENERGY_UNIT,
    irradiance_array: numpy.ndarray | None = None,
    irradiance_units: str = IRRADIANCE_UNIT,
    title: str = "Time series",
    groupby: str | None = None,
    monthly_overview: bool = False,
    rounding_places: int | None = None,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
    return_panel: bool = False,
) -> None | Panel:
    """ """
    rename_monthly_output_rows = {
        "Sum of Group Means": "Yearly PV energy",
        "Sum of Global Inclined Irradiance": "Yearly in-plane irradiance",
    }
    if groupby and groupby.lower() == "monthly":
        monthly_overview = True

    table = Table(
        title=title,
        show_header=True,
        header_style="bold magenta",
        row_styles=["none", "dim"],
        box=SIMPLE_HEAD,
        highlight=True,
    )

    # Compute statistics
    if monthly_overview:  # typical overview !
        table.add_column(
            "Statistic", justify="right", style="bright_blue", no_wrap=True
        )
        table.add_column("Value", style="cyan")
        # get monthly mean values
        statistics = calculate_series_statistics(
            data_array=data_array,
            energy_array=energy_array,
            timestamps=timestamps,
            groupby="M",
            irradiance_array=irradiance_array,
            data_units=data_units,
            energy_units=energy_units,
            irradiance_units=irradiance_units,
        )
    else:
        table.add_column("Statistic", justify="right", style="magenta", no_wrap=True)
        table.add_column("Value", style="cyan")
        statistics = calculate_series_statistics(
            data_array=data_array,
            energy_array=energy_array,
            timestamps=timestamps,
            groupby=groupby,
            irradiance_array=irradiance_array,
            data_units=data_units,
            energy_units=energy_units,
            irradiance_units=irradiance_units,
        )

    # Basic Metadata
    basic_metadata = (
        [START_STAT_NAME, END_STAT_NAME, COUNT_STAT_NAME]
        if not monthly_overview
        else [START_STAT_NAME, END_STAT_NAME]
    )
    for key in basic_metadata:
        if key in statistics:
            add_statistic_row(table, key, statistics[key])

    table.add_row("", "")

    # Groups by
    time_groupings = [
        "Yearly means",
        "Seasonal means",
        "Monthly means",
        "Weekly means",
        "Daily means",
        "Hourly means",
        f"{groupby} means" if groupby else None,  # do not print custom frequency means
    ]

    if monthly_overview:
        monthly_metadata = [
            "Summary of Group Means",
            "Irradiance",
            f"Summary of Global Inclined Irradiance",
        ]

    # Add statistics
    for key, value in statistics.items():
        if not monthly_overview:
            if key not in basic_metadata and key not in time_groupings:
                add_statistic_row(table, key, value, rounding_places)
        else:
            if key in monthly_metadata and key not in basic_metadata:
                display_key = rename_monthly_output_rows.get(key, key)
                add_statistic_row(table, display_key, value, rounding_places)

    table.add_row("", "")  # --%<--- Separate --------------------------------

    # Process Groups with Helper
    custom_frequency_label = (
        f"{groupby} means" if groupby and groupby not in time_groupings else None
    )
    for group in time_groupings:
        if group in statistics:
            group_rows = format_group_statistics(statistics, group)
            for name, value in group_rows:
                add_statistic_row(table, name, value)

    # Custom frequency group
    if custom_frequency_label and custom_frequency_label in statistics:
        custom_freq_data = statistics[custom_frequency_label]
        for period_count, value in enumerate(custom_freq_data, start=1):
            add_statistic_row(
                table=table,
                key=f"{groupby} Period {period_count}",
                value=value,
                rounding_places=rounding_places,
            )

    # Index of items
    index_metadata = (
        [
            TIME_OF_MINIMUM_STAT_NAME,
            INDEX_OF_MINIMUM_STAT_NAME,
            TIME_OF_MAXIMUM_STAT_NAME,
            INDEX_OF_MAXIMUM_STAT_NAME,
        ]
        if not monthly_overview
        else []
    )
    for key in index_metadata:
        if key in statistics:
            add_statistic_row(
                table=table,
                key=key,
                value=statistics[key],
            )

    # Create and display Panel with Table
    panel = Panel(table, title="Statistics", expand=False)
    if return_panel:
        return panel
    console = Console()
    console.print(panel)
    return None
