---
icon: material/weather-partly-rainy
title: TMY
tags:
  - CLI
  - Typical Meteorological Year
  - TMY
  - Meteorology
  - EPW
---

You can generate a Typical Meteorological Year (TMY) with the PVGIS CLI:

```bash exec="true" result="ansi" source="above"
pvgis meteo tmy --help
```

A TMY is assembled by selecting, for each calendar month, a historically
representative year from a multi-year meteorological record. Month selection
uses Finkelstein–Schafer statistics and a weighting scheme over one or more
meteorological variables. The assembled TMY keeps the native timestep of the
input series (for example half-hourly or hourly).

Construction follows [ISO 15927-4:2005](https://www.iso.org/standard/41371.html)
§5.2–5.3 in two stages: **(a)** select the typical months, then **(b)** adjust
the joins so the year of hourly values keeps means, frequency distributions,
and within-month correlations as close as possible to the long-term calendar
months (see [Month-boundary smoothing](#month-boundary-smoothing)).

## Time resolution and `--frequency`

| Stage | Requirement |
|-------|-------------|
| TMY input | Daily or finer (half-hourly, hourly, …). Weekly or coarser series are rejected. |
| TMY assembly | Native sample period of the input is preserved. The series is always a **365-day** year: 29 February is omitted if a typical February came from a leap year. |
| Synthesised reference grid | When constants or clear-sky values are expanded without a temperature file, the time axis is built from `--start-time` / `--end-time` at `--frequency` (default `h`). |
| NetCDF files | The file’s native timestep is used; `--frequency` does not override it. |
| EPW export (`--epw`) | The assembled TMY must be **hourly** (8760 values). |

Month selection always works on **daily statistics** derived from the input
(hourly values are aggregated to daily mean, maximum, or minimum before the
Finkelstein–Schafer comparison).

## Inputs

Each meteorological quantity is passed through its own `--*-series` option.
Files are assumed to hold a single data variable, selected automatically.
Longitude and latitude must be valid for every file (within nearest-neighbour
tolerance).

| Option | Role in TMY | Notes |
|--------|-------------|-------|
| `--temperature-series` | Dry-bulb temperature (°C) | Always in the output. Reference time/grid when expanding constants |
| `--dew-point-temperature-series` | Dew-point temperature (°C) | Used when the weighting scheme includes dew point, and to simulate surface thermal radiation when that file is omitted |
| `--relative-humidity-series` | Relative humidity (%) | Used by schemes that weight it, and to simulate dew point |
| `--wind-speed-series` | Wind speed (m/s) | Always in the output. Also used for the ISO wind tie-break |
| `--wind-direction-series` | Wind direction (degrees, 0–360) | Always copied onto the selected months when a file is given. The EPW field is 999 when omitted |
| `--global-horizontal-irradiance-series` | Global horizontal irradiance (SIS / GHI) | Always in the output. Clear-sky fallback when omitted |
| `--direct-horizontal-irradiance-series` | Direct **horizontal** irradiance (SID / BHI) | Always in the output as BHI, and converted to BNI (direct normal). Clear-sky fallback when omitted |
| `--surface-thermal-radiation-series` | Surface thermal radiation downwards (STRD) | Always in the output. Simulated from temperature and dew point when omitted |
| `--surface-pressure-series` | Surface pressure | Always in the output. Constant from `--elevation` when omitted |

Temperature, dew point, relative humidity, and wind speed accept a NetCDF file,
array-like values, or a constant. When omitted, a default constant is used and
a warning is logged.

### Series in every output

The weighting scheme chooses the typical months. The summary table, the series
CSV, and `--uniplot` then carry the same fixed hourly series on those months,
for every scheme. Column order for irradiance is **GHI, BHI, DHI, BNI**, then
temperature, wind, pressure, and longwave. `-vv` adds other scored series.
`-vvv` further appends solar altitude (solar position; units from
`--angle-output-units` / `-aou`). The EPW radiation fields follow the EPW
layout (GHI, BNI, DHI); see [EPW](#epw). The EPW fields do not change with
`-v`.

| Order | Series | Source |
|------:|--------|--------|
| 1 | Global horizontal irradiance (GHI) | `--global-horizontal-irradiance-series` or clear-sky |
| 2 | Direct horizontal irradiance (BHI / SID) | `--direct-horizontal-irradiance-series` or clear-sky |
| 3 | Diffuse horizontal irradiance (DHI) | `max(GHI − BHI, 0)` |
| 4 | Direct normal irradiance (BNI) | BHI ÷ sin(solar altitude) on the assembled TMY clock |
| 5 | Dry-bulb temperature | `--temperature-series` |
| 6 | Wind speed | `--wind-speed-series` |
| 7 | Wind direction | `--wind-direction-series` when given |
| 8 | Surface pressure | `--surface-pressure-series` or from `--elevation` |
| 9 | Surface thermal radiation downwards | `--surface-thermal-radiation-series` or simulated |

### Month-boundary smoothing

Join smoothing is **always** applied, exactly as ISO 15927-4 stage (b)
requires: after the typical months are selected and the hourly series are
assembled on those month. More specificaly, the last eight hours of each month and the first
eight hours of the next are adjusted by interpolation (including
December→January) so the joins are not abrupt. Solar radiation (GHI, BHI,
DHI, BNI) is not smoothed ([Huld et al., 2018](https://doi.org/10.3390/atmos9020053)).

### Direct horizontal vs direct normal

Provide beam irradiance as **horizontal** values via
`--direct-horizontal-irradiance-series` (for example SARAH-3 SID). There is no
CLI option to supply direct normal or diffuse as input series.

Both **BHI** and **BNI** are always in the fixed output. BNI is derived once
from the assembled BHI with the PVGIS solar geometry:

\[
\mathrm{BNI} = \frac{\mathrm{BHI}}{\sin(\alpha)}
\quad (\alpha = \text{solar altitude};\; \mathrm{BNI}=0 \text{ when } \alpha \le 0)
\]

When an irradiance file is omitted, clear-sky
fills GHI and/or BHI (using `--elevation`) before the same DHI/BNI steps.

### Provided files vs clear-sky defaults

Clear-sky fills an irradiance component that has no file. A file that is not
part of the weighting scheme is still copied onto the selected months.

| Files provided | Month selection | Fixed irradiance output |
|-------------|-----------------|-------------------------|
| GHI / SIS file only | GHI from file when weighted | GHI from file; clear-sky BHI; DHI = GHI − BHI; BNI from BHI |
| GHI / SIS + BHI / SID files | GHI and/or BNI score from those files when the scheme weights them | GHI and BHI from files; DHI = GHI − BHI; BNI from BHI |
| No irradiance files | Clear-sky GHI when weighted | Clear-sky GHI and BHI; DHI and BNI derived as above |

## Weighting schemes

Choose the month-selection weights with `--weighting-scheme`.

- Named schemes `ISO-TMY`, `Sandia`, and `NSRDB-TMY`. `NSRDB-TMY` is
  the NSRDB TMY weight column in [Wilcox and Marion (2008)](https://doi.org/10.2172/928611), Table 2-1, used
  for both TMY2 and TMY3. `NSRDB-TMY`, `TMY2`, and `TMY3` are accepted as aliases.
- Literature aliases such as `Pusat2015`, `Lund1995Pissimanis1988`, or bracket
  forms like `[50]` ([Sun et al., 2020](https://doi.org/10.1016/j.renene.2020.07.024),
  Table 1)
- PVGIS-legacy schemes (`PVGIS-legacy-ISO`, `PVGIS-legacy-PV`) when using
  `--finkelstein-schafer-method PVGIS-legacy-sorted`. These follow earlier versions of PVGIS' TMY (version <`5.3`) described by [Huld et al. (2018)](https://doi.org/10.3390/atmos9020053).

### References

`ISO-TMY`

: International Organization for Standardization. (2005). *ISO 15927-4:2005.
  Hygrothermal performance of buildings — Calculation and presentation of
  climatic data — Part 4: Hourly data for assessing the annual energy use for
  heating and cooling.* <https://www.iso.org/standard/41371.html>

`Sandia`

: Hall, I. J., Prairie, R. R., Anderson, H. E., & Boes, E. C. (1978).
  *Generation of Typical Meteorological Years for 26 SOLMET Stations.*
  SAND78-1601. Albuquerque, NM: Sandia National Laboratories.

`NSRDB-TMY`

: NSRDB TMY weights from [Wilcox and Marion (2008)](https://doi.org/10.2172/928611), Table 2-1, used for both
  TMY2 and TMY3. Marion, W., & Urban, K. (1995). *User's Manual for TMY2s
  (Typical Meteorological Years).* NREL/SP-463-7668. Wilcox, S., & Marion, W.
  (2008). *Users Manual for TMY3 Data Sets.* Technical Report
  NREL/TP-581-43156, Revised May 2008.
  <https://doi.org/10.2172/928611>

`PVGIS-legacy-ISO`, `PVGIS-legacy-PV`

: Huld, T., Paietta, E., Zangheri, P., & Pinedo Pascua, I. (2018).
  *Assembling Typical Meteorological Year Data Sets for Building Energy
  Performance Using Reanalysis and Satellite-Based Data.* Atmosphere, 9(2),
  53. <https://doi.org/10.3390/atmos9020053>
  <https://www.mdpi.com/2073-4433/9/2/53>

!!! note

    Weights apply to **daily statistics**, not raw hourly samples.

Inspect weights without running a full TMY calculation. The optional
positional argument is a **meteorological variable** (filter one weight);
the scheme is always `--weighting-scheme` (default `ISO-TMY`):

```bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis meteo weighting --weighting-scheme ISO-TMY
```

```bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis meteo weighting mean_global_horizontal_irradiance --weighting-scheme ISO-TMY
```

```bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis meteo weighting --weighting-scheme Sandia
```

```bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis meteo weighting --weighting-scheme NSRDB-TMY
```

`PVGIS-legacy-ISO` scores temperature, relative humidity, and GHI (equal
weights). `PVGIS-legacy-PV` scores temperature (0.05), the legacy beam
coefficient (0.75; daily series built from horizontal SID/DHI as in
`tmy_hourly`), and diffuse (0.20). Neither legacy scheme scores true DNI for
month selection; published BNI still comes from the fixed-output conversion.

## Examples

The sample commands below use the Esti NetCDF set under `data/`, including
`--time-offset` from the SARAH-3 auxiliary time-offset file where satellite
irradiance is involved.

`ISO-TMY` with the available meteorological series:

```bash exec="true" result="ansi" source="above" width="120"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme ISO-TMY
```

### Legacy Finkelstein–Schafer (`PVGIS-legacy-sorted`)

Match earlier PVGIS ≤5.3 month selection with
`--finkelstein-schafer-method PVGIS-legacy-sorted` and a legacy scheme.
The fixed output (GHI, BHI, DHI, BNI, …) is the same path as for `ISO-TMY`.

```bash
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme PVGIS-legacy-ISO \
    --finkelstein-schafer-method PVGIS-legacy-sorted
```

```bash
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme PVGIS-legacy-PV \
    --finkelstein-schafer-method PVGIS-legacy-sorted
```

### Uniplot

Plot the assembled typical series in the terminal with `--uniplot`
(combine with `--quiet` to suppress the summary panels). Each variable is one
plot. The plots use the fixed series until `-vv`, which adds one plot for
each month-selection series. See [Verbosity](#verbosity).

```bash exec="true" result="ansi" source="above" width="120"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme ISO-TMY \
    --quiet \
    --uniplot
```

### Statistic plots

Write TMY and Finkelstein–Schafer statistic PNG files with
`--plot-statistic all` (output directory via `--plot-output-dir`):

```bash exec="true" result="ansi" source="above" width="120"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme ISO-TMY \
    --plot-statistic all \
    --plot-output-dir ./docs/images
```

Typical meteorological year plots for the ISO-TMY variables:

<figure markdown="span">
  ![Typical meteorological year — mean dry-bulb temperature](../../images/typical_meteorological_year_mean_dry_bulb_temperature.png){height=360px}
  <figcaption>Typical Meteorological Year — mean dry-bulb temperature</figcaption>
</figure>

<figure markdown="span">
  ![Typical meteorological year — mean relative humidity](../../images/typical_meteorological_year_mean_relative_humidity.png){height=360px}
  <figcaption>Typical Meteorological Year — mean relative humidity</figcaption>
</figure>

<figure markdown="span">
  ![Typical meteorological year — mean global horizontal irradiance](../../images/typical_meteorological_year_mean_global_horizontal_irradiance.png){height=360px}
  <figcaption>Typical Meteorological Year — mean global horizontal irradiance</figcaption>
</figure>

Finkelstein–Schafer diagnostic plots (temperature):

<figure markdown="span">
  ![Finkelstein–Schafer statistic — mean dry-bulb temperature](../../images/finkelstein_schafer_statistic_mean_dry_bulb_temperature.png){height=360px}
  <figcaption>Finkelstein–Schafer statistic — mean dry-bulb temperature</figcaption>
</figure>

<figure markdown="span">
  ![Ranked Finkelstein–Schafer statistic — mean dry-bulb temperature](../../images/ranked_finkelstein_schafer_statistic_mean_dry_bulb_temperature.png){height=360px}
  <figcaption>Ranked Finkelstein–Schafer statistic — mean dry-bulb temperature</figcaption>
</figure>

<figure markdown="span">
  ![Daily statistics — mean dry-bulb temperature](../../images/daily_statistics_mean_dry_bulb_temperature.png){height=360px}
  <figcaption>Daily statistics — mean dry-bulb temperature</figcaption>
</figure>

## Outputs

Terminal output includes location, analysis period (with native **frequency** in
the time panel), timezone, irradiance time offset, method (weighting scheme,
daily-statistic weights, and variables), and typical-month aggregates.

Calculations use UTC internally. `--timezone` sets how period bounds appear in
the terminal panels, and how `--start-time` / `--end-time` are interpreted
when provided. The series CSV writes the source hour in `Datetime`, rounded to
a whole second, and that shift in `Time Offset` as `MM:SS.z`. The month→year
selection CSV has no timestamps. EPW `LOCATION` always uses the site’s local
**standard-time** offset from latitude and longitude, regardless of
`--timezone`.

### CSV

`--csv` writes two files. The month-to-year file lists the source year of each
typical month and does not change with `-v`. The series file holds the hourly
values. `Datetime` is the source hour rounded to a whole second
(`YYYY-MM-DD HH:MM:SS`). `Time Offset`, the next column, is the shift applied
to that hour as `MM:SS.z` (`00:00.0`, `-30:00.0`, `10:37.6`) and is the same
on every row.
`--timezone` does not rewrite either column. The remaining columns are the
fixed series until `-vv`, which adds the month-selection series. See
[Verbosity](#verbosity).

```bash exec="true" result="ansi" source="block" width="120" hl_lines="14"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme ISO-TMY \
    --csv docs/data/tmy.csv
```

??? note "tmy.csv"

    ```python exec="true"
    from pandas import read_csv

    print(read_csv("docs/data/tmy.csv").to_markdown(index=False))
    ```

??? note "tmy.series.csv (first 24 hours)"

    ```python exec="true"
    from pandas import read_csv

    print(
        read_csv(
            "docs/data/tmy.series.csv",
            nrows=24,
            dtype={"Datetime": str, "Time Offset": str},
        ).to_markdown(index=False)
    )
    ```

### EPW

EnergyPlus Weather (EPW) export writes a fixed **8760-hour** year. Request it
with `--epw`. The assembled TMY must be hourly; sub-daily TMY (for example
30-minute) must be resampled before EPW export.

The EPW file is filled from those same hourly series. Relative humidity and
dew point are still written: dew point comes from
`--dew-point-temperature-series` when that option is a file, and otherwise
from temperature and relative humidity. Surface pressure comes from
`--surface-pressure-series` or from `--elevation`. Surface thermal radiation
comes from `--surface-thermal-radiation-series` or from temperature and dew
point.

Wind direction is field 20 of each data row, in whole degrees. It is taken
from `--wind-direction-series` after the series is copied onto the selected
months. With no file, the field is `999`.

The TMY table/series CSV carry **both** BHI and BNI. The EPW file follows the
EPW layout: global horizontal, **direct normal** (field 14), and diffuse
horizontal. BNI in EPW is the same fixed-output conversion from assembled BHI
(the exporter is told the beam is already normal). Diffuse in EPW is the
derived `GHI − BHI` series. The timestamp index is generated once: from the
irradiance file when one is given, otherwise from `--start-time` and
`--end-time`. `--time-offset` is applied to that index at generation, and
every series is read on it.

```bash exec="true" result="ansi" source="block" width="120" hl_lines="15"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --elevation 255 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme ISO-TMY \
    --epw tmy.epw
```

EPW with defaults only (constants for temperature/RH, clear-sky irradiance, synthesised
hourly grid) also works, but irradiance in the file reflects the clear-sky
model rather than measured data:

```bash exec="true" result="ansi" source="block" width="120" hl_lines="7"
pvgis meteo tmy 8.6 45.8 \
    --start-time 2005-01-01 \
    --end-time 2025-12-31 \
    --frequency h \
    --elevation 255 \
    --time-offset 0.233 \
    --epw tmy.epw
```

??? note "tmy.epw (header and first day)"

    ```bash exec="true" result="text"
    head -n 32 tmy.epw
    ```

`--time-offset` accepts a float in hours (default `0`) or a NetCDF
path sampled at the requested location (for example SARAH-3 auxiliary time
offset). The value must stay within ±59:59 (mm:ss). It is applied once, when
the timestamp index is generated. The same
value is recorded in the EPW header comment. EPW year, month, day, and hour
stay whole hours; the minute column stays 0.

### Fingerprint

Request a fingerprint of the assembled typical series with `--fingerprint`
(combine with `--quiet` to suppress the summary panels):

```bash exec="true" result="ansi" source="block" width="120" hl_lines="15 16"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme ISO-TMY \
    --quiet \
    --fingerprint
```

### QR code

```bash exec="true" result="ansi" source="block" width="120" hl_lines="15"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme ISO-TMY \
    --qr Image
```

The QR payload summarises typical months and years, weighting scheme,
algorithm, PVGIS metadata, and a fingerprint of the typical timeseries.

### Verbosity

Each `-v` adds output. The monthly summary, the hourly table, the series CSV,
and `--uniplot` all use the same series set. The hourly table’s first column
is `Datetime`, shown to the second. `--quiet` suppresses the panels,
the monthly summary, and the hourly table. `--csv` and `--uniplot` still have
to be requested.

| Level | Terminal | Series CSV | Uniplot |
|-------|----------|------------|---------|
| no `-v` | Location, time, and the monthly means of the fixed series | Fixed hourly series | One plot per fixed series |
| `-v` | Also the hourly table of those fixed series | Same fixed hourly series | Same fixed series |
| `-vv` | Monthly summary: scored series not already in the fixed set. Hourly table: the same | Extra scored columns | One extra plot per extra series |
| `-vvv` | Same as `-vv`, plus solar altitude last on the hourly table | Same as `-vv`, plus solar altitude | Same as `-vv`, plus one solar-altitude plot |

The month-to-year CSV is only `Month` and `Year`. It does not gain columns
with `-v`. The EPW fields do not change with `-v`.

```bash hl_lines="15"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme ISO-TMY \
    -v
```

??? note "See output"

    ```bash exec="true" result="ansi" source="block" width="120" hl_lines="15"
    pvgis meteo tmy 8.6 45.8 \
        --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
        --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
        --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
        --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
        --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
        --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
        --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
        --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
        --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
        --start-time 2014-01-01 \
        --end-time 2016-12-31 \
        --time-offset data/sample_auxilary_time_offset_over_esti.nc \
        --weighting-scheme ISO-TMY \
        -v
    ```

`-vvv` and `-aou degrees` add solar altitude in degrees on the hourly series
CSV (after any `-vv` scored columns):

```bash hl_lines="15 16"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
    --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
    --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --weighting-scheme ISO-TMY \
    -vvv -aou degrees \
    --csv docs/data/tmy.csv
```

??? note "See output"

    ```bash exec="true" result="ansi" source="block" width="120" hl_lines="15 16"
    pvgis meteo tmy 8.6 45.8 \
        --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
        --dew-point-temperature-series data/sample_era5landplus_d2m_over_esti.nc \
        --relative-humidity-series data/sample_era5landplus_rh2m_over_esti.nc \
        --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
        --wind-direction-series data/sample_era5landplus_wind_direction_10m_over_esti.nc \
        --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
        --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
        --surface-thermal-radiation-series data/sample_era5landplus_strd_over_esti.nc \
        --surface-pressure-series data/sample_era5landplus_slp_over_esti.nc \
        --start-time 2014-01-01 \
        --end-time 2016-12-31 \
        --time-offset data/sample_auxilary_time_offset_over_esti.nc \
        --weighting-scheme ISO-TMY \
        -vvv -aou degrees \
        --csv docs/data/tmy.csv
    ```
