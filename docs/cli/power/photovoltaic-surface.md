---
icon: simple/spectrum
title: Power series surface (and energy summary surface)
subtitle: Estimate photovoltaic performance over a time series based on broadband irradiance
tags:
  - How-To
  - CLI
  - Photovoltaic Performance
  - Broadband Irradiance
  - Photovoltaic Energy
  - Photovoltaic Power

---

PVGIS can estimate the photovoltaic power over a time series
or an arbitrarily aggregated energy production of a PV system
based on broadband irradiance, ambient temperature and wind speed.

Use **`pvgis power series surface`** for the hourly series and
**`pvgis energy summary surface`** for aggregated energy analysis.
Sibling leaves under `series` / `summary` cover battery and multiple
surfaces (see the tools overview).

## Example

``` bash exec="true" result="ansi" source="block" width="120"
pvgis power series surface \
    8.627626 45.81223 200 \
    --start-time '2000-01-01' \
    --end-time '2000-01-02'
```

### Verbosity levels

The command above returned the PV power output
at hourly frequency for the requested period of time.
Eventually we want to know more about the calculated figures.
We can ask for more details via the _verbosity_ flag `-v` :

!!! note "On the structure of the command"

    To improve readability,
    many example commands are broken in multiple lines.
    Each line, _except of the last one_,
    is suffixed with the `\` (back-slash) character.
    This allows to continue a command in the next line.
    Copy-pasting such commands from here and to a terminal is safe!

``` bash exec="true" result="ansi" source="block" width="120"
pvgis power series surface \
    8.627626 45.81223 200 \
    --start-time '2000-01-01' \
    --end-time '2000-01-02' \
    -v
```

In fact,
we can ask for more by adding more `v`s, i.e. `-vv` as in

``` bash exec="true" result="ansi" source="block" width="120"
pvgis power series surface \
    8.627626 45.81223 200 \
    --start-time '2000-01-01' \
    --end-time '2000-01-02' \
    -vv
```

or even more via `-vvv`, `-vvvv` and so on. 

!!! tip "On the number of verbosity levels"

    The number of available detail levels is not the same for all commands in
    PVGIS. Change the number of `-v` to reveal per command more information. Read more about `--verbose` in this [section](../verbosity.md).

### Statistics

We can also ask from PVGIS to generate a statistical overview.
Following, we repeat the same calculations however extented over a year's
period, like so :


``` bash exec="true" result="ansi" source="block" width="120"
pvgis power series surface 8.627626 45.81223 200 --start-time '2000-01-01' --end-time '2000-01-02' --statistics -v
```

#### Group by

We can do better and ask for a 2-hours aggregation :

``` bash exec="true" result="ansi" source="block" width="120"
pvgis power series surface \
    8.627626 45.81223 200 \
    --start-time '2000-01-01' \
    --end-time '2000-01-02' \
    --statistics \
    --groupby 2h \
    -v 
```

### Plots in the command line

``` bash exec="true" result="ansi" source="block" width="120"
pvgis power series surface \
    8.627626 45.81223 200 177 43 \
    --start-time '2005-06-01' \
    --end-time '2005-06-02' \
    -aou degrees \
    --uniplot \
    -vvv
```

### Reading from external solar irradiance time series

``` bash exec="true" result="ansi" source="block" width="120"
pvgis power series surface \
    8.627626 45.81223 200 166 35 \
    --start-time '2014-06-01' \
    --end-time '2014-06-02' \
    -aou degrees \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --neighbor-lookup nearest \
    -vv \
    --uniplot \
    --terminal-width-fraction 0.46
```

## Tracking mounts

A two-axis tracker follows the sun in both orientation and tilt:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="5 6"
pvgis power series surface \
    8.628 45.812 214 \
    --start-time '2014-06-21' \
    --end-time '2014-06-22' \
    --mounting Tracking \
    --tracking-type Two-Axis \
    -aou degrees \
    --uniplot
```

More tracker types, energy summary, and axis-tilt optimisation are in
[Tracking](../surface/tracking.md).

## Analysis of energy

``` bash exec="true" result="ansi" source="block" width="120"
pvgis energy summary surface \
    8.628 45.812 214 180 0.1 \
    --start-time '2014-01-01' \
    --end-time '2014-12-31' \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --spectral-factor-series data/sample_spectral_effect_cSi_over_esti.nc \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --analysis
```

### Tracking mounts

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="5 6"
pvgis energy summary surface \
    8.628 45.812 214 \
    --start-time '2014-06-21' \
    --end-time '2014-06-22' \
    --mounting Tracking \
    --tracking-type Two-Axis \
    -aou degrees \
    --uniplot
```

!!! info "--analysis silences the time series output"

    When asking for the analysis of energy,
    the `--quiet` flag is automatically set.
