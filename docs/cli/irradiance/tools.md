---
icon: material/tools
title: Irradiance
tags:
  - CLI
  - Tools
  - Solar Irradiance
hide:
  - toc
---

With PVGIS,
you can calculate individual solar irradiance components at will. Almost!
While effort has been put to set sane default values for optional parameters,
there are many parameters at your fingertips.

<div class="grid cards" markdown>

- :octicons-command-palette-24: **`irradiance`** :material-sun-wireless: Estimate the solar irradiance incident on a solar surface

    ---

    | Subcommand                                                                         | Description                                                   |
    |------------------------------------------------------------------------------------|---------------------------------------------------------------|
    | :octicons-command-palette-24: [**`introduction`**](introduction.md)                | :fontawesome-solid-info: A short primer on solar irradiance   |
    | :octicons-command-palette-24: [**`global`**](global.md)                            | ⸾ Calculate the global irradiance                             |
    | :octicons-command-palette-24: [**`direct`**](direct.md)                            | ⇣ Calculate the direct irradiance                             |
    | :octicons-command-palette-24: [**`diffuse`**](diffuse.md)                          | 🗤 Calculate the diffuse irradiance                            |
    | :octicons-command-palette-24: [**`ground-reflected`**](ground_reflected.md)                      | ☈ Calculate the clear-sky ground reflected irradiance         |
    | :octicons-command-palette-24: [**`extraterrestrial`**](others.md#extraterrestrial) | ☀ Calculate the extraterrestrial normal irradiance            |
    | :octicons-command-palette-24: [**`reflectivity`**](others.md#loss)                 | ⦟ Calculate the reflectivity loss factor. Yet not implemented! |
    | :octicons-command-palette-24: [**`limits`**](others.md#limits)                     | [] Calculate physically possible irradiance limits            |

</div>

We can see the list of available subcommands for `irradiance` by running

``` bash exec="true" result="ansi" source="above"
pvgis irradiance --help
```
