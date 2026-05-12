---
icon: material/sun-angle
title: Solar Position
tags:
  - Reference
  - Solar Position
  - Introduction
hide:
  - toc
---

The amount of solar irradiance incident on a _solar surface_
at any moment and location
depends fundamentally on the
==Solar Incidence== angle.
This angle
governs how much sunlight actually reaches the surface
and, consequently, the generated photovoltaic power.

!!! tip

    PVGIS CLI offers a primer on the solar position parameters.
    Inform yourself using the `pvgis position introduction` command.
    See [pvgis position introduction](../cli/position/introduction.md)

To calculate the critical ==solar incidence== angle,
PVGIS requires the relative _Latitude_ and _Longitude_ coordinates
of the surface in question,
its ==Surface Tilt== and ==Surface Orientation== angles,
as well as the ==Solar Declination== and the ==Solar Hour== angles
both of which are derived from the _timestamp_ of interest.

!!! hint "What is Solar Position?"

    Practically speaking,
    _Solar Position_
    consists of a series of angular measurements
    between the position of the sun in the sky
    and a location on the surface of the earth
    for a moment or a series of moments in time.


```mermaid
%%{init: {"themeCSS": ".label, .nodeLabel, .edgeLabel, .label text, .nodeLabel text, .edgeLabel text, text, tspan, foreignObject, foreignObject div, foreignObject span { fill: #000 !important; color: #000 !important; } .edgePath .path, .flowchart-link, path.path, .path, .edge-thickness-normal, .edge-thickness-thick, .edge-pattern-solid, .edge-pattern-dotted, .edge-pattern-dashed { stroke: #000 !important; } marker path, .arrowheadPath, .arrowhead path, .marker { fill: #000 !important; stroke: #000 !important; }"}}%%
flowchart RL
    FY@{ img: "/icons/fractional-year.svg", label: "Fractional Year", pos: "b", h: 36, constraint: "on" } --> EOT
    EOT@{ img: "/icons/noun-clock.svg", label: "Equation of Time", pos: "b", h: 36, constraint: "on" } --> TO
    TO@{ img: "/icons/map-clock.svg", label: "Time Offset", pos: "b", h: 36, constraint: "on" } --> TST
    TST@{ img: "/icons/solar-time.svg", label: "True Solar Time", pos: "b", h: 36, constraint: "on" } --> SHA
    SD@{ img: "/icons/earth_to_sun_angle.svg", label: "Solar Declination", pos: "b", h: 36, constraint: "on" }
    SZ@{ img: "/icons/solar-zenith.svg", label: "Solar Zenith", pos: "b", h: 36, constraint: "on" }
    SA@{ img: "/icons/sun-angle-outline.svg", label: "Solar Altitude", pos: "b", h: 36, constraint: "on" }
    SAZ@{ img: "/icons/sun-compass.svg", label: "Solar Azimuth", pos: "b", h: 36, constraint: "on" }
    SI@{ img: "/icons/noun_global_horizontal_irradiance_new.svg", label: "Solar Incidence", pos: "b", h: 36, constraint: "on" }
    SHA@{ img: "/icons/solar-hour-angle.svg", label: "Solar Hour Angle", pos: "b", h: 36, constraint: "on" }
    FY --> SD
    SHA --> SZ
    SD --> SZ
    SZ --> SA
    SZ --> SAZ
    SD --> SAZ
    SZ --> SI
    SAZ --> SI
    classDef noBox fill:transparent,stroke:transparent,color:#000000;
    class FY,EOT,TO,TST,SHA,SD,SZ,SA,SAZ,SI noBox;
```

In order to calculate the solar incidence angle,
we go through a series of solar position angles
in the following order:

1. Fractional year
2. Equation of Time
3. Time Offset
4. True Solar Time
5. Solar declination
6. Solar zenith
7. Solar altitude
8. Solar azimuth
9. Solar incidence

!!! note "Mathematical sets"

    - Fractional year
      ⊂ Equation of time
      ⊂ Time offset
      ⊂ True solar time
      ⊂ Solar hour angle
    - Solar declination
      ⊂ Solar zenith
      ⊂ Solar altitude
      ⊂ Solar azimuth

### Fractional Year

![Fractional year]

The position of the Earth in its orbit around the sun
is expressed through the ==Fractional Year== angle,
measured in radians based solely on a moment in time (timestamp).

!!! Notes

    - The function that calculates the fractional year considers leap years and converts timestamps into fractional values.
    - Other solar-positioning algorithms call this variable the "day angle".


### Equation of Time

![Equation of time]

The ==Equation of Time==, measured in minutes,
corrects for the eccentricity (or else non-circularity)
of the Earth's orbit and axial tilt.
This correction helps align civil time with actual solar position.

### Time Offset

![Time Offset]

The ==Time Offset== measured in minutes,
incorporates the ==Equation of Time==
and accounts for the variation of the ==Local Solar Time== (LST)
within a given time zone
due to longitude variations.

### True Solar Time

![True solar time]

Next is
the ==True solar time==,
also known as _apparent solar time_,
on which the calculation of the ==Solar hour== angle depends.


### Solar Hour Angle

![Solar Hour Angle]

The ==Solar Hour== angle
measures the Earth's rotation
and indicates the time of the day relative to the position of the sun.
It is based on longitude and timestamp, and by definition
the solar hour angle is:

    - 0° at solar noon
    - negative in the morning
    - positive in the afternoon

!!! note "Useful to know"

    Since the Earth rotates 15° per hour (or pi/12 radians),
    each hour away from solar noon
    corresponds to an angular motion of the sun in the sky of 15°.
    In practice, the calculation converts a timestamp into solar time.

!!! hint "Order of dependent calculations"

    - Fractional year ⊂ Equation of time ⊂ Time offset ⊂ True solar time ⊂ Solar hour angle
    - Solar declination ⊂ Solar zenith ⊂ Solar altitude ⊂ Solar azimuth

### Solar Declination

![Solar Declination]

The ==Solar Declination== angle,
depending on the algorithm,
requires only the ==Fractional Year==
_or in addition_
the _Eccentricity correction factor_
and the _Perigee offset_.

!!! hint "Alternative algorithm and Order of dependency"

    NOAA and Jenčo/Hofierka define variants -- see algorithm notes for details.

    - Fractional year ⊂ Solar declination  **NOAA**
    or
    - (Fractional year, Eccentricity correction, Perigee offset) ⊂ Solar declination  **Jenčo/Hofierka**

## Solar Zenith

![Solar Zenith]

The ==Solar Zenith== angle links
time, position, and solar geometry
and is used for both direct and indirect irradiance models.

## Solar Altitude

![Solar Altitude]

The ==Solar Altitude==
is the complement of the solar zenith angle.
It defines how high the sun is above the horizon.

## Solar Azimuth

![Solar Azimuth]

The ==Solar Azimuth== specifies the _compass direction_ toward the sun.
It combines the hour angle, latitude, and declination.

## Solar Incidence

![Solar Incidence]

The solar incidence angle
comprises all previous angles
and defines the projection of sunlight
onto the plane of the solar surface.

## Default algoriths

The default algorithms for
solar timing,
positioning
and the definition of the incidence angle
are:

- `solar_time_model` is set to Milne1921 (see `pvgisprototype.constants`: `SOLAR_TIME_ALGORITHM_DEFAULT`).
    - Calculates apparent solar time based on the Equation of Time by Milne (1921).

- `solar_position_model` is set to NOAA's equation for solar position (see `SOLAR_POSITION_ALGORITHM_DEFAULT`).
- `solar_incidence_model` is set to Iqbal (see `SolarIncidenceModel.iqbal`).


## Atmospheric refraction

Following the NOAA solar geometry equations,
the calculation of the solar incidence angle
requires all of the following angular quantities:

- altitude, which in turn requires the hour angle and the zenith angle
- zenith, which in turn requires the solar declination angle (sun-Earth)
- azimuth
- surface tilt
- latitude
- hour angle
- relative longitude

Mathematically speaking,
the point where refraction plays a role is the solar zenith angle.
The zenith angle is adjusted based on some method of atmospheric refraction
and the solar altitude angle
(high altitude above horizon, low altitude above horizon and altitude below horizon).
While the adjustment isn't large in absolute terms,
it is part of the solar geometry system and may impact the analysis,
especially when it comes to the amount of irradiance
close to sunrise and sunset.

[Fractional year]: ../icons/fractional-year.svg
[Equation of time]: ../icons/noun-clock.svg
[Time Offset]: ../icons/map-clock.svg
[True solar time]: ../icons/solar-time.svg
[Solar Hour Angle]: ../icons/solar-hour-angle.svg
[Solar Declination]: ../icons/earth_to_sun_angle.svg
[Solar Zenith]: ../icons/solar-zenith.svg
[Solar Altitude]: ../icons/sun-angle-outline.svg
[Solar Azimuth]: ../icons/sun-compass.svg
[Solar Incidence]: ../icons/noun_global_horizontal_irradiance_new.svg
