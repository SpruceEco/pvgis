import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from pandas import DatetimeIndex

from pvgis import (
    LinkeTurbidityFactor,
    SpectralFactorSeries,
    TemperatureSeries,
    WindSpeedSeries,
    SurfaceOrientation,
    SurfaceTilt,
)


class CustomEncoder(json.JSONEncoder):
    def default(self, object):
        if isinstance(
            object,
            (
                DatetimeIndex,
                datetime,
                ZoneInfo,
                LinkeTurbidityFactor,
                SpectralFactorSeries,
                TemperatureSeries,
                WindSpeedSeries,
                Path,
                SurfaceOrientation,
                SurfaceTilt,
            ),
        ):
            return str(object)  # convert non-serializable objects to string
        return json.JSONEncoder.default(self, object)
