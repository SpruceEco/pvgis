---
icon: material/console-line
description: A collection of How-To recipes on the use of PVGIS
title: How to work with PVGIS
subtitle: Learn how to work with PVGIS interactively
tags:
  - How-To
  - CLI
---

## Toolbox Overview

PVGIS is _also_ a collection of command-line tools. Follow this guide to become familiar with its commands and capabilities.

<div class="grid cards" markdown>

- The most important collection of tools

    ---

    | Command                                                                            |   Description                                                                       |
    |------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
    | :octicons-command-palette-24: [**`power`**](power/introduction.md){ .lg .middle }  | 🔌Instantaneous power calculation                                                  |
    | :octicons-command-palette-24: [**`series`**](series/introduction.md)               | :octicons-graph-24: Work with time series                                           |
    | :octicons-command-palette-24: [**`irradiance`**](irradiance/introduction.md)       | :material-sun-wireless: Estimate the solar irradiance incident on a solar surface   |
    | :octicons-command-palette-24: [**`time`**](position/time.md)                       | :material-sun-clock: Calculate the solar time for a location and moment             |
    | :octicons-command-palette-24: [**`position`**](position/overview.md)               | :material-sun-angle: Calculate solar position parameters                            |
    | :octicons-command-palette-24: [**`meteo`**](meteo/introduction.md)                 | :simple-accuweather: Retrieve meteorological indicators and climate-derived metrics |
    | :octicons-command-palette-24: [**`surface`**](surface/introduction.md)             | :material-solar-panel: Optimise solar surface position                              |
</div>


Run the following command and have a look in the collection:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis --help
```
