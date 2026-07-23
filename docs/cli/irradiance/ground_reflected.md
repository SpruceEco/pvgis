---
icon: material/triangle-wave
title: Ground Reflected irradiance
tags:
  - How-To
  - CLI
  - Ground Reflected Solar Irradiance
  - Diffuse Solar Irradiance

hide:
  - toc
---

To begin with,
let's see the available command by running:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance ground-reflected --help
```

## Ground-reflected irradiance

Let's calculate the ground-reflected irradiance at the location
(longitude, latitude, elevation) = $$8.628 45.812 214$$

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance ground-reflected \
    8.628 45.812 214 \
    --start-time '2010-01-27' \
    --end-time '2010-01-28'
```

And here are the same results with more details:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance ground-reflected \
    8.628 45.812 214 \
    --start-time '2010-01-27' \
    --end-time '2010-01-28' \
    -vv
```

We can also run this for 2 years and add a quick plot along with a
fingerprint, which can be handy to verify the output if we want to
reproduce it:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance ground-reflected \
    8.628 45.812 214 \
    --start-time '2014-01-01' \
    --end-time '2014-12-31' \
    --quiet \
    --uniplot \
    --fingerprint
```

## Reading external time series of global horizontal irradiance

We can also use an external time series of global horizontal irradiance to
compute ground-reflected irradiance, as in the example below:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance ground-reflected \
    8.628 45.812 214 \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --start-time '2014-01-27' \
    --end-time '2014-01-28' \
    -vv
```

And a quick plot for a 2 year example from external series:

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis irradiance ground-reflected \
    8.628 45.812 214 \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --start-time '2014-01-01' \
    --end-time '2015-12-31' \
    --quiet \
    --uniplot
```