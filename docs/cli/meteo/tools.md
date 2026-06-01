---
icon: material/tools
title: Meteo
tags:
  - CLI
  - Tools
  - Meteorology
hide:
  - toc
---

With PVGIS,
you can retrieve meteorological indicators such as Typical Meteorological Year
(TMY) data and heating/cooling degree days.
While sensible defaults are provided for optional parameters, many settings are
available to customize your analysis.

<div class="grid cards" markdown>

- :octicons-command-palette-24: **`meteo`** :simple-accuweather: Retrieve meteorological indicators and climate-derived metrics

    ---

    | Subcommand                                                                         | Description                                                                       |
    |------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
    | :octicons-command-palette-24: [**`introduction`**](introduction.md)                | :fontawesome-solid-info: A short primer on meteorological tools                   |
    | :octicons-command-palette-24: [**`tmy`**](tmy.md)                                  | :material-weather-partly-rainy: Calculate the TMY                                 |
    | :octicons-command-palette-24: [**`degree-days`**](degree_days.md)                  | :material-weather-partly-snowy: Calculate the cooling and heating degree days     |
</div>

We can see the list of available subcommands for `meteo` by running:

``` bash exec="true" result="ansi" source="above"
pvgis meteo --help
```