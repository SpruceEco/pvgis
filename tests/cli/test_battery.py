"""CLI smoke tests for off-grid power series and performance summaries."""

from unittest.mock import patch

import pytest
import xarray as xr
from typer.testing import CliRunner

from pvgis.cli.cli import app

runner = CliRunner()


@pytest.mark.parametrize("command", ["battery", "battery-multi"])
def test_simplified_requires_both_irradiance_components(command):
    result = runner.invoke(
        app, ["power", command, "--global-horizontal-irradiance", "0"]
    )
    assert result.exit_code == 2
    assert "--direct-horizontal-irradiance" in result.output


@pytest.mark.parametrize("command", ["battery", "battery-multi"])
@pytest.mark.parametrize(
    "flags,expected",
    [
        ([], None),
        (["--apply-reflectivity-factor"], True),
        (["--no-apply-reflectivity-factor"], False),
    ],
)
def test_battery_reflection_flag_overrides_model_default(command, flags, expected):
    from pvgis.api.power.battery import (
        calculate_battery_performance,
        calculate_battery_performance_from_multiple_surfaces,
    )

    module, function, calculate = (
        ("battery", "calculate_battery_performance", calculate_battery_performance)
        if command == "battery"
        else (
            "battery_multiple_surfaces",
            "calculate_battery_performance_from_multiple_surfaces",
            calculate_battery_performance_from_multiple_surfaces,
        )
    )
    with patch(f"pvgis.cli.power.{module}.{function}", wraps=calculate) as mocked:
        result = runner.invoke(app, ["power", command, *flags])
    assert result.exit_code == 0, result.output
    assert mocked.call_args.kwargs["apply_reflectivity_factor"] is expected


def test_power_battery_prints_state_of_charge_series():
    result = runner.invoke(app, ["power", "battery"])

    assert result.exit_code == 0, result.output
    assert "Days counted" not in result.output
    assert "," in result.output


def test_performance_battery_prints_summary_tables():
    result = runner.invoke(app, ["performance", "battery"])

    assert result.exit_code == 0, result.output
    assert "Days counted" in result.output
    assert "Charge state frequency" not in result.output


def test_performance_battery_uniplot_prints_soc_and_charge_state_frequency():
    result = runner.invoke(app, ["performance", "battery", "--uniplot"])

    assert result.exit_code == 0, result.output
    assert "Days counted" in result.output
    assert "State of charge" in result.output
    assert "Charge state frequency" in result.output


SAMPLE_IRRADIANCE = "data/sample_sarah3_sis_over_esti.nc"
SAMPLE_DIRECT_IRRADIANCE = "data/sample_sarah3_sid_over_esti.nc"


def calendar_days_in_sample(longitude: float, latitude: float) -> int:
    irradiance = (
        xr.open_dataset(SAMPLE_IRRADIANCE)["SIS"]
        .sel(longitude=longitude, latitude=latitude, method="nearest")
        .to_series()
    )
    return int(irradiance.index.normalize().nunique())


def test_performance_battery_reads_the_sample_irradiance_file():
    # Sample spans several years; every calendar day is counted (SHScalc).
    expected_days = calendar_days_in_sample(8.625, 45.825)
    result = runner.invoke(
        app,
        [
            "performance",
            "battery",
            "8.625",
            "45.825",
            "100",
            "--photovoltaic-model",
            "simplified",
            "--battery-model",
            "simple",
            "--global-horizontal-irradiance",
            SAMPLE_IRRADIANCE,
            "--direct-horizontal-irradiance",
            SAMPLE_DIRECT_IRRADIANCE,
            "--peak-power",
            "1",
            "--battery-size",
            "1000",
            "--battery-cutoff",
            "0",
            "--consumption",
            "1000",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "Days counted" in result.output
    assert "all years combined" in result.output
    assert "Share of production dumped" in result.output
    assert "January" in result.output
    assert "Charge state frequency" not in result.output
    import re

    plain = re.sub(r"\x1b\[[0-9;]*m", "", result.output)
    match = re.search(r"Days counted\s+(\d+)", plain)
    assert match is not None
    counted = int(match.group(1))
    assert counted == expected_days


def test_power_battery_accepts_consumption_list():
    result = runner.invoke(
        app,
        [
            "power",
            "battery",
            "8.625",
            "45.825",
            "100",
            "--photovoltaic-model",
            "simplified",
            "--global-horizontal-irradiance",
            ",".join(["1000"] * 48),
            "--direct-horizontal-irradiance",
            "0",
            "--consumption",
            "500,1500",
            "--peak-power",
            "1",
            "--battery-size",
            "1000",
            "--battery-cutoff",
            "0",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "," in result.output


def test_power_battery_reads_consumption_json(tmp_path):
    path = tmp_path / "load.json"
    path.write_text(
        '{"values": [500, 1500]}',
        encoding="utf-8",
    )
    result = runner.invoke(
        app,
        [
            "power",
            "battery",
            "8.625",
            "45.825",
            "100",
            "--photovoltaic-model",
            "simplified",
            "--global-horizontal-irradiance",
            ",".join(["1000"] * 48),
            "--direct-horizontal-irradiance",
            "0",
            "--consumption",
            str(path),
            "--peak-power",
            "1",
            "--battery-size",
            "1000",
            "--battery-cutoff",
            "0",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "," in result.output


def test_power_battery_accepts_uniplot_and_fingerprint_flags():
    result = runner.invoke(
        app,
        [
            "power",
            "battery",
            "--photovoltaic-model",
            "simplified",
            "--global-horizontal-irradiance",
            ",".join(["1000"] * 24),
            "--direct-horizontal-irradiance",
            "0",
            "--peak-power",
            "1",
            "--battery-size",
            "1000",
            "--consumption",
            "1000",
            "--quiet",
            "--fingerprint",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "Fingerprint" in result.output


def test_power_battery_multi_simplified_smoke():
    result = runner.invoke(
        app,
        [
            "power",
            "battery-multi",
            "--photovoltaic-model",
            "simplified",
            "--global-horizontal-irradiance",
            ",".join(["1000"] * 24),
            "--direct-horizontal-irradiance",
            "0",
            "--surface-orientation",
            "0,180",
            "--surface-tilt",
            "35,35",
            "--peak-power",
            "1,1",
            "--battery-size",
            "1000",
            "--consumption",
            "1000",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "," in result.output


def test_performance_battery_multi_simplified_smoke():
    result = runner.invoke(
        app,
        [
            "performance",
            "battery-multi",
            "--photovoltaic-model",
            "simplified",
            "--global-horizontal-irradiance",
            ",".join(["1000"] * 24),
            "--direct-horizontal-irradiance",
            "0",
            "--surface-orientation",
            "0,180",
            "--surface-tilt",
            "35,35",
            "--peak-power",
            "0.5,0.5",
            "--battery-size",
            "1000",
            "--consumption",
            "1000",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "Days counted" in result.output
