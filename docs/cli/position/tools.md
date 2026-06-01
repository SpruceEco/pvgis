---
icon: material/tools
title: Tools
tags:
  - CLI
  - Tools
  - Solar Position
  - Solar Position Overview
  - Solar Declination
  - Solar Hour Angle
  - Sunrise
  - Sunset
  - Solar Zenith
  - Solar Altitude
  - Solar Azimuth
  - Solar Incidence
---

<div class="grid cards" markdown>

- :octicons-command-palette-24: **`position`** :material-sun-angle: Calculate solar position parameters

    ---
    
    | Subcommand                                                                      | Description                                         |
    |---------------------------------------------------------------------------------|-----------------------------------------------------|
    | :octicons-command-palette-24: [**`introduction`**](introduction.md)             | i A short primer on solar geometry                  |
    | :octicons-command-palette-24: [**`overview`**](overview.md)                    | ⦩⦬📈Overview of solar position parameters          |
    | :octicons-command-palette-24: [**`declination`**](others.md#solar-declination) | ∢ Calculate the solar declination                   |
    | :octicons-command-palette-24: [**`hour-angle`**](others.md#solar-hour-angle)   | 🕛 🌐 Calculate the hour angle (ω)                  |
    | :octicons-command-palette-24: [**`event`**](others.md#solar-event)             | 🌅 Calculate solar event times (sunrise, sunset, …) |
    | :octicons-command-palette-24: [**`zenith`**](others.md#solar-zenith)           | ~⦩ Calculate the solar zenith                       |
    | :octicons-command-palette-24: [**`altitude`**](others.md#solar-altitude)       | ⦩ Calculate the solar altitude                      |
    | :octicons-command-palette-24: [**`azimuth`**](others.md#solar-azimuth)         | ⦬ Calculate the solar azimuth                       |
    | :octicons-command-palette-24: [**`incidence`**](incidence.md)                  | ⭸ Calculate the solar incidence angle               |

</div>

We can see the list of available subcommands for `position` by running:

``` bash exec="true" result="ansi" source="above"
pvgis position --help
```