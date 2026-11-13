from zoneinfo import ZoneInfo

import pandas as pd
from xarray import DataArray

from pvgis.api.datetime.datetimeindex import generate_timestamps


def _hourly_file():
    time = pd.date_range("2013-12-31", "2015-01-02", freq="h")
    return DataArray(range(len(time)), coords={"time": time}, dims="time")


def test_negative_offset_does_not_leave_the_requested_year():
    index = generate_timestamps(
        _hourly_file(),
        time_offset=pd.Timedelta(hours=-0.5),
        start_time=pd.Timestamp("2014-01-01"),
        end_time=pd.Timestamp("2014-12-31 23:00"),
    )
    assert index[0] == pd.Timestamp("2014-01-01 00:30:00")
    assert index[-1] == pd.Timestamp("2014-12-31 22:30:00")
    assert index[0].year == 2014


def test_negative_offset_on_a_utc_index_stays_inside_the_period():
    index = generate_timestamps(
        None,
        time_offset=pd.Timedelta(hours=-0.5),
        start_time=pd.Timestamp("2014-01-01"),
        end_time=pd.Timestamp("2014-01-02"),
        timezone=ZoneInfo("UTC"),
    )
    assert index[0] == pd.Timestamp("2014-01-01 00:30:00", tz="UTC")
    assert index[-1] == pd.Timestamp("2014-01-01 23:30:00", tz="UTC")
    assert index[0].year == 2014


def test_positive_offset_stays_inside_the_requested_period():
    index = generate_timestamps(
        _hourly_file(),
        time_offset=pd.Timedelta(minutes=10, seconds=37.6),
        start_time=pd.Timestamp("2014-01-01"),
        end_time=pd.Timestamp("2014-01-01 03:00"),
    )
    assert list(index) == [
        pd.Timestamp("2014-01-01 00:10:37.600000"),
        pd.Timestamp("2014-01-01 01:10:37.600000"),
        pd.Timestamp("2014-01-01 02:10:37.600000"),
    ]
