---
icon: material/percent-outline
title: Efficiency
tags:
  - How-To
  - CLI
  - Photovoltaic Performance
  - Efficiency
hide:
  - toc
---

Use `power efficiency` to estimate the photovoltaic conversion efficiency
series from irradiance and spectral-factor inputs, with optional temperature
and wind-speed series.

To inspect the command and all available arguments:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis power efficiency --help
```

## Minimal usage pattern

This command expects irradiance values as positional inputs. You can also
provide optional series and model-selection options.

``` bash
pvgis power efficiency <irradiance-series...> [spectral-factor-series...]
```

## Verbose output example

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis power efficiency --help
```

Use `-v` (or more `v`s) when running real inputs to print a detailed table,
and add `--fingerprint` when you want reproducible output checks.
