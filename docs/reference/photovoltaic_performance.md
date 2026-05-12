---
icon: material/solar-power-variant
title: Photovoltaic Performance
tags:
  - Reference
  - Photovoltaic
  - Performance
  - Analysis
---

## Overview

A common way to judge a **photovoltaic (PV)** system is **energy** delivered over
a period (daily, monthly, or annual). Energy is the time integral of
**instantaneous power**: each power value is the best estimate of output at one
moment, given sun geometry, irradiance, temperature, and modelled losses.

| Quantity | Meaning |
|----------|---------|
| **Power** | Instantaneous electrical output (e.g. W) |
| **Energy** | Integral of power over time (e.g. Wh, kWh) |

## How PVGIS estimates PV power (overview)

Power is built from **in-plane irradiance**, then **effective irradiance** after
optical and spectral adjustments, then **conversion** using temperature-related
efficiency, and finally **system losses**. Sun position sets the **solar incidence
angle** on the collector; that angle links irradiance geometry to the beam
component on the surface.

| Step | What PVGIS does |
|------|-------------------|
| 1 | Choose the time span and time resolution for the series. |
| 2 | Compute **solar altitude** as a function of time and location. |
| 3 | Compute **solar azimuth** as a function of time and location. |
| 4 | Build **sun masks** (e.g. above horizon, very low sun, below horizon, shade if applicable). |
| 5 | Derive **direct** irradiance components on horizontal and inclined planes as required by the model chain. |
| 6 | Derive **diffuse** and **ground-reflected** components when the sun is above the horizon. |
| 7 | **Sum** direct, sky-diffuse, and ground-reflected terms into **global in-plane (GII)** irradiance. |
| 8 | Ingest **ambient temperature**, **wind speed**, and **spectral** inputs where the model uses them. |
| 9 | Apply **efficiency** (temperature and low-irradiance behaviour, technology-specific). |
| 10 | Form **power** as irradiance × effective performance, then apply **system loss** factors to obtain delivered output. |

### Performance chain

Delivered PV performance is estimated along a chain that starts from **in-plane
irradiance (II)**, adjusts it for reflectivity and spectral effects into
**effective irradiance (EI)**, converts **EI** to **photovoltaic power (PP)**
using module temperature and efficiency, and applies **system losses (SL)** to
produce the final output.

| Box label | Meaning |
|-----------|---------|
| In-Plane Irradiance **(II)** | In-plane irradiance into the chain |
| Reflectivity = *f*(Incidence) | Reflectivity effect **(RE)** |
| Spectral Factor | Spectral effect **(SE)** |
| Effective Irradiance **(EI) = II + RE + SE** | Effective irradiance after RE and SE |
| Module Temperature = *f*(Air Temperature, Wind Speed) | Temperature / low-irradiance effect **(TE)** |
| Photovoltaic Power **(PP) = EI + TE** | Power after EI and TE |
| System Loss **(SL)** | Loss step after **PP** |
| Final output **∑PP = PP + SL** | Delivered output |

| Arrow | Formula |
|-------|---------|
| **RE** | **RE = II × Reflectivity** |
| **SE** | **SE = II × Spectral factor** |
| **TE** | **TE = EI × Efficiency coefficients** |
| **SL** | **SL = P × System loss factor** |

```mermaid
%%{init: {"themeCSS": ".label, .nodeLabel, .edgeLabel, .label text, .nodeLabel text, .edgeLabel text, text, tspan, foreignObject, foreignObject div, foreignObject span { fill: #000 !important; color: #000 !important; } .edgePath .path, .flowchart-link, path.path, .path, .edge-thickness-normal, .edge-thickness-thick, .edge-pattern-solid, .edge-pattern-dotted, .edge-pattern-dashed { stroke: #000 !important; } marker path, .arrowheadPath, .arrowhead path, .marker { fill: #000 !important; stroke: #000 !important; }"}}%%
flowchart TB
    II@{ img: "/icons/sun-wireless-outline.svg", label: "In-plane irradiance (II)", pos: "b", h: 36, constraint: "on" }
    RE@{ img: "/icons/sun-angle-outline.svg", label: "Reflectivity = f(incidence)", pos: "b", h: 36, constraint: "on" }
    SE@{ img: "/icons/noun-sun-525998_modified.svg", label: "Spectral factor", pos: "b", h: 36, constraint: "on" }
    EI@{ img: "/icons/noun_global_horizontal_irradiance_new.svg", label: "EI = II + RE + SE", pos: "b", h: 36, constraint: "on" }
    TE@{ img: "/icons/thermometer.svg", label: "Module temp = f(Tair, wind)", pos: "b", h: 36, constraint: "on" }
    PP@{ img: "/icons/noun-solar-panel-6862742.svg", label: "PP = EI + TE", pos: "b", h: 36, constraint: "on" }
    SL@{ img: "/icons/noun-panel-4586042.svg", label: "System loss (SL)", pos: "b", h: 36, constraint: "on" }
    OUT@{ img: "/icons/noun-solar-energy-853048.svg", label: "Final output ∑PP = PP + SL", pos: "b", h: 36, constraint: "on" }

    II --> RE
    RE -->|II × Reflectivity| EI
    II --> SE
    SE -->|II × Spectral factor| EI
    EI --> TE
    TE -->|EI × Efficiency coeffs| PP
    PP --> SL
    SL -->|P × System loss| OUT

    classDef noBox fill:transparent,stroke:transparent,color:#000000;
    class II,RE,SE,EI,TE,PP,SL,OUT noBox;
```

## Power-rating model

The power-rating model in PVGIS [@Huld2011] is aimed especially at
**crystalline silicon** modules. Its coefficients are informed by indoor and
outdoor campaigns at the
[European Solar Test Installation (ESTI)](https://joint-research-centre.ec.europa.eu/european-solar-test-installation_en).
