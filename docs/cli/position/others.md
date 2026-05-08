---
icon: material/tools
title: Other solar position tools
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

Below is a collection of tools for solar positioning.

# Solar declination

To retrieve the solar declination for one day:

``` bash exec="true" result="ansi" source="above"
pvgis position declination \
--start-time '2020-01-01' \
--end-time '2020-01-02'
```

# Solar hour angle

To retrieve the solar hour angle for a few hours:

``` bash exec="true" result="ansi" source="above"
pvgis position hour-angle \
8.628 \
--start-time '2020-01-01 11:00:00' \
--end-time '2020-01-02 19:00:00'
```

# Solar event

Get important solar events by passing the `--event` option:

``` bash exec="true" result="ansi" source="above" hl_lines="5"
pvgis position event \
8.628 45.812 \
--start-time '2021-06-20' \
--end-time '2021-06-22' \
--event all
```

# Solar zenith

Compute the solar zenith over a period of time:

``` bash exec="true" result="ansi" source="above"
pvgis position zenith \
8.628 45.812 \
--start-time '2021-06-20' \
--end-time '2021-06-22'
```

# Solar altitude

Compute the solar altitude over a period of time:

``` bash exec="true" result="ansi" source="above"
pvgis position altitude \
8.628 45.812 \
--start-time '2021-06-20' \
--end-time '2021-06-22'
```

# Solar azimuth

Compute the solar azimuth over a period of time:

``` bash exec="true" result="ansi" source="above"
pvgis position azimuth \
8.628 45.812 \
--start-time '2021-06-20' \
--end-time '2021-06-22'
```
