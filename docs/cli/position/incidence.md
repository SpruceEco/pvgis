---
icon: material/angle-acute
title: Solar Incidence
tags:
  - How-To
  - CLI
  - Solar Incidence Angle
hide:
  - toc
---

`#!bash pvgis`
can calculate the solar incidence angle for a givel location and moment in
time.

``` bash exec="true" result="ansi" source="above"
pvgis position incidence 8.627626 45.812233 180 45 '2020-01-01 15:00:00' -v
```

Also get the output in degrees (`°`) using:

``` bash exec="true" result="ansi" source="above" hl_lines="4"
pvgis position incidence \
8.627626 45.812233 180 45 \
'2020-01-01 15:00:00' \
-aou degrees \
-v
```

And get a fingerprint using the `--fingerprint` option:

``` bash exec="true" result="ansi" source="above" hl_lines="5"
pvgis position incidence \
8.627626 45.812233 180 45 \
'2020-01-01 15:00:00' \
-aou degrees \
--fingerprint \
-v
```