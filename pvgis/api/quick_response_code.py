import calendar
from datetime import datetime
from enum import Enum

import numpy
import qrcode
from pandas import DatetimeIndex
from PIL.Image import Image

from pvgis import SurfaceOrientation
from pvgis import SurfaceTilt
from pvgis.api.statistics.pandas import (
    calculate_mean_of_series_per_time_unit,
)
from pvgis.core.arrays import create_array
from pvgis.api.utilities.conversions import round_float_values
from pvgis.constants import (
    ARRAY_BACKEND_DEFAULT,
    BATTERY_PERFORMANCE_COLUMN_NAME,
    DATA_TYPE_DEFAULT,
    ENERGY_CAPACITY_COLUMN_NAME,
    FINGERPRINT_COLUMN_NAME,
    GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
    IRRADIANCE_UNIT,
    PHOTOVOLTAIC_POWER_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_NAME,
    PHOTOVOLTAIC_POWER_UNIT,
    PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
    ROUNDING_PLACES_DEFAULT,
    SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_TILT_COLUMN_NAME,
    SYSTEM_EFFICIENCY_COLUMN_NAME,
    SURFACE_ORIENTATION_NAME,
    SURFACE_TILT_NAME,
)


class QuickResponseCode(str, Enum):
    Base64 = "Base64"
    Image = "Image"
    NoneValue = "None"


def generate_quick_response_code(
    dictionary: dict,
    longitude: float,
    latitude: float,
    elevation: float | None = None,
    surface_orientation: bool = True,
    surface_tilt: bool = True,
    timestamps: DatetimeIndex = DatetimeIndex([datetime.now()]),
    rounding_places: int = ROUNDING_PLACES_DEFAULT,
    dtype: str = DATA_TYPE_DEFAULT,
    array_backend: str = ARRAY_BACKEND_DEFAULT,
    output_type: QuickResponseCode = QuickResponseCode.Base64,
) -> str | Image | None:
    """
    QUICK_RESPONSE_CODE_MOCKUP = "Position: 45.812 8.628, Elevation: 214,
    Orientation: 180, Tilt: 0, Start: 2005-01-01, End: 2020-12-31, Zone: UTC,
    In-Plane Irradiance: 22735.7㎾/m², PV Power: 17494.6 Wh, Loss: -5241.1
    ㎾/m², Time of Min: 2005-01-01T00:00, Time of Max: 2006-05-30T11:00, Data
    sources: Irradiance: SARAH2 xxxx, Temperature & Wind Speed: ERA5 xxxx,
    Spectral factor: PVGIS 2013, Power Model: Huld 2011, Positioning: NOAA Solar Geometry Equations, Incidence angle: Iqbal 1992, Fingerprint: e9bed6970bc502ae912bdbaf792ef694e449063d4bb6ccd77ab9621a045cbf26"
    """
    # Get float values from dictionary
    surface_orientation = dictionary.get(SURFACE_ORIENTATION_COLUMN_NAME, "")
    surface_tilt = dictionary.get(SURFACE_TILT_COLUMN_NAME, "")
    # Get the "frequency" from the timestamps

    time_groupings = {
        "YE": "year",
        "S": "season",
        "ME": "month",
        "W": "week",
        "D": "day",
        "3h": "3-hours",
        "3H": "3-hours",
        "h": "hour",
        "H": "hour",
    }
    data_time_groupings = {
        "YE": "Yearly",
        "S": "Seasonal",
        "ME": "Monthly",
        "W": "Weekly",
        "D": "Daily",
        "3H": "3-Hourly",
        "H": "Hourly",
        "h": "Hourly",
        "Y": "Yearly",
        "M": "Monthly",
        "Unknown": "Unknown data frequency",
    }
    # NOTE Calculate frequency first to use as fallback for data_frequency
    # and to avoid using undefined variable on line 98
    if timestamps.year.unique().size > 1:
        frequency = "YE"
    elif timestamps.month.unique().size > 1:
        frequency = "ME"
    elif len(timestamps) > 1 and timestamps.isocalendar().week.nunique() > 1:
        frequency = "W"
    elif timestamps.day.unique().size > 1:
        frequency = "D"
    elif timestamps.hour.unique().size < 24:
        frequency = "h"
    else:
        frequency = "3h"

    # Get data_frequency from timestamps, with fallback to calculated frequency
    data_frequency = timestamps.freqstr
    if data_frequency is None:
        data_frequency = timestamps.inferred_freq

    # NOTE if is still None for some reason add data frequency as unknown.
    if data_frequency not in data_time_groupings:
        data_frequency = "Unknown"

    # In order to avoid unbound errors we pre-define `_series` objects
    array_parameters = {
        "shape": timestamps.shape,
        "dtype": dtype,
        "init_method": "zeros",
        "backend": array_backend,
    }  # Borrow shape from timestamps

    # Process series
    inclined_irradiance_series = dictionary.get(
        GLOBAL_INCLINED_IRRADIANCE_BEFORE_REFLECTIVITY_COLUMN_NAME,
        create_array(**array_parameters),
    )
    inclined_irradiance_mean = calculate_mean_of_series_per_time_unit(
        inclined_irradiance_series,
        timestamps=timestamps,
        frequency=frequency,
    )
    photovoltaic_power_without_system_loss_series = dictionary.get(
        PHOTOVOLTAIC_POWER_WITHOUT_SYSTEM_LOSS_COLUMN_NAME,
        create_array(**array_parameters),
    )

    photovoltaic_power_without_system_loss_mean = (
        calculate_mean_of_series_per_time_unit(
            photovoltaic_power_without_system_loss_series,
            timestamps=timestamps,
            frequency=frequency,
        )
    )
    photovoltaic_power_series = dictionary.get(
        PHOTOVOLTAIC_POWER_COLUMN_NAME, create_array(**array_parameters)
    )
    photovoltaic_power_mean = calculate_mean_of_series_per_time_unit(
        photovoltaic_power_series,
        timestamps=timestamps,
        frequency=frequency,
    )
    system_efficiency_series = dictionary.get(
        SYSTEM_EFFICIENCY_COLUMN_NAME, create_array(**array_parameters)
    )
    system_efficiency = numpy.nanmedian(system_efficiency_series).astype(dtype)

    system_efficiency_change_mean = (
        photovoltaic_power_without_system_loss_mean * system_efficiency
        - photovoltaic_power_without_system_loss_mean
    ).item()

    # Build output string
    data = ""
    data += "Latitude " + str(round_float_values(latitude, rounding_places)) + ", "
    data += "Longitude " + str(round_float_values(longitude, rounding_places)) + ", "
    data += "Elevation " + str(int(elevation)) + ",\n"
    if isinstance(surface_orientation, list):
        data += (
            "Orientation "
            + ",".join(
                [
                    str(round_float_values(value, rounding_places))
                    for value in surface_orientation
                ]
            )
            + ", "
        )
    else:
        data += (
            "Orientation "
            + str(round_float_values(surface_orientation, rounding_places))
            + ", "
        )
    if isinstance(surface_tilt, list):
        data += (
            "Tilt "
            + ",".join(
                [
                    str(round_float_values(value, rounding_places))
                    for value in surface_tilt
                ]
            )
            + ", "
        )
    else:
        data += "Tilt " + str(round_float_values(surface_tilt, rounding_places)) + ", "
    data += "Start " + str(timestamps[0].strftime("%Y-%m-%d %H:%M")) + ", "
    data += "End " + str(timestamps[-1].strftime("%Y-%m-%d %H:%M")) + ",\n"
    data += (
        f"{data_time_groupings[data_frequency]} irradiance mean per {time_groupings[frequency]}: "
        + str(round_float_values(inclined_irradiance_mean, 1))
        + f" {IRRADIANCE_UNIT}, "
    )
    data += (
        f"{data_time_groupings[data_frequency]} power mean per {time_groupings[frequency]}: "
        + str(round_float_values(photovoltaic_power_mean, 1))
        + f" {PHOTOVOLTAIC_POWER_UNIT}, "
    )
    data += (
        f"{data_time_groupings[data_frequency]} loss mean per {time_groupings[frequency]}: "
        + str(round_float_values(system_efficiency_change_mean, 1))
        + f" {IRRADIANCE_UNIT},\n"
    )

    battery_performance = dictionary.get(BATTERY_PERFORMANCE_COLUMN_NAME)
    if isinstance(battery_performance, dict):
        capacity = dictionary.get(ENERGY_CAPACITY_COLUMN_NAME)
        battery_model = dictionary.get("battery_model")
        battery_type = dictionary.get("battery_type")
        photovoltaic_model = dictionary.get("photovoltaic_model")
        data += "Battery performance:\n"
        if capacity is not None:
            data += (
                "Capacity "
                + str(round_float_values(float(capacity), rounding_places))
                + " Wh"
            )
            extras = [
                label
                for label in (battery_model, battery_type, photovoltaic_model)
                if label
            ]
            if extras:
                data += " (" + ", ".join(str(label) for label in extras) + ")"
            data += ",\n"
        data += (
            "Days counted "
            + str(int(battery_performance.get("days", 0)))
            + ", Days full "
            + str(
                round_float_values(
                    battery_performance.get("days_full_percentage", 0.0), 1
                )
            )
            + " %, Days empty "
            + str(
                round_float_values(
                    battery_performance.get("days_empty_percentage", 0.0), 1
                )
            )
            + " %,\n"
        )
        data += (
            "Avg energy kept "
            + str(
                round_float_values(
                    battery_performance.get("energy_used_wh_per_day", 0.0), 1
                )
            )
            + " Wh/day, Avg "
            + PHOTOVOLTAIC_POWER_NAME
            + " "
            + str(
                round_float_values(
                    battery_performance.get("energy_produced_wh_per_day", 0.0), 1
                )
            )
            + " Wh/day,\n"
        )
        data += (
            "Avg surplus dumped when full "
            + str(
                round_float_values(
                    battery_performance.get("energy_lost_wh_per_full_day", 0.0), 1
                )
            )
            + " Wh/day, Avg energy missing when empty "
            + str(
                round_float_values(
                    battery_performance.get(
                        "energy_missing_wh_per_empty_day", 0.0
                    ),
                    1,
                )
            )
            + " Wh/day,\n"
        )
        data += (
            "Share of production dumped "
            + str(
                round_float_values(
                    battery_performance.get(
                        "energy_lost_percentage_of_production", 0.0
                    ),
                    1,
                )
            )
            + " %,\n"
        )

    fingerprint = dictionary.get(FINGERPRINT_COLUMN_NAME)
    if fingerprint is not None:
        data += "Fingerprint " + str(fingerprint) + ", "

    from pvgis._version import __version__

    data += f"PVGIS v6 ({__version__})"

    return _encode_quick_response_code(data, output_type=output_type)


def generate_quick_response_code_tmy(
    source_years,
    longitude: float,
    latitude: float,
    elevation: float | None = None,
    weighting_scheme: str | None = None,
    algorithm: str | None = None,
    fingerprint: str | None = None,
    rounding_places: int = ROUNDING_PLACES_DEFAULT,
    output_type: QuickResponseCode = QuickResponseCode.Base64,
) -> str | Image | None:
    """Generate a QR code summarising a TMY selection.

    Encodes location, the twelve typical months with their source years,
    weighting scheme, Finkelstein-Schafer algorithm, optional fingerprint,
    and PVGIS version — not the full hourly TMY series.
    """
    from pvgis._version import __version__

    lines = [
        "Typical Meteorological Year (TMY)",
        f"Latitude: {round_float_values(latitude, rounding_places)}",
        f"Longitude: {round_float_values(longitude, rounding_places)}",
    ]
    if elevation is not None:
        lines.append(f"Elevation: {int(elevation)}")

    lines.append("Typical months:")
    for month in source_years.month.values:
        year = int(source_years.sel(month=month).values)
        lines.append(f"  {calendar.month_name[int(month)]}: {year}")

    if weighting_scheme is not None:
        lines.append(f"Weighting scheme: {weighting_scheme}")
    if algorithm is not None:
        lines.append(f"Algorithm: {algorithm}")
    if fingerprint is not None:
        lines.append(f"Fingerprint: {fingerprint}")
    lines.append(f"PVGIS v6 ({__version__})")

    return _encode_quick_response_code("\n".join(lines), output_type=output_type)


def _encode_quick_response_code(
    data: str,
    output_type: QuickResponseCode = QuickResponseCode.Base64,
) -> str | Image | None:
    """Build a QR code from a payload string."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)

    if output_type == QuickResponseCode.Image:
        return qr  # needs to .make_image()

    if output_type == QuickResponseCode.Base64:
        import base64
        from io import BytesIO

        image = qr.make_image()
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        image_bytes = buffer.getvalue()
        image_base64 = base64.b64encode(image_bytes).decode("utf-8")
        return image_base64

    return None


def generate_quick_response_code_optimal_surface_position(
    dictionary: dict,
    longitude: float,
    latitude: float,
    elevation: float | None = None,
    surface_orientation: float | SurfaceOrientation | None = None,
    surface_tilt: float | SurfaceTilt | None = None,
    timestamps: DatetimeIndex = DatetimeIndex([datetime.now()]),
    rounding_places: int = ROUNDING_PLACES_DEFAULT,
    output_type: QuickResponseCode = QuickResponseCode.Base64,
) -> str | Image | None:
    """
    Generates a quick response code (QR code) containing information about
    the optimal surface position for photovoltaic performance.

    This function creates a QR code based on the provided geographical and
    photovoltaic data. It includes information such as latitude, longitude,
    elevation, optimal orientation and tilt, timestamps, mean photovoltaic
    power, and fingerprint. The output can be in Base64 format or as an
    image object.

    Args:
        dictionary (dict): A dictionary containing photovoltaic data.
        longitude (float): The longitude of the location.
        latitude (float): The latitude of the location.
        elevation (float | None, optional): The elevation of the location.
        surface_orientation (float | SurfaceOrientation | None, optional):
            The surface orientation value or object.
        surface_tilt (float | SurfaceTilt | None, optional): The surface
            tilt value or object.
        timestamps (DatetimeIndex, optional): A pandas DatetimeIndex of
            timestamps. Defaults to the current datetime.
        rounding_places (int, optional): Number of decimal places for
            rounding. Defaults to ROUNDING_PLACES_DEFAULT.
        output_type (QuickResponseCode, optional): The type of QR code to
            output. Defaults to QuickResponseCode.Base64.

    Returns:
        str | Image | None: The QR code as a Base64 string, an image object,
        or None if the output type is not recognized.
    """
    # Get float values from dictionary
    surface_orientation = dictionary.get(SURFACE_ORIENTATION_NAME, "")
    surface_tilt = dictionary.get(SURFACE_TILT_NAME, "")

    # Build output string
    data = ""
    data += "Latitude " + str(round_float_values(latitude, rounding_places)) + ", "
    data += "Longitude " + str(round_float_values(longitude, rounding_places)) + ", "
    # data += 'Elevation ' + str(round_float_values(elevation, 0)) + ', '
    if elevation is not None:
        data += "Elevation " + str(int(elevation)) + ",\n"

    if surface_orientation.optimal:
        data += (
            "Optimal Orientation "
            + str(round_float_values(surface_orientation.value, rounding_places))
            + ", "
        )
    else:
        data += (
            "Orientation "
            + str(round_float_values(surface_orientation.value, rounding_places))
            + ", "
        )

    if surface_tilt.optimal:
        data += (
            "Optimal Tilt "
            + str(round_float_values(surface_tilt.value, rounding_places))
            + ", "
        )
    else:
        data += (
            "Tilt "
            + str(round_float_values(surface_tilt.value, rounding_places))
            + ", "
        )

    data += "Start " + str(timestamps[0].strftime("%Y-%m-%d %H:%M")) + ", "
    data += "End " + str(timestamps[-1].strftime("%Y-%m-%d %H:%M")) + ",\n"
    data += "Fingerprint " + dictionary.get(FINGERPRINT_COLUMN_NAME, None) + ", "

    from pvgis._version import __version__

    data += f"PVGIS v6 ({__version__})"

    return _encode_quick_response_code(data, output_type=output_type)
