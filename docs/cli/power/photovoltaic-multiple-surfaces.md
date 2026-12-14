---
icon: simple/spectrum
title: Series / summary multiple-surfaces
subtitle: Estimate photovoltaic power over a time series based on broadband irradiance for multiple surfaces
tags:
  - How-To
  - CLI
  - Photovoltaic Performance
  - Broadband Irradiance
  - Mutliple Surfaces
  - Photovoltaic Energy
  - Photovoltaic Power
---

Similarly to the previous [command](photovoltaic-surface.md), the total power over multiple surfaces can be calculated with:

``` bash exec="true" result="ansi" source="block" width="120"
pvgis power series multiple-surfaces --help
```

## Example & differences

The main input difference is that `--surface-tilt` and `--surface-orientation`
must be provided as comma-separated lists, as shown below:

``` bash exec="true" result="ansi" source="block" width="120"
pvgis power series multiple-surfaces \
    8.627626 45.81223 200 \
    --start-time '2000-01-01' \
    --end-time '2000-01-02' \
    --surface-orientation '0, 180' \
    --surface-tilt '35, 35'
```

The remaining options are similar.

## Analysis of energy for multiple surfaces

``` bash exec="true" result="ansi" source="block" width="120"
pvgis energy summary multiple-surfaces \
    8.628 45.812 214 \
    --start-time '2014-01-01' \
    --end-time '2014-12-31' \
    --surface-orientation '0, 180' \
    --surface-tilt '35, 35' \
    --peak-power '1, 1' \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --spectral-factor-series data/sample_spectral_effect_cSi_over_esti.nc \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --analysis \
    --quiet
```

!!! info "`--peak-power` option"
    For multiple surfaces, `--peak-power` must also be provided as a list of values.

