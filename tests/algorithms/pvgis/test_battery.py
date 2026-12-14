"""Tests for the battery voltage grid and interpolators."""

import numpy as np
import polars as pl
import pytest

from pvgis import BatteryPower
from pvgis.algorithms.pvgis.battery import (
    HOURLY_CONSUMPTION,
    LI_ION_12V,
    LI_ION_12V_VOLTAGE,
    current_poly_fit,
    discharge_voltage_poly_fit,
    evaluate_polynomial,
    battery_annual_summary,
    battery_charge_histogram_summary,
    battery_monthly_summary,
    battery_performance_from_power,
    polynomial_derivative,
    power_from_matrix,
    scale_charge_matrix,
    simulate_battery_balance,
    simulate_battery_coupled_iv,
    simulate_battery_maximum_power_point,
    voltage_from_charge_matrix,
    voltage_poly_fit,
)
from pvgis.constants import CHARGE_HISTOGRAM_BINS, PERFORMANCE_RATIO


def test_charge_interpolation_omits_the_cross_term():
    charge = {
        "currents": [0.0, 10.0],
        "charge_states": [0.0, 10.0],
        "voltages": [[0.0, 10.0], [20.0, 100.0]],
        "n_discharge_currents": 0,
        "nominal_voltage": 12.0,
    }

    assert voltage_from_charge_matrix(0.0, 0.0, charge) == 0.0
    assert voltage_from_charge_matrix(5.0, 0.0, charge) == 10.0
    assert voltage_from_charge_matrix(0.0, 5.0, charge) == 5.0
    # f00 + 0.5*(f10-f00) + 0.5*(f01-f00) = 15, not the bilinear value 32.5.
    assert voltage_from_charge_matrix(5.0, 5.0, charge) == 15.0
    assert voltage_from_charge_matrix(10.0, 10.0, charge) == 30.0


def test_charge_state_above_the_axis_uses_the_last_state_interval():
    charge = {
        "currents": [0.0, 1.0, 2.0, 3.0],
        "charge_states": [0.0, 10.0, 20.0],
        "voltages": np.arange(12.0).reshape(4, 3),
        "n_discharge_currents": 0,
        "nominal_voltage": 12.0,
    }

    assert voltage_from_charge_matrix(0.0, 100.0, charge) == 2.0


def test_power_irradiance_is_extrapolated_and_temperature_is_clamped():
    power = {
        "irradiances": [0.0, 1000.0],
        "temperatures": [0.0, 50.0],
        "voltages": [10.0, 20.0],
        "powers": np.array(
            [
                [[10.0, 30.0], [50.0, 70.0]],
                [[0.0, 0.0], [0.0, 0.0]],
            ]
        ),
    }

    assert power_from_matrix(-1000.0, 0.0, 10.0, power) == -30.0
    assert power_from_matrix(2000.0, 0.0, 10.0, power) == 90.0
    assert power_from_matrix(0.0, -10.0, 10.0, power) == 10.0


def test_scale_charge_matrix_scales_axes_and_counts_discharge_currents():
    table = pl.DataFrame(
        {
            "current": [-1.0, -1.0, 1.0, 1.0],
            "charge_state": [0.2, 1.0, 0.2, 1.0],
            "voltage": [10.0, 11.0, 12.0, 13.0],
        }
    )

    charge = scale_charge_matrix(table, battery_size=10.0, battery_cutoff=0.2)

    assert charge["n_discharge_currents"] == 1
    np.testing.assert_allclose(charge["currents"], [-10.0, 10.0])
    np.testing.assert_allclose(charge["charge_states"], [0.0, 8.0])
    assert voltage_from_charge_matrix(-10.0, 0.0, charge) == 10.0


def test_li_ion_12v_table_matches_the_voltage_grid():
    from pvgis.algorithms.pvgis.battery import (
        LI_ION_12V_BATTERY_TYPE,
        get_battery_type,
    )

    chemistry = get_battery_type("LI-ION-12V")
    assert chemistry is LI_ION_12V_BATTERY_TYPE
    assert chemistry["id"] == "LI-ION-12V"
    charge = scale_charge_matrix(
        LI_ION_12V,
        battery_size=1.0,
        battery_cutoff=0.0,
        nominal_voltage=float(chemistry["nominal_voltage"]),
    )

    np.testing.assert_allclose(charge["voltages"], LI_ION_12V_VOLTAGE)
    assert charge["n_discharge_currents"] == 3
    assert charge["nominal_voltage"] == pytest.approx(12.0)
    assert voltage_from_charge_matrix(-0.5, 0.1, charge) == pytest.approx(12.3576)
    assert voltage_from_charge_matrix(-0.2, 0.5, charge) == pytest.approx(13.0476)


def test_current_polynomial_recovers_a_quadratic():
    voltages = np.array([10.0, 20.0, 30.0])
    currents = 1.0 + 2.0 * voltages + 3.0 * voltages**2
    sampled = np.zeros((2, 2, 3))
    sampled[0, 0, :] = currents * voltages
    power = {
        "irradiances": [0.0, 1000.0],
        "temperatures": [0.0, 50.0],
        "voltages": voltages,
        "powers": sampled,
    }

    coefficients = current_poly_fit(1.0, 0.0, 0.0, power)

    np.testing.assert_allclose(coefficients, [1.0, 2.0, 3.0], atol=1e-6)
    assert evaluate_polynomial(coefficients, 15.0) == pytest.approx(
        1.0 + 2.0 * 15.0 + 3.0 * 15.0**2
    )


def test_voltage_polynomials_recover_a_line():
    currents = np.array([-2.0, -1.0, 0.0, 1.0, 2.0, 3.0])
    voltages = 4.0 + 0.5 * currents
    charge = {
        "currents": currents,
        "charge_states": [0.0, 10.0],
        "voltages": np.column_stack([voltages, voltages + 1.0]),
        "n_discharge_currents": 2,
        "nominal_voltage": 12.0,
    }

    discharge = discharge_voltage_poly_fit(0.0, charge)
    full = voltage_poly_fit(0.0, charge)

    np.testing.assert_allclose(discharge, [4.0, 0.5], atol=1e-8)
    np.testing.assert_allclose(full, [4.0, 0.5, 0.0, 0.0, 0.0, 0.0], atol=1e-6)


def test_hourly_consumption_has_one_day():
    assert HOURLY_CONSUMPTION.height == 24
    assert float(HOURLY_CONSUMPTION["fraction"].sum()) == pytest.approx(1.0, abs=1e-6)
    peak = HOURLY_CONSUMPTION.row(
        int(HOURLY_CONSUMPTION["fraction"].arg_max()), named=True
    )
    assert peak["hour"] == 22
    assert peak["fraction"] == pytest.approx(0.1175)


def test_battery_loses_surplus_and_counts_one_full_day():
    irradiance = np.full(24, 1000.0)
    hourly_power = irradiance * PERFORMANCE_RATIO * 1.0
    power = simulate_battery_balance(
        hourly_power_wh=hourly_power,
        daily_consumption=1000.0,
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        day_mask_series=irradiance,
    )
    assert isinstance(power, BatteryPower)
    assert power.value.shape == (24,)
    assert bool(power.active.all())

    performance = battery_performance_from_power(power)
    produced = 1000.0 * PERFORMANCE_RATIO
    surplus = produced - 1000.0 / 24.0
    assert performance.days == 1
    assert performance.days_full == 1
    assert performance.days_empty == 0
    assert performance.energy_surplus_wh == pytest.approx(24 * surplus)
    assert performance.energy_deficit_wh == 0.0


def test_battery_uses_one_daily_total_per_day():
    irradiance = np.full(48, 1000.0)
    hourly_power = irradiance * PERFORMANCE_RATIO * 1.0
    power = simulate_battery_balance(
        hourly_power_wh=hourly_power,
        daily_consumption=np.array([0.0, 1000.0]),
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        day_mask_series=irradiance,
    )
    performance = battery_performance_from_power(power)

    assert power.value.shape == (48,)
    assert performance.days == 2
    assert performance.days_full == 2
    assert performance.energy_surplus_wh == pytest.approx(
        24 * (1000.0 * PERFORMANCE_RATIO)
        + 24 * (1000.0 * PERFORMANCE_RATIO - 1000.0 / 24.0)
    )


def test_battery_uses_hourly_consumption_series():
    hourly = np.zeros(24)
    hourly[0] = 500.0
    irradiance = np.zeros(24)
    power = simulate_battery_balance(
        hourly_power_wh=irradiance * PERFORMANCE_RATIO * 1.0,
        daily_consumption=hourly,
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        day_mask_series=irradiance,
    )
    performance = battery_performance_from_power(power)

    assert power.value.shape == (24,)
    # Zero-production days are still counted (legacy SHScalc / rstandalone).
    assert bool(power.active.all())
    assert performance.days == 1
    # Battery starts full; a 500 Wh load does not empty it.
    assert performance.days_empty == 0
    assert performance.energy_deficit_wh == 0.0


def test_battery_months_follow_real_calendar_dates():
    # 31 Jan + 1 Feb; zero production on 31 Jan is still counted.
    timestamps = np.datetime64("2024-01-31", "h") + np.arange(48)
    series = np.zeros(48)
    series[24:] = 100.0
    power = simulate_battery_balance(
        hourly_power_wh=series,
        daily_consumption=100.0,
        battery_capacity=10_000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        timestamps=timestamps,
    )
    performance = battery_performance_from_power(power, timestamps=timestamps)

    assert power.value.shape == (48,)
    assert bool(power.active.all())
    assert performance.days == 2
    assert performance.month_days[0] == 1
    assert performance.month_days[1] == 1
    assert performance.month_days[2:].sum() == 0


def test_summaries_report_shares_and_per_day_averages():
    timestamps = np.datetime64("2024-01-31", "h") + np.arange(48)
    irradiance = np.full(48, 1000.0)
    power = simulate_battery_balance(
        hourly_power_wh=irradiance * PERFORMANCE_RATIO,
        daily_consumption=1000.0,
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        day_mask_series=irradiance,
        timestamps=timestamps,
    )
    performance = battery_performance_from_power(power, timestamps=timestamps)

    annual = battery_annual_summary(performance).row(0, named=True)
    assert annual["days"] == 2
    assert annual["days_full_percentage"] == pytest.approx(100.0)
    assert annual["days_empty_percentage"] == 0.0
    assert annual["energy_surplus_wh_per_full_day"] == pytest.approx(
        performance.energy_surplus_wh / 2
    )
    assert annual["energy_deficit_wh_per_empty_day"] == 0.0
    assert annual["energy_produced_wh_per_day"] == pytest.approx(
        24 * 1000.0 * PERFORMANCE_RATIO
    )
    assert annual["energy_surplus_percentage_of_production"] == pytest.approx(
        100.0 * performance.energy_surplus_wh / performance.energy_produced_wh
    )

    monthly = battery_monthly_summary(performance)
    january, february = monthly.row(0, named=True), monthly.row(1, named=True)
    assert january["days"] == february["days"] == 1
    assert january["days_full_percentage"] == pytest.approx(100.0)
    assert january["energy_produced_wh_per_day"] == pytest.approx(
        24 * 1000.0 * PERFORMANCE_RATIO
    )
    assert monthly["days_full_percentage"][2:].sum() == 0.0
    assert monthly["energy_used_wh_per_day"][2:].sum() == 0.0


def test_summaries_of_a_zero_production_day_still_count_the_day():
    irradiance = np.zeros(24)
    power = simulate_battery_balance(
        hourly_power_wh=irradiance,
        daily_consumption=1000.0,
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        day_mask_series=irradiance,
    )
    performance = battery_performance_from_power(power)

    annual = battery_annual_summary(performance).row(0, named=True)
    assert annual["days"] == 1
    assert annual["energy_produced_wh"] == 0.0
    assert annual["energy_surplus_wh"] == 0.0
    # Capacity equals daily load: SOC ends empty with no surplus and no deficit.
    assert annual["energy_deficit_wh"] == 0.0
    assert annual["days_full"] == 0
    assert annual["days_empty"] == 0
    monthly = battery_monthly_summary(performance)
    assert monthly["days"].sum() == 1
    assert monthly["energy_produced_wh"].sum() == 0.0


def test_charge_histogram_summary_has_band_edges_and_hours():
    irradiance = np.full(24, 1000.0)
    power = simulate_battery_balance(
        hourly_power_wh=irradiance * PERFORMANCE_RATIO,
        daily_consumption=1000.0,
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        day_mask_series=irradiance,
    )
    histogram = battery_charge_histogram_summary(battery_performance_from_power(power))

    assert histogram.height == CHARGE_HISTOGRAM_BINS
    assert histogram["state_of_charge_lower_percentage"].to_list()[:2] == [0.0, 10.0]
    assert histogram["state_of_charge_upper_percentage"].to_list()[-1] == 100.0
    assert histogram["hours"].sum() == pytest.approx(24.0)


def test_polynomial_derivative_of_a_quadratic():
    # f(x) = 1 + 2x + 3x^2 → f'(x) = 2 + 6x
    assert polynomial_derivative(np.array([1.0, 2.0, 3.0]), 2.0) == pytest.approx(14.0)


def test_maximum_power_point_battery_runs_one_day():
    usable_wh = 1000.0
    charge = scale_charge_matrix(
        LI_ION_12V, battery_size=usable_wh / 12.0, battery_cutoff=0.0
    )
    result = simulate_battery_maximum_power_point(
        hourly_power_wh=np.full(24, 200.0),
        daily_consumption=1000.0,
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        charge_matrix=charge,
    )
    performance = battery_performance_from_power(result)

    assert isinstance(result, BatteryPower)
    assert result.value.shape == (24,)
    assert performance.days == 1
    assert performance.charge_histogram.sum() == 24


def test_coupled_iv_battery_runs_one_day():
    usable_wh = 1000.0
    charge = scale_charge_matrix(
        LI_ION_12V, battery_size=usable_wh / 12.0, battery_cutoff=0.0
    )
    # Flat power surface so I = peak_power / V at every grid point.
    voltages = np.array([10.0, 12.0, 14.0])
    powers = np.ones((2, 2, 3))
    power_matrix = {
        "irradiances": [0.0, 1000.0],
        "temperatures": [0.0, 50.0],
        "voltages": voltages,
        "powers": powers,
    }
    result = simulate_battery_coupled_iv(
        hourly_irradiance=np.full(24, 800.0),
        hourly_temperature=np.full(24, 25.0),
        daily_consumption=500.0,
        peak_power=1.0,
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        charge_matrix=charge,
        power_matrix=power_matrix,
    )
    performance = battery_performance_from_power(result)

    assert isinstance(result, BatteryPower)
    assert result.value.shape == (24,)
    assert performance.days == 1
    assert performance.charge_histogram.sum() == 24


def test_infer_timestep_hours_rejects_irregular_gaps():
    from pvgis.algorithms.pvgis.battery import infer_timestep_hours

    timestamps = np.array(
        [
            "2024-01-01T00:00",
            "2024-01-01T01:00",
            "2024-01-01T03:00",
        ],
        dtype="datetime64[m]",
    )
    with pytest.raises(ValueError, match="regular timestep"):
        infer_timestep_hours(timestamps)


def test_minutely_balance_matches_hourly_energy_totals():
    from pandas import date_range

    from pvgis.algorithms.pvgis.battery import expand_consumption_to_hourly_wh

    hourly_timestamps = date_range("2024-01-01", periods=24, freq="h", tz="UTC")
    minutely_timestamps = date_range("2024-01-01", periods=1440, freq="min", tz="UTC")
    power_w = 680.0
    daily_load = 1000.0
    fraction = np.full(24, 1.0 / 24.0)

    hourly = simulate_battery_balance(
        hourly_power_wh=np.full(24, power_w * 1.0),
        daily_consumption=expand_consumption_to_hourly_wh(
            daily_load, hourly_timestamps
        ),
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=fraction,
        timestamps=hourly_timestamps,
    )
    minutely = simulate_battery_balance(
        hourly_power_wh=np.full(1440, power_w * (1.0 / 60.0)),
        daily_consumption=expand_consumption_to_hourly_wh(
            daily_load, minutely_timestamps
        ),
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=fraction,
        timestamps=minutely_timestamps,
    )
    hourly_perf = battery_performance_from_power(hourly, timestamps=hourly_timestamps)
    minutely_perf = battery_performance_from_power(
        minutely, timestamps=minutely_timestamps
    )

    assert minutely.value.shape == (1440,)
    assert minutely_perf.days == hourly_perf.days == 1
    assert minutely_perf.energy_surplus_wh == pytest.approx(
        hourly_perf.energy_surplus_wh, rel=1e-6
    )
    assert minutely_perf.energy_used_wh == pytest.approx(
        hourly_perf.energy_used_wh, rel=1e-6
    )
    assert minutely_perf.charge_histogram.sum() == pytest.approx(
        hourly_perf.charge_histogram.sum(), rel=1e-9
    )
    assert minutely_perf.charge_histogram.sum() == pytest.approx(24.0)


def test_fifteen_minute_day_grouping_follows_calendar_dates():
    from pandas import date_range

    from pvgis.algorithms.pvgis.battery import (
        calendar_day_index,
        truncate_to_complete_days,
    )

    # 96 quarter-hours on 1 Jan + 4 on 2 Jan → truncate trailing incomplete day.
    timestamps = date_range("2024-01-01", periods=100, freq="15min", tz="UTC")
    series = np.arange(100, dtype=float)
    truncated, times_out, day_index = truncate_to_complete_days(series, timestamps)

    assert truncated.size == 96
    assert len(times_out) == 96
    assert calendar_day_index(times_out).max() == 0
    assert day_index.max() == 0

    power = simulate_battery_balance(
        hourly_power_wh=np.full(96, 10.0),
        daily_consumption=1000.0,
        battery_capacity=1000.0,
        cutoff_percent=0.0,
        consumption_fraction=np.full(24, 1.0 / 24.0),
        timestamps=times_out,
    )
    performance = battery_performance_from_power(power, timestamps=times_out)
    assert power.value.shape == (96,)
    assert performance.days == 1
    assert performance.charge_histogram.sum() == pytest.approx(24.0)
