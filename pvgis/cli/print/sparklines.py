from numpy.typing import NDArray
from pandas import DatetimeIndex, Series
from sparklines import sparklines

from pvgis.api.statistics.energy import flux_irradiation_increment_wh_per_m2


def convert_series_to_sparkline(
    series: NDArray,
    timestamps: DatetimeIndex,
    frequency: str,
    dictionary: dict | None = None,
):
    """Convert a series to a sparkline, handling negative values appropriately."""
    if frequency == "Single" or len(timestamps) == 1:
        return "▁"  # Return a flat line for a single value

    if series.size > 1:
        series = flux_irradiation_increment_wh_per_m2(series, timestamps, dictionary)

    pandas_series = Series(series, timestamps)
    yearly_sum_series = pandas_series.resample(frequency).sum()

    # Handle negative values by shifting data to positive range for sparkline
    min_value = yearly_sum_series.min()
    if min_value < 0:
        # Shift all values up by the absolute minimum to make them positive
        shifted_series = yearly_sum_series - min_value
        sparkline = sparklines(shifted_series)[0]
    else:
        sparkline = sparklines(yearly_sum_series)[0]

    return sparkline
