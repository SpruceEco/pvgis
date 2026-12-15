from rich import print
from typer.testing import CliRunner
from pvgis.cli.cli import app

runner = CliRunner()


def test_energy():
    result = runner.invoke(app, ["energy"])
    # Group help with no subcommand: Click/Typer exit 2 when help is forced.
    assert result.exit_code in (0, 2)
    assert "summary" in result.output
    print(f"Output : {result.output}")  # Optional: Print the result for debugging


def test_energy_introduction():
    result = runner.invoke(app, ["energy", "introduction"])
    print(f"Output : {result.output}")
    assert result.exit_code == 0
    # assert "A short primer on photovoltaic energy" in result.output


def test_energy_photovoltaic():
    result = runner.invoke(app, ["energy", "summary", "surface"])
    print(f"Output : {result.output}")
    # no_args_is_help on the surface leaf
    assert result.exit_code == 2
    assert "Usage" in result.output


def test_energy_photovoltaic_multiple_surfaces():
    result = runner.invoke(app, ["energy", "summary", "multiple-surfaces"])
    print(f"Output : {result.output}")
    assert result.exit_code == 2
    assert "Usage" in result.output


def test_energy_broadband_alias():
    result = runner.invoke(app, ["energy", "broadband"])
    print(f"Output : {result.output}")
    assert result.exit_code == 2
    assert "Usage" in result.output


def test_energy_broadband_multi_alias():
    result = runner.invoke(app, ["energy", "broadband-multi"])
    print(f"Output : {result.output}")
    assert result.exit_code == 2
    assert "Usage" in result.output


def test_energy_spectral():
    result = runner.invoke(app, ["energy", "spectral"])
    print(f"Output : {result.output}")
    assert result.exit_code == 2
    assert "Usage" in result.output


def test_energy_spectral_factor():
    result = runner.invoke(app, ["energy", "spectral-factor"])
    print(f"Output : {result.output}")
    assert result.exit_code == 2
    assert "Usage" in result.output
