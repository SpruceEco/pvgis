from math import pi
from typing import List, Optional

import numpy as np
from pydantic import BaseModel, confloat, field_validator

from pvgis import SolarZenith
from pvgis.constants import DEGREES, RADIANS
from pvgis.api.position.models import SolarEvent


class BaseTimeEventModel(BaseModel):
    event: List[Optional[SolarEvent]] = [None]

    @field_validator("event", mode="before")
    @classmethod
    def validate_event(cls, v):
        if isinstance(v, (str, SolarEvent)) or v is None:
            v = [v]
        if v is None:
            return v

        normalized_events: List[Optional[SolarEvent]] = []
        for event in v:
            if event is None:
                normalized_events.append(None)
                continue
            if isinstance(event, SolarEvent):
                normalized_events.append(event)
                continue
            if isinstance(event, str):
                event_str = event.strip()
                matched = None
                # Accept enum names (e.g. "sunset") and enum values (e.g. "Sunset")
                for solar_event in SolarEvent:
                    if (
                        solar_event.name.lower() == event_str.lower()
                        or str(solar_event.value).lower() == event_str.lower()
                    ):
                        matched = solar_event
                        break
                if matched is not None:
                    normalized_events.append(matched)
                    continue

            raise ValueError(
                f"All items in `event` must be instances of {list(SolarEvent)} or None"
            )

        return normalized_events


class BaseTimeOutputUnitsModel(BaseModel):
    time_output_units: str | None = None

    @field_validator("time_output_units")
    @classmethod
    def validate_time_output_units(cls, v):
        valid_units = ["minutes", "seconds", "hours"]
        if v not in valid_units:
            raise ValueError(f"time_output_units must be one of {valid_units}")
        return v


class BaseAngleUnitsModel(BaseModel):
    angle_units: str

    @field_validator("angle_units")
    @classmethod
    def validate_angle_units(cls, v):
        valid_units = [RADIANS, DEGREES]
        if v not in valid_units:
            raise ValueError(f"angle_units must be one of {valid_units}")
        return v


class BaseAngleOutputUnitsModel(BaseModel):
    angle_output_units: str | None = RADIANS

    @field_validator("angle_output_units")
    @classmethod
    def validate_angle_output_units(cls, v):
        valid_units = [RADIANS, DEGREES]
        if v not in valid_units:
            raise ValueError(f"angle_output_units must be one of {valid_units}")
        return v


class AngleInRadiansOutputUnitsModel(BaseModel):
    """
    The angle in radians output units argument is passed along with the
    returned value. This is not a real test. Hopefully, and however, it helps
    for clarity and understanding of what the function should return.
    """

    angle_output_units: str = RADIANS

    @field_validator("angle_output_units")
    @classmethod
    def validate_angle_output_units(cls, v):
        valid_units = [RADIANS]
        if v not in valid_units:
            raise ValueError(f"angle_output_units must be one of {valid_units}")
        return v


class SolarZenithModel(BaseModel):
    solar_zenith: confloat(ge=0, le=pi + 0.01745) | List[confloat(ge=0, le=pi + 0.01745)] | SolarZenith


class SolarZenithSeriesModel(BaseModel):  # merge above here-in
    solar_zenith_series: SolarZenith

    @field_validator("solar_zenith_series")
    def solar_zenith_range(cls, v):
        if not np.all(
            (0 <= v.radians) & (v.radians <= np.pi)
        ):  # Adjust the condition to work with an array
            raise ValueError("The solar zenith angle must be between 0 and pi radians.")
        return v
