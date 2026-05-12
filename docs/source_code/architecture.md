---
icon: fontawesome/solid/diagram-project
title: Architecture
tags:
  - pvgis
  - Python
  - Dependencies
  - Dependency Tree
---

# Simplified graph

```mermaid
%%{init: {"themeCSS": ".label, .nodeLabel, .edgeLabel, .label text, .nodeLabel text, .edgeLabel text, text, tspan, foreignObject, foreignObject div, foreignObject span { fill: #000 !important; color: #000 !important; } .edgePath .path, .flowchart-link, path.path, .path, .edge-thickness-normal, .edge-thickness-thick, .edge-pattern-solid, .edge-pattern-dotted, .edge-pattern-dashed { stroke: #000 !important; } marker path, .arrowheadPath, .arrowhead path, .marker { fill: #000 !important; stroke: #000 !important; }"}}%%
flowchart TB
    U@{ img: "/icons/user-outline.svg", label: "User", pos: "b", h: 36, constraint: "on" }
    WEB@{ img: "/icons/noun-transmission-control-protocol-6111114.svg", label: "Web API", pos: "b", h: 36, constraint: "on" }
    CLI@{ img: "/logos/typer.svg", label: "CLI", pos: "b", h: 36, constraint: "on" }
    API@{ img: "/icons/files.svg", label: "Core API", pos: "b", h: 36, constraint: "on" }

    subgraph ALGO[Algorithms]
        SP@{ img: "/icons/sun-angle-outline.svg", label: "Solar Position", pos: "b", h: 36, constraint: "on" }
        SI@{ img: "/icons/sun-wireless-outline.svg", label: "Solar Irradiance", pos: "b", h: 36, constraint: "on" }
        MV@{ img: "/icons/weather-partly-cloudy.svg", label: "Meteorological Variables", pos: "b", h: 36, constraint: "on" }
        PP@{ img: "/icons/noun-solar-panel-6862742.svg", label: "Photovoltaic Performance", pos: "b", h: 36, constraint: "on" }
    end

    subgraph DATA[Data Inputs]
        X@{ img: "/logos/Xarray_RGB.svg", label: "Xarray Input Layer", pos: "b", h: 36, constraint: "on" }
        GHI@{ img: "/icons/noun_global_horizontal_irradiance.svg", label: "Global Horizontal Irradiance", pos: "b", h: 36, constraint: "on" }
        DHI@{ img: "/icons/noun_direct_horizontal_irradiance.svg", label: "Direct Horizontal Irradiance", pos: "b", h: 36, constraint: "on" }
        T@{ img: "/icons/thermometer.svg", label: "Temperature", pos: "b", h: 36, constraint: "on" }
        W@{ img: "/icons/noun-windsock-4502486.svg", label: "Wind Speed", pos: "b", h: 36, constraint: "on" }
    end

    subgraph LIBS[Libraries]
        NP@{ img: "/logos/numpy.svg", label: "NumPy", pos: "b", h: 36, constraint: "on" }
        PD@{ img: "/logos/pandas.svg", label: "Pandas", pos: "b", h: 36, constraint: "on" }
        SC@{ img: "/logos/scipy.svg", label: "SciPy", pos: "b", h: 36, constraint: "on" }
        PYD@{ img: "/logos/pydantic.svg", label: "Pydantic", pos: "b", h: 36, constraint: "on" }
    end

    U --> WEB
    U --> CLI
    WEB --> API
    CLI --> API
    API --> SP --> SI --> MV --> PP
    PP --> API
    API --> WEB
    API --> CLI
    WEB --> U
    CLI --> U

    X --> SI
    X --> MV
    GHI --> SI
    DHI --> SI
    T --> MV
    W --> MV

    NP -.array computing.-> SI
    NP -.array computing.-> PP
    SC -.optimization.-> PP
    PD -.timestamping.-> API
    PYD -.validation.-> WEB
    PYD -.validation.-> CLI
```
