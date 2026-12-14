from datetime import datetime

from pandas import DatetimeIndex
from rich import print

from pvgis.api.quick_response_code import (
    QuickResponseCode,
    generate_quick_response_code,
    generate_quick_response_code_optimal_surface_position,
    generate_quick_response_code_tracked_surface_position,
    generate_quick_response_code_tmy,
)
from pvgis.constants import (
    ARRAY_BACKEND_DEFAULT,
    DATA_TYPE_DEFAULT,
    ROUNDING_PLACES_DEFAULT,
)


def print_quick_response_code(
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
    optimal_surface_position: bool = False,
    tracked_surface_position: bool = False,
    timezone=None,
    output_type: QuickResponseCode = QuickResponseCode.Base64,
) -> None:
    """ """

    if tracked_surface_position:
        quick_response_code = generate_quick_response_code_tracked_surface_position(
            dictionary=dictionary,
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            timestamps=timestamps,
            rounding_places=rounding_places,
            timezone=timezone,
            output_type=output_type,
        )
    elif optimal_surface_position:
        quick_response_code = generate_quick_response_code_optimal_surface_position(
            dictionary=dictionary,
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=True,
            surface_tilt=True,
            timestamps=timestamps,
            rounding_places=ROUNDING_PLACES_DEFAULT,
            output_type=output_type,
        )
    else:
        quick_response_code = generate_quick_response_code(
            dictionary=dictionary,
            longitude=longitude,
            latitude=latitude,
            elevation=elevation,
            surface_orientation=True,
            surface_tilt=True,
            timestamps=timestamps,
            rounding_places=ROUNDING_PLACES_DEFAULT,
            output_type=output_type,
        )

    _print_encoded_quick_response_code(quick_response_code, output_type=output_type)


def print_quick_response_code_tmy(
    source_years,
    longitude: float,
    latitude: float,
    elevation: float | None = None,
    weighting_scheme: str | None = None,
    algorithm: str | None = None,
    fingerprint: str | None = None,
    rounding_places: int = ROUNDING_PLACES_DEFAULT,
    output_type: QuickResponseCode = QuickResponseCode.Base64,
) -> None:
    """Print a QR code for a TMY typical-month selection."""
    quick_response_code = generate_quick_response_code_tmy(
        source_years=source_years,
        longitude=longitude,
        latitude=latitude,
        elevation=elevation,
        weighting_scheme=weighting_scheme,
        algorithm=algorithm,
        fingerprint=fingerprint,
        rounding_places=rounding_places,
        output_type=output_type,
    )
    _print_encoded_quick_response_code(quick_response_code, output_type=output_type)


def _print_encoded_quick_response_code(
    quick_response_code,
    output_type: QuickResponseCode = QuickResponseCode.Base64,
) -> None:
    if output_type == QuickResponseCode.Base64:
        print(quick_response_code)
    elif output_type == QuickResponseCode.Image:
        quick_response_code.print_ascii()
