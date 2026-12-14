---
icon: material/location-enter
title: Introduction
tags:
  - How-To
  - CLI
  - Solar Surface
  - Solar Surface Positioning
  - Optimisation
  - Optimal Positioning
  - Optimal Surface Orientation
  - Optimal Surface Tilt
  - Introduction
hide:
  - toc
---

Solar ==surface== in the context of PVGIS
refers to a _photovoltaic_ surface
capable to capture incident solar irradiance
and generate electricity.

The amount of solar irradiance incident on a solar surface
at a location and a moment in time,
depends primarily on the solar incidence angle.
PVGIS can estimate over a period of time
the optimal placement of a solar surface
that maximises the very incidence angle
and hence the overall photovoltaic power output.

`#!bash pvgis surface`
is a small collection of tools
related to _solar_, i.e. _photovoltaic_ surfaces.

The most interesting ones are
`#!bash pvgis surface optimal-surface-position`
which estimates the optimal fixed position of a _photovoltaic_ surface
that will maximise the photovoltaic power output,
and `#!bash pvgis surface tracking`
which returns the tracked face orientation and tilt series
for a chosen tracker type.

``` bash
pvgis surface introduction
```

??? info "Expand to see the _introduction_ to solar position"

    ``` bash exec="true" result="ansi" source="block" width="120"
    pvgis surface introduction
    ```
