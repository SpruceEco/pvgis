---
icon: material/heat-wave
title: Photovoltaic energy based on spectrally resolved irradiance
subtitle: Estimate photovoltaic energy over a time series based on spectrally resolved irradiance
tags:
  - How-To
  - CLI
  - Photovoltaic Performance
  - Spectrally Resolved Irradiance
---

!!! danger "Under development"

    **This feature is under development.**

PVGIS can estimate the photovoltaic power over a time series
or an arbitrarily aggregated energy production of a PV system
based on spectrally resolved irradiance,
ambient temperature and wind speed.

``` bash exec="true" result="ansi" source="block" width="120"
pvgis power spectral --help
```

And get the energy analysis using:

``` bash exec="true" result="ansi" source="block" width="120"
pvgis energy spectral --help
```