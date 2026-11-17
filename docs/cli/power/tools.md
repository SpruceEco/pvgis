---
icon: material/tools
tags:
  - CLI
  - Tools
  - Power
  - Performace
  - Average Photon Energy
  - Spectral Effect
  - Spectral Mismatch
---

<div class="grid cards" markdown>

- **`power`**{ .lg .middle } 🔌

    ---

    | Subcommand                                                                              | Description                                                                                                                                                                                                                               |
    |-----------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
    | :octicons-command-palette-24: [**`broadband`**](broadband.md)                           | :simple-spectrum: Estimate the photovoltaic power based on broadband irradiance, ambient temperature and wind speed                                                                                                                       |
    | :octicons-command-palette-24: [**`broadband-multi`**](broadband-multi.md)               | :material-sigma::simple-spectrum: Estimate the total photovoltaic performance for multiple solar surfaces, i.e. different pairs of surface orientation and tilt angles) based on broadband irradiance, ambient temperature and wind speed |
    | :octicons-command-palette-24: [**`battery`**](battery.md)                               | :material-battery-charging: Balance a battery against hourly PV production and a daily consumption profile                                                                                                                                |
    | :octicons-command-palette-24: [**`battery-multi`**](battery-multi.md)                   | :material-battery-charging::material-sigma: Same as `battery` for multiple surfaces (summed PV from comma-separated orientation, tilt, and peak power)                                                                                   |
    | :octicons-command-palette-24: [**`spectral`**](spectrally_resolved.md)                                | :material-heat-wave: Estimate the photovoltaic performance based on spectrally resolved irradiance, ambient temperature and wind speed Prototype                                                                                          |
    | :octicons-command-palette-24: [**`efficiency`**](efficiency.md)                         | Calculate the efficiency of a photovoltaic system                                                                                                                                                                                         |
    | :octicons-command-palette-24: [**`photon-energy`**](photon_energy.md)                   | 🔌 Estimate the average photon energy (APE)                                                                                                                                                                                               |
    | :octicons-command-palette-24: [**`spectral-factor`**](spectral_effect.md)                                 | Estimate the spectral factor                                                                                                                                                                                                              |

</div>


``` bash exec="true" result="ansi" source="block" width="120"
pvgis power --help
```

And to calculate the performace:

``` bash exec="true" result="ansi" source="block" width="120"
pvgis performance --help
```