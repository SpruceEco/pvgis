from typing import Dict, List
from pandas import DatetimeIndex
from xarray import DataArray
from xarray import infer_freq
from scipy.stats import mode
import numpy
from pvgis.api.performance.helpers import kilofy_value_unit_pairs
from pvgis.api.statistics.fields import (
    AVERAGE_TEMPERATURE_PER_MONTH_STAT_NAME,
    AVERAGE_TEMPERATURE_STAT_NAME,
    COUNT_STAT_NAME,
    END_STAT_NAME,
    INDEX_OF_MAXIMUM_STAT_NAME,
    INDEX_OF_MINIMUM_STAT_NAME,
    LATITUDE_OF_MAXIMUM_STAT_NAME,
    LONGITUDE_OF_MAXIMUM_STAT_NAME,
    MAXIMUM_STAT_NAME,
    MEAN_STAT_NAME,
    MEDIAN_STAT_NAME,
    MINIMUM_STAT_NAME,
    MODE_STAT_NAME,
    MONTHLY_ENERGY_STANDARD_DEVIATION_STAT_NAME,
    MONTHLY_ENERGY_SUMMARY_STAT_NAME,
    MONTHLY_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_SUMMARY_STAT_NAME,
    PERCENTILE_25TH_STAT_NAME,
    STANDARD_DEVIATION_STAT_NAME,
    START_STAT_NAME,
    SUM_STAT_NAME,
    TIME_OF_MAXIMUM_STAT_NAME,
    TIME_OF_MINIMUM_STAT_NAME,
    VARIANCE_STAT_NAME,
    YEARLY_AVERAGE_ENERGY_STAT_NAME,
    YEARLY_AVERAGE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_STAT_NAME,
    YEAR_TO_YEAR_ENERGY_VARIABILITY_STAT_NAME,
    grouped_energy_means_key,
    grouped_energy_summary_key,
    grouped_irradiance_means_key,
    grouped_irradiance_summary_key,
    grouped_resample_energy_summary_key,
    grouped_resample_irradiance_means_key,
    grouped_resample_irradiance_summary_key,
    grouped_resample_key,
    make_grouped_stat_display_name,
)
from pvgis.constants import (
    ENERGY_UNIT,
    ENERGY_PER_PEAK_POWER_UNIT,
    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    SPECTRAL_FACTOR_COLUMN_NAME,
)


TIME_GROUPINGS = {
    "Y": ("year", "year"),
    "YE": ("year", "year"),
    "S": ("season", "season"),
    "M": ("month", "month"),
    "ME": ("month", "month"),
    "W": ("1W", "week"),
    "D": ("1D", "day"),
    "H": ("hour", "hour"),
    "h": ("hour", "hour"),
}

FREQUENCY_LABELS = {
    "y": "Yearly",
    "s": "Seasonal",
    "m": "Monthly",
    "w": "Weekly",
    "d": "Daily",
    "h": "Hourly",
    "Unknown": "Unknown frequency",
}


def safe_nanargmin(data_array):
    try:
        return numpy.nanargmin(data_array)
    except ValueError:  # all-NaN slice
        return numpy.nan


def safe_nanargmax(data_array):
    try:
        return numpy.nanargmax(data_array)
    except ValueError:  # all-NaN slice
        return numpy.nan


def generate_performance_statistics(
    energy_xarray: DataArray | None = None,
    irradiance_xarray: DataArray | None = None,
    temperature_xarray: DataArray | None = None,
) -> dict:
    """ """
    statistics_container = {
        "Energy": lambda: (
            {
                YEARLY_AVERAGE_ENERGY_STAT_NAME: {
                    "value": energy_xarray.sum(skipna=True).values
                    / len(energy_xarray.groupby("time.year").groups),
                    "units": energy_xarray.attrs["units"],
                    "comment": "Using peak power",
                },
                MONTHLY_ENERGY_SUMMARY_STAT_NAME: {
                    "value": energy_xarray.groupby("time.month").sum(skipna=True).values
                    / len(energy_xarray.groupby("time.year").groups),
                    "units": energy_xarray.attrs["units"],
                    "comment": "Using peak power",
                },
                MONTHLY_ENERGY_STANDARD_DEVIATION_STAT_NAME: {
                    "value": energy_xarray.groupby(["time.year", "time.month"])
                    .sum(dim="time", skipna=True)
                    .std(dim="year", skipna=True)
                    .values,
                    "units": energy_xarray.attrs["units"],
                    "comment": "Using peak power",
                },
                YEAR_TO_YEAR_ENERGY_VARIABILITY_STAT_NAME: {
                    "value": energy_xarray.groupby("time.year")
                    .sum(skipna=True)
                    .std(skipna=True)
                    .item(),
                    "units": energy_xarray.attrs["units"],
                    "comment": "Using peak power",
                },
            }
            if energy_xarray is not None
            else {}
        ),
        "Irradiance": lambda: (
            {
                YEARLY_AVERAGE_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_STAT_NAME: {
                    "value": irradiance_xarray.sum(skipna=True).values
                    / len(irradiance_xarray.groupby("time.year").groups),
                    "units": irradiance_xarray.attrs["units"],
                },
                MONTHLY_GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_SUMMARY_STAT_NAME: {
                    "value": irradiance_xarray.groupby("time.month")
                    .sum(skipna=True)
                    .values
                    / len(irradiance_xarray.groupby("time.year").groups),
                    "units": irradiance_xarray.attrs["units"],
                },
            }
            if irradiance_xarray is not None
            else {}
        ),
        "Temperature": lambda: (
            {
                AVERAGE_TEMPERATURE_STAT_NAME: {
                    "value": temperature_xarray.mean(skipna=True).item(),
                    "units": temperature_xarray.attrs["units"],
                },
                AVERAGE_TEMPERATURE_PER_MONTH_STAT_NAME: {
                    "value": temperature_xarray.groupby("time.month")
                    .mean(skipna=True)
                    .values,
                    "units": temperature_xarray.attrs["units"],
                },
            }
            if temperature_xarray is not None
            else {}
        ),
    }

    statistics = {}
    for _, func in statistics_container.items():
        statistics.update(func())

    return statistics


def generate_series_statistics(
    data_xarray: DataArray,
) -> dict:
    """ """
    statistics_container = {
        "Basic": lambda: {
            START_STAT_NAME: data_xarray.time.values[0],
            END_STAT_NAME: data_xarray.time.values[-1],
            COUNT_STAT_NAME: data_xarray.count().item(),
            MINIMUM_STAT_NAME: {
                "value": data_xarray.min(skipna=True).item(),
                "units": data_xarray.attrs["units"],
            },
            MEAN_STAT_NAME: {
                "value": data_xarray.mean(skipna=True).item(),
                "units": data_xarray.attrs["units"],
            },
            MAXIMUM_STAT_NAME: {
                "value": data_xarray.max(skipna=True).item(),
                "units": data_xarray.attrs["units"],
            },
            SUM_STAT_NAME: {
                "value": data_xarray.sum(skipna=True).item(),
                "units": data_xarray.attrs["units"],
            },
        },
        "Extended": lambda: {
            PERCENTILE_25TH_STAT_NAME: numpy.nanpercentile(data_xarray.values, 25),
            MEDIAN_STAT_NAME: {
                "value": data_xarray.median(skipna=True).item(),
                "units": data_xarray.attrs["units"],
            },
            MODE_STAT_NAME: {
                "value": mode(data_xarray.values.flatten())[0],
                "units": data_xarray.attrs["units"],
            },
            VARIANCE_STAT_NAME: {
                "value": data_xarray.var(skipna=True).item(),
                "units": data_xarray.attrs["units"],
            },
            STANDARD_DEVIATION_STAT_NAME: {
                "value": data_xarray.std(skipna=True).item(),
                "units": data_xarray.attrs["units"],
            },
        },  # if verbose > 1 else {},
        "Timestamps": lambda: {
            TIME_OF_MINIMUM_STAT_NAME: data_xarray.idxmin("time", skipna=True).values,
            INDEX_OF_MINIMUM_STAT_NAME: safe_nanargmin(data_xarray),
            TIME_OF_MAXIMUM_STAT_NAME: data_xarray.idxmax("time", skipna=True).values,
            INDEX_OF_MAXIMUM_STAT_NAME: safe_nanargmax(data_xarray),
        },  # if verbose > 2 else {},
        "Coordinates": lambda: (
            {
                LONGITUDE_OF_MAXIMUM_STAT_NAME: data_xarray.argmax(
                    "lon", skipna=True
                ).item(),
                LATITUDE_OF_MAXIMUM_STAT_NAME: data_xarray.argmax(
                    "lat", skipna=True
                ).item(),
            }
            if "longitude" in data_xarray.dims and "latitude" in data_xarray.dims
            else {}
        ),
    }

    statistics = {}
    for _, func in statistics_container.items():
        statistics.update(func())

    return statistics


def group_series_statistics(
    data_xarray: DataArray | None,
    irradiance_xarray: DataArray | None,
    statistics: dict,
    groupby: str | None = None,
):
    data_xarray_units = (
        data_xarray.attrs["units"] if data_xarray.attrs["units"] else "Unknown"
    )
    if irradiance_xarray is not None:
        irradiance_xarray_units = (
            irradiance_xarray.attrs["units"]
            if irradiance_xarray.attrs["units"]
            else "Unknown"
        )

    frequency = infer_freq(data_xarray.indexes["time"])  # type: ignore[index]
    if frequency is None:
        frequency = "Unknown"

    if groupby in TIME_GROUPINGS:
        xarray_frequency_key, group_label = TIME_GROUPINGS[groupby]
        frequency_label = FREQUENCY_LABELS[frequency]
        energy_means_key = grouped_energy_means_key(frequency_label, group_label)
        energy_summary_key = grouped_energy_summary_key(frequency_label, group_label)
        make_grouped_stat_display_name(frequency_label, "energy", "means", group_label)
        make_grouped_stat_display_name(
            frequency_label, "energy", "summary", group_label
        )
        if groupby in ["Y", "YE", "M", "ME", "S", "h", "H"]:
            statistics[energy_means_key] = {
                "value": (
                    data_xarray.groupby(f"time.{xarray_frequency_key}").mean().values
                ),
                "units": data_xarray_units,
            }
            statistics[energy_summary_key] = {
                "value": data_xarray.groupby(f"time.{xarray_frequency_key}")
                .sum()
                .values,
                "units": data_xarray_units,
            }

            if irradiance_xarray is not None:
                irradiance_means_key = grouped_irradiance_means_key(
                    frequency_label, group_label
                )
                irradiance_summary_key = grouped_irradiance_summary_key(
                    frequency_label, group_label
                )
                make_grouped_stat_display_name(
                    frequency_label,
                    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                    "means",
                    group_label,
                )
                make_grouped_stat_display_name(
                    frequency_label,
                    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                    "summary",
                    group_label,
                )
                statistics[irradiance_means_key] = {
                    "value": (
                        irradiance_xarray.groupby(f"time.{xarray_frequency_key}")
                        .mean()
                        .values
                    ),
                    "units": irradiance_xarray_units,
                }
                statistics[irradiance_summary_key] = {
                    "value": irradiance_xarray.groupby(f"time.{xarray_frequency_key}")
                    .sum()
                    .values,
                    "units": irradiance_xarray_units,
                }

        else:
            statistics[energy_means_key] = {
                "value": (
                    data_xarray.resample(time=xarray_frequency_key).mean().values
                ),
                "units": data_xarray_units,
            }
            statistics[energy_summary_key] = {
                "value": data_xarray.resample(time=xarray_frequency_key).sum().values,
                "units": data_xarray_units,
            }

            if irradiance_xarray is not None:
                irradiance_means_key = grouped_irradiance_means_key(
                    frequency_label, group_label
                )
                irradiance_summary_key = grouped_irradiance_summary_key(
                    frequency_label, group_label
                )
                make_grouped_stat_display_name(
                    frequency_label,
                    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                    "means",
                    group_label,
                )
                make_grouped_stat_display_name(
                    frequency_label,
                    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
                    "summary",
                    group_label,
                )
                statistics[irradiance_means_key] = {
                    "value": (
                        irradiance_xarray.resample(time=xarray_frequency_key)
                        .mean()
                        .values
                    ),
                    "units": irradiance_xarray_units,
                }
                statistics[irradiance_summary_key] = {
                    "value": irradiance_xarray.resample(time=xarray_frequency_key)
                    .sum()
                    .values,
                    "units": irradiance_xarray_units,
                }
    else:
        frequency_label = FREQUENCY_LABELS[frequency]
        statistics[grouped_resample_key(frequency_label, groupby)] = {
            "value": data_xarray.resample(time=groupby).mean().values,
            "units": data_xarray_units,
        }
        statistics[grouped_resample_energy_summary_key(frequency_label, groupby)] = {
            "value": data_xarray.resample(time=groupby).sum().values,
            "units": data_xarray_units,
        }
        if irradiance_xarray is not None:
            statistics[
                grouped_resample_irradiance_means_key(frequency_label, groupby)
            ] = {
                "value": irradiance_xarray.resample(time=groupby).mean().values,
                "units": irradiance_xarray_units,
            }
            statistics[
                grouped_resample_irradiance_summary_key(frequency_label, groupby)
            ] = {
                "value": irradiance_xarray.resample(time=groupby).sum().values,
                "units": irradiance_xarray_units,
            }

    return statistics


def calculate_series_statistics(
    data_array: numpy.ndarray,
    energy_array: numpy.ndarray | None = None,
    irradiance_array: numpy.ndarray | None = None,
    data_units: str = ENERGY_PER_PEAK_POWER_UNIT,
    energy_units: str = ENERGY_UNIT,
    irradiance_units: str = "Wh/m²",
    temperature_array: numpy.ndarray | None = None,
    temperature_units: str = "C",
    timestamps: DatetimeIndex | None = None,
    groupby: str | None = None,
    kilofy_units: bool = True,
) -> dict:
    """ """
    if irradiance_array is not None:
        irradiance_xarray = DataArray(
            irradiance_array,
            coords=[("time", timestamps.tz_localize(None))],
            name="Irradiance series",
        )
        irradiance_xarray.attrs["units"] = irradiance_units
        irradiance_xarray.load()
    else:
        irradiance_xarray = None

    if temperature_array is not None:
        temperature_xarray = DataArray(
            temperature_array,
            coords=[("time", timestamps.tz_localize(None))],
            name="Temperature series",
        )
        temperature_xarray.attrs["units"] = temperature_units
        temperature_xarray.load()
    else:
        temperature_xarray = None

    data_xarray = DataArray(
        data_array,
        coords=[("time", timestamps.tz_localize(None))],
        name="Photovoltaic power series",
    )
    data_xarray.attrs["units"] = data_units
    data_xarray.load()

    if energy_array is not None:
        energy_xarray = DataArray(
            energy_array,
            coords=[("time", timestamps.tz_localize(None))],
            name="Energy series",
        )
        energy_xarray.attrs["units"] = energy_units
        energy_xarray.load()
    else:
        energy_xarray = None

    statistics = generate_performance_statistics(
        energy_xarray=energy_xarray,
        irradiance_xarray=irradiance_xarray,
        temperature_xarray=temperature_xarray,
    )
    data_statistics = generate_series_statistics(
        data_xarray=data_xarray,
    )
    statistics.update(data_statistics)

    if groupby is not None:
        statistics = group_series_statistics(
            data_xarray=data_xarray,
            irradiance_xarray=irradiance_xarray,
            statistics=statistics,
            groupby=groupby,
        )
    if kilofy_units:
        statistics = kilofy_value_unit_pairs(statistics)
    return statistics


def calculate_spectral_factor_statistics(
    spectral_factor: Dict,
    spectral_factor_model: List,
    photovoltaic_module_type: List,
    timestamps: DatetimeIndex,
    rounding_places: int | None = 3,
    groupby: str | None = None,
) -> dict:
    """
    Calculate statistics for the spectral factor data.

    Parameters
    ----------
    spectral_factor : Dict
        Dictionary containing spectral factor data.
    spectral_factor_model : List
        List of spectral factor models.
    photovoltaic_module_type : List
        List of photovoltaic module types.
    timestamps : DatetimeIndex
        Timestamps for the data series.
    rounding_places : int
        Decimal places for rounding.
    groupby : str
        Time grouping for statistics, e.g., 'Y', 'M', 'D', etc.

    Returns
    -------
    statistics : dict
        Dictionary with calculated statistics for each model and module type.
    """
    statistics = {}

    for model in spectral_factor_model:
        statistics[model.value] = {}

        for module_type in photovoltaic_module_type:
            # Extract spectral factor data for the model and module type
            spectral_factor_data = (
                spectral_factor.get(model)
                .get(module_type)
                .get(SPECTRAL_FACTOR_COLUMN_NAME)
            )

            if spectral_factor_data is not None:
                # Create an Xarray DataArray for the spectral factor data
                spectral_factor_xarray = DataArray(
                    spectral_factor_data,
                    coords=[("time", timestamps)],
                    name=f"{module_type.value} Spectral Mismatch",
                )
                spectral_factor_xarray.attrs["units"] = "W/m^2"
                spectral_factor_xarray.attrs["long_name"] = (
                    f"{module_type.value} Spectral Factor"
                )

                # Generate basic and extended statistics
                module_statistics = generate_series_statistics(
                    data_xarray=spectral_factor_xarray,
                )

                # Add time-grouped statistics (e.g., yearly, monthly) if requested
                if groupby is not None:
                    module_statistics = group_series_statistics(
                        data_xarray=spectral_factor_xarray,
                        irradiance_xarray=None,
                        statistics=module_statistics,
                        groupby=groupby,
                    )

                # Store the statistics for this combination of model and module type
                statistics[model.value][module_type.value] = module_statistics

    return statistics
