---
icon: material/location-enter
tags:
  - How-To
  - CLI
  - Introduction
  - Solar Position
  - Broadband Irradiance
  - Photovoltaic Power
hide:
  - toc
---

PVGIS estimates photovoltaic (PV) power output from irradiance and weather inputs.
The process can be understood as a simple pipeline: first compute solar geometry,
then compute irradiance on the panel, and finally convert irradiance into power.

<div class="grid cards" markdown>

- :material-map-marker-path: **Inputs**

    - Location, orientation, tilt
    - Time period
    - Irradiance data
    - Ambient temperature and wind speed

- :material-axis-arrow: **Solar Geometry**

    - Solar altitude and azimuth
    - Incidence angle on the panel
    - Horizon masks (sun above/below horizon)

- :material-weather-partly-cloudy: **Irradiance Components**

    - Direct irradiance
    - Diffuse sky-reflected irradiance
    - Ground-reflected irradiance
    - Total irradiance in plane

- :material-solar-power: **PV Conversion**

    - Efficiency coefficients
    - Module and system effects
    - Instantaneous PV power output
    - Energy yield over the selected period

</div>

```mermaid
flowchart TD
    A[Define period, location, orientation, and tilt] --> B[Compute solar altitude and azimuth]
    A --> H[Read ambient temperature and wind speed]
    B --> C[Compute incidence angle and horizon masks]

    C --> D[Direct irradiance component]
    C --> E[Diffuse sky-reflected component]
    C --> F[Ground-reflected component]

    D --> G[Total in-plane irradiance]
    E --> G
    F --> G

    H --> I[Derive efficiency coefficients]
    G --> I

    I --> J[Estimate PV power output]
    J --> K[Aggregate over time to obtain energy yield]
```

In short, PVGIS combines solar position, irradiance components, and weather-dependent
efficiency effects to produce accurate, time-resolved PV power estimates
for user-defined conditions and surface orientations.

??? "Introduction in the commmand line"

    ``` bash exec="true" result="ansi" source="block" width="120"
    pvgis power introduction
    ```
