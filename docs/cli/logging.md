---
icon: material/notebook-edit-outline
title: Logging
description: Welcome in PVGIS' CLI
tags:
  - How-To
  - CLI
  - Logging
---

!!! danger

    Explain :

    - `llllll`
    - `--log`
    - `--log-rich`
    - `--log-file`
    - Difference against debugging

Say we query a NetCDF file for a few timestamps

``` bash exec="true" result="ansi" source="material-block"
pvgis series select \
    era5_t2m_over_esti_jrc.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2005-12-31 12:00:00, 2006-12-31 12:00:00,2007-12-31 12:00:00,2008-12-31 12:00:00,2013-12-31 12:00:00'
```

We can use some logging flags to get details around several steps of the
requested operation. In example, let's add `-l` to the same command

``` bash exec="true" result="ansi" source="material-block" hl_lines="6"
pvgis series select \
    era5_t2m_over_esti_jrc.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2005-12-31 12:00:00, 2006-12-31 12:00:00,2007-12-31 12:00:00,2008-12-31 12:00:00,2009-12-31 12:00:00' \
    -l
```

We can also try `--log`

``` bash exec="true" result="ansi" source="material-block" hl_lines="1"
pvgis --log series \
    select \
    era5_t2m_over_esti_jrc.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2005-12-31 12:00:00, 2006-12-31 12:00:00,2007-12-31 12:00:00,2008-12-31 12:00:00,2009-12-31 12:00:00'
```

or even `--log-rich`

``` bash exec="true" result="ansi" source="material-block" hl_lines="1"
pvgis --log-rich series \
    select \
    era5_t2m_over_esti_jrc.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2005-12-31 12:00:00, 2006-12-31 12:00:00,2007-12-31 12:00:00,2008-12-31 12:00:00,2009-12-31 12:00:00'
```

Finally, we can export to a log file via `--log-file series_select.log`

``` bash exec="true" result="ansi" source="material-block" hl_lines="1"
pvgis --log-file ./docs/data/series_select.log \
    series select \
    era5_t2m_over_esti_jrc.nc \
    8.628 45.812 \
    --neighbor-lookup nearest \
    '2005-12-31 12:00:00, 2006-12-31 12:00:00,2007-12-31 12:00:00,2008-12-31 12:00:00,2009-12-31 12:00:00'
```

??? note "The log file"

    --8<-- "../data/series_select.log"
