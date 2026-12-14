"""CLI smoke tests for power series battery and energy summary battery."""

from unittest.mock import patch

import pytest
import xarray as xr
from typer.testing import CliRunner

from pvgis.cli.cli import app

runner = CliRunner()


@pytest.mark.parametrize(
    "command",
    [
        ["series", "battery"],
        ["series", "multiple-surfaces-with-battery"],
    ],
)
def test_simplified_requires_both_irradiance_components(command):
    import re

    result = runner.invoke(
        app,
        [
            "power",
            *command,
            "--photovoltaic-model",
            "simplified",
            "--global-horizontal-irradiance",
            "0",
        ],
    )
    assert result.exit_code == 2
    plain = re.sub(r"\x1b\[[0-9;]*m", "", result.output)
    assert "direct-horizontal-irradiance" in plain
    assert "Simplified requires both" in plain


@pytest.mark.parametrize(
    "command,module,function_name",
    [
        (
            ["series", "battery"],
            "photovoltaic_battery",
            "calculate_battery_performance",
        ),
        (
            ["series", "multiple-surfaces-with-battery"],
            "photovoltaic_multiple_surfaces_battery",
            "calculate_multiple_surfaces_battery_performance",
        ),
    ],
)
@pytest.mark.parametrize(
    "flags,expected",
    [
        ([], None),
        (["--apply-reflectivity-factor"], True),
        (["--no-apply-reflectivity-factor"], False),
    ],
)
def test_battery_reflection_flag_overrides_model_default(
    command, module, function_name, flags, expected
):
    from pvgis.api.power.battery import (
        calculate_battery_performance,
        calculate_multiple_surfaces_battery_performance,
    )

    calculate = (
        calculate_battery_performance
        if function_name == "calculate_battery_performance"
        else calculate_multiple_surfaces_battery_performance
    )
    with patch(f"pvgis.cli.power.{module}.{function_name}", wraps=calculate) as mocked:
        result = runner.invoke(app, ["power", *command, *flags])
    assert result.exit_code == 0, result.output
    assert mocked.call_args.kwargs["apply_reflectivity_factor"] is expected


def test_power_battery_prints_state_of_charge_series():
    result = runner.invoke(
        app,
        [
            "power",
            "series",
            "battery",
            "--start-time",
            "2014-01-01 00:00:00",
            "--end-time",
            "2014-01-01 23:00:00",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "Days counted" not in result.output
    assert "," in result.output


def test_energy_battery_prints_summary_tables():
    result = runner.invoke(app, ["energy", "summary", "battery"])

    assert result.exit_code == 0, result.output
    assert "Days counted" in result.output
    assert "Charge state frequency" not in result.output


def test_energy_battery_uniplot_prints_soc_and_charge_state_frequency():
    result = runner.invoke(app, ["energy", "summary", "battery", "--uniplot"])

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


def test_energy_battery_reads_the_sample_irradiance_file():
    # Sample spans several years; every calendar day is counted (SHScalc).
    expected_days = calendar_days_in_sample(8.625, 45.825)
    result = runner.invoke(
        app,
        [
            "energy",
            "summary",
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
    assert "Share of production as surplus" in result.output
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
            "series",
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
            "series",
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
            "series",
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
            "series",
            "multiple-surfaces-with-battery",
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


def test_energy_battery_multi_simplified_smoke():
    result = runner.invoke(
        app,
        [
            "energy",
            "summary",
            "multiple-surfaces-with-battery",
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
