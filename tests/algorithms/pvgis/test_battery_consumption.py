"""Read and expand off-grid consumption values, JSON/CSV files and typical years."""

from pathlib import Path

import numpy as np
import pytest
from pandas import Series, date_range

from pvgis.algorithms.pvgis.battery.consumption import (
    HOURLY_CONSUMPTION_PROFILE,
    consumption_per_step,
    hourly_fraction_by_local_hour,
    parse_consumption_values,
    read_consumption,
    read_consumption_csv,
    read_consumption_json,
)

FLAT = np.full(24, 1.0 / 24.0)


def _hours(start: str, periods: int):
    return date_range(start, periods=periods, freq="h")


def test_parse_consumption_values_scalar_and_list():
    assert parse_consumption_values("1000") == 1000.0
    np.testing.assert_allclose(parse_consumption_values("40, 60, 80"), [40.0, 60.0, 80.0])


def test_read_consumption_json_and_csv_with_timestamps(tmp_path: Path):
    json_text = (
        '{"timestamps": ["2024-06-01T00:00:00", "2024-06-01T01:00:00"],'
        ' "values": [10, 20], "timezone": "UTC", "units": "Wh"}'
    )
    csv_text = (
        "timestamps,values,timezone,units\n"
        "2024-06-01T00:00:00,10,UTC,Wh\n"
        "2024-06-01T01:00:00,20,UTC,Wh\n"
    )
    json_series = read_consumption_json(json_text)
    csv_series = read_consumption_csv(csv_text)
    np.testing.assert_allclose(json_series.to_numpy(), [10.0, 20.0])
    np.testing.assert_allclose(csv_series.to_numpy(), json_series.to_numpy())
    assert str(json_series.index.tz) == "UTC"

    json_path = tmp_path / "load.json"
    json_path.write_text(json_text, encoding="utf-8")
    from_file = read_consumption(json_path)
    np.testing.assert_allclose(from_file.to_numpy(), [10.0, 20.0])


def test_read_consumption_kwh_converts_to_wh():
    json_text = '{"values": [1.5], "units": "kWh"}'
    csv_text = "values,units\n0.5,kWh\n"
    assert read_consumption_json(json_text) == 1500.0
    assert read_consumption_csv(csv_text) == 500.0


def test_read_consumption_rejects_unknown_units_and_timezone():
    with pytest.raises(ValueError, match="units"):
        read_consumption_json('{"values": [1], "units": "J"}')
    with pytest.raises(ValueError, match="timezone"):
        read_consumption_json(
            '{"timestamps": ["2024-06-01T00:00:00"], "values": [1],'
            ' "timezone": "Not/AZone"}'
        )


def test_scalar_is_wh_per_day():
    times = _hours("2020-01-01", 48)
    hourly = consumption_per_step(1000.0, times, times, FLAT)
    assert hourly.shape == (48,)
    assert hourly[:24].sum() == pytest.approx(1000.0)
    assert hourly[24:].sum() == pytest.approx(1000.0)


def test_twenty_four_values_are_a_typical_day_repeated():
    times = _hours("2020-01-01", 48)
    typical_day = np.arange(24, dtype=float)
    hourly = consumption_per_step(typical_day, times, times, FLAT)
    np.testing.assert_allclose(hourly[:24], typical_day)
    np.testing.assert_allclose(hourly[24:], typical_day)


def test_timestamped_twenty_four_hours_are_a_typical_day_repeated():
    times = _hours("2020-06-01", 48)
    typical_day = np.arange(24, dtype=float)
    stamped = Series(typical_day, index=_hours("2014-06-02", 24))
    hourly = consumption_per_step(stamped, times, times, FLAT)
    np.testing.assert_allclose(hourly[:24], typical_day)
    np.testing.assert_allclose(hourly[24:], typical_day)


def test_leap_day_reuses_28_february_from_a_365_day_year():
    times = _hours("2024-02-28", 48)
    year = np.arange(365, dtype=float)
    hourly = consumption_per_step(year, times, times, FLAT)
    # 2024-02-28 is day 31+28 = 59 of a common year (0-based index 58).
    assert hourly[:24].sum() == pytest.approx(58.0)
    assert hourly[24:].sum() == pytest.approx(58.0)


def test_366_day_year_uses_29_february_and_drops_it_in_other_years():
    leap_year = np.arange(366, dtype=float)
    leap_day = _hours("2024-02-29", 24)
    common_march = _hours("2023-03-01", 24)
    leap_hourly = consumption_per_step(leap_year, leap_day, leap_day, FLAT)
    march_hourly = consumption_per_step(leap_year, common_march, common_march, FLAT)
    assert leap_hourly.sum() == pytest.approx(59.0)
    # 1 March in a common year still maps to 1 March of the leap calendar (index 60).
    assert march_hourly.sum() == pytest.approx(60.0)


def test_one_value_per_requested_day():
    times = _hours("2020-06-01", 48)
    hourly = consumption_per_step(np.array([500.0, 1500.0]), times, times, FLAT)
    assert hourly[:24].sum() == pytest.approx(500.0)
    assert hourly[24:].sum() == pytest.approx(1500.0)


def test_one_value_per_time_step_is_used_as_is():
    times = _hours("2020-06-01", 48)
    series = np.linspace(1.0, 48.0, 48)
    hourly = consumption_per_step(series, times, times, FLAT)
    np.testing.assert_allclose(hourly, series)


def test_timestamped_daily_series_covers_the_period():
    times = _hours("2020-06-01", 48)
    values = Series(
        [100.0, 400.0],
        index=date_range("2020-06-01", periods=2, freq="D"),
    )
    hourly = consumption_per_step(values, times, times, FLAT)
    assert hourly[:24].sum() == pytest.approx(100.0)
    assert hourly[24:].sum() == pytest.approx(400.0)


def test_timestamped_typical_year_reuses_28_february_on_leap_day():
    times = _hours("2024-02-28", 48)
    values = Series(
        [10.0, 20.0],
        index=date_range("2023-02-28", periods=2, freq="D"),
    )
    hourly = consumption_per_step(values, times, times, FLAT)
    assert hourly[:24].sum() == pytest.approx(10.0)
    assert hourly[24:].sum() == pytest.approx(10.0)


def test_built_in_profile_sums_to_the_daily_total():
    times = _hours("2020-01-01", 24)
    fractions = hourly_fraction_by_local_hour(HOURLY_CONSUMPTION_PROFILE)
    hourly = consumption_per_step(1000.0, times, times, fractions)
    assert hourly.sum() == pytest.approx(1000.0)
    np.testing.assert_allclose(hourly, 1000.0 * fractions)
