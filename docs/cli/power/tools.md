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
    | :octicons-command-palette-24: [**`series surface`**](photovoltaic-surface.md)                        | Estimate photovoltaic power for one surface (no battery / load balance). Alias: `broadband`                                                                                                                                     |
    | :octicons-command-palette-24: [**`series surface-with-battery`**](photovoltaic-battery.md) or [**`series battery`**](photovoltaic-battery.md) | :material-battery-charging: One surface with battery                                                                                                                                                   |
    | :octicons-command-palette-24: [**`series multiple-surfaces`**](photovoltaic-multiple-surfaces.md)| :material-sigma: Same for multiple surfaces (summed orientation / tilt / peak power). Alias: `broadband-multi`                                                                                                                            |
    | :octicons-command-palette-24: [**`series multiple-surfaces-with-battery`**](photovoltaic-multiple-surfaces-battery.md) | :material-battery-charging::material-sigma: Multiple surfaces with battery                                                                                                                                                         |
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
pvgis energy --help
```