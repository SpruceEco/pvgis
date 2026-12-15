"""CLI smoke for tracking mounts on photovoltaic power."""

from typer.testing import CliRunner

from pvgis.cli.cli import app

runner = CliRunner()


def test_power_photovoltaic_two_axis_tracking_smoke():
    result = runner.invoke(
        app,
        [
            "power",
            "series",
            "surface",
            "8.0",
            "45.0",
            "100",
            "--mounting",
            "Tracking",
            "--tracking-type",
            "Two-Axis",
            "--start-time",
            "2020-06-21 06:00:00",
            "--end-time",
            "2020-06-21 12:00:00",
            "--quiet",
        ],
    )
    assert result.exit_code == 0, result.output


def test_power_photovoltaic_tracking_accepts_lowercase_aliases():
    result = runner.invoke(
        app,
        [
            "power",
            "series",
            "surface",
            "8.0",
            "45.0",
            "100",
            "--mounting",
            "tracking",
            "--tracking-type",
            "two-axis",
            "--start-time",
            "2020-06-21 06:00:00",
            "--end-time",
            "2020-06-21 12:00:00",
            "--quiet",
        ],
    )
    assert result.exit_code == 0, result.output


def test_power_photovoltaic_fixed_still_works():
    result = runner.invoke(
        app,
        [
            "power",
            "series",
            "surface",
            "8.0",
            "45.0",
            "100",
            "--mounting",
            "Fixed",
            "--start-time",
            "2020-06-21 06:00:00",
            "--end-time",
            "2020-06-21 12:00:00",
            "--quiet",
        ],
    )
    assert result.exit_code == 0, result.output
