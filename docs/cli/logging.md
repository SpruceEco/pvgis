---
icon: material/notebook-edit-outline
title: Logging
description: Welcome in PVGIS' CLI
tags:
  - How-To
  - CLI
  - Logging
---

Say we query a NetCDF file for a few timestamps

``` bash exec="true" result="ansi" source="material-block" width="120"
pvgis series select \
    data/sample_era5landplus_t2m_over_esti.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2014-12-31 12:00:00, 2015-12-31 12:00:00,2016-12-31 12:00:00,2017-12-31 12:00:00,2018-12-31 12:00:00'
```

We can use some logging flags to get details around several steps of the
requested operation. In example, let's add `-l` to the same command

``` bash exec="true" result="ansi" source="material-block" width="120" hl_lines="6"
pvgis series select \
    data/sample_era5landplus_t2m_over_esti.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2014-12-31 12:00:00, 2015-12-31 12:00:00,2016-12-31 12:00:00,2017-12-31 12:00:00,2018-12-31 12:00:00' \
    -l
```

We can also try `--log`

``` bash exec="true" result="ansi" source="material-block" width="120" hl_lines="1"
pvgis --log series \
    select \
    data/sample_era5landplus_t2m_over_esti.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2014-12-31 12:00:00, 2015-12-31 12:00:00,2016-12-31 12:00:00,2017-12-31 12:00:00,2018-12-31 12:00:00'
```

or even `--log-rich`

``` bash exec="true" result="ansi" source="material-block" width="120" hl_lines="1"
pvgis --log-rich series \
    select \
    data/sample_era5landplus_t2m_over_esti.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2014-12-31 12:00:00, 2015-12-31 12:00:00,2016-12-31 12:00:00,2017-12-31 12:00:00,2018-12-31 12:00:00'
```

Finally, we can export to a log file via `--log-file series_select.log` and increase the level using `-llll`

``` bash exec="true" result="ansi" source="material-block" width="120" hl_lines="1"
pvgis --log-file ./docs/data/series_select.log \
    -llll \
    series select \
    data/sample_era5landplus_t2m_over_esti.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2014-12-31 12:00:00, 2015-12-31 12:00:00,2016-12-31 12:00:00,2017-12-31 12:00:00,2018-12-31 12:00:00'
```

??? note "The log file"

    --8<-- "docs/data/series_select.log"
