---
icon: material/sun-compass
title: Other irradiance tools
tags:
  - How-To
  - CLI
  - Solar Irradiance
  - Tools
hide:
  - toc
---

This page groups examples for additional irradiance tools.

## Extraterrestrial

Calculate extraterrestrial normal irradiance time series:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance extraterrestrial \
    --start-time "2014-01-01" \
    --end-time "2014-01-02" \
    --quiet
```

Inspect all options:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance extraterrestrial --help
```

## Loss

!!! danger "Under development"

    **This feature is under development.**

The toolbox command for irradiance-loss-related effects is currently exposed as
`reflectivity`.

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance reflectivity --help
```

## Limits

Show available limits subcommands:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance limits --help
```

Example with physically possible limits:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance limits physical 0.8
```