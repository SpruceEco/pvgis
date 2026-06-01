---
icon: simple/liberadotchat
title: Diffuse irradiance
tags:
  - How-To
  - CLI
  - Diffuse Solar Irradiance
  - Sky-Reflected
  - Sky-Diffuse
hide:
  - toc
---

This page overviews how-to work with the `irradiance diffuse` sub-commands
`inclined`, `horizontal` and `from-global-and-direct-irradiance`
which supports reading the global and direct irradiance components
from external time series.

!!! tip

    Diffuse irradiance is also known as sky-reflected or sky-diffuse irradiance.

To begin with,
let's see the available subcommands by running

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance diffuse --help
```

## Diffuse inclined

Let's calculate the direct inclined irradiance over the location at 
(longitude, latitude, elevation) = $$8.628 45.812 214$$


``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance diffuse inclined \
    8.628 45.812 214 \
    --start-time '2010-01-27' \
    --end-time '2010-01-28'
```

or indeed a bit more detailed

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance diffuse inclined \
    8.628 45.812 214 \
    --start-time '2010-01-27' \
    --end-time '2010-01-28' \
    -v
```

We can do this for 2 years, for example, and add a quick plot along with a
fingerprint which can be handy to verify the output in case we want to
reproduce it

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance diffuse inclined \
    8.628 45.812 214 \
    --start-time '2010-01-01' \
    --end-time '2011-12-31' \
    --fingerprint \
    --uniplot \
    --quiet
```

## Diffuse horizontal

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance diffuse horizontal \
    8.628 45.812 214 \
    --start-time '2013-06-01' \
    --end-time '2013-06-02' \
    -vvvvv
```

## Reading external time series of global and direct irradiance

We can also use external time series of irradiance to get the diffuse horizontal irradiance like in the example bellow:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance diffuse horizontal-from-external-series \
    data/sample_sarah3_sis_over_esti.nc \
    data/sample_sarah3_sid_over_esti.nc \
    8.628 45.812 \
    --start-time '2014-01-01' \
    --end-time '2014-12-31' \
    --quiet \
    --uniplot
```
