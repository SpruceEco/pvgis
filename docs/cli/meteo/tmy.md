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
| `--temperature-series` | Dry-bulb temperature (°C) | Reference time/grid when expanding constants |
| `--dew-point-temperature-series` | Dew-point temperature (°C) | Used when the weighting scheme includes dew point |
| `--relative-humidity-series` | Relative humidity (%) | |
| `--wind-speed-series` | Wind speed (m/s) | Also used for ISO wind tie-break when relevant |
| `--global-horizontal-irradiance-series` | Global horizontal irradiance (SIS / GHI) | Clear-sky fallback when omitted |
| `--direct-horizontal-irradiance-series` | Direct **horizontal** irradiance (SID) | Clear-sky fallback when omitted; see [EPW](#epw) |
| `--surface-thermal-radiation-series` | Surface thermal radiation downwards | EPW export only |
| `--surface-pressure-series` | Surface pressure | EPW export only |

Temperature, dew point, relative humidity, and wind speed accept a NetCDF file,
array-like values, or a constant. When omitted, a default constant is used and
a warning is logged.

### Direct horizontal vs direct normal

Provide beam irradiance as **horizontal** values via
`--direct-horizontal-irradiance-series` (for example SARAH-3 SID).

- When the selected weighting scheme needs **direct normal irradiance**
  (DNI), PVGIS converts horizontal beam to normal using solar geometry at the
  requested location and timestamps.
- When the option is omitted, the PVGIS clear-sky model is used instead
  (likewise for global horizontal irradiance if that option is omitted).

There is no CLI option to supply direct normal irradiance as an input series.

Global and direct irradiance files fall back to clear-sky when omitted, using
`--elevation` option for the clear-sky simulation.

### Provided files vs clear-sky defaults

When NetCDF paths are given, those series drive TMY month selection and (where
applicable) EPW export. Clear-sky is used only for components that are still
missing:

| Files provided | TMY month selection | EPW irradiance |
|-------------|---------------------|----------------|
| GHI / SIS file only | GHI from file | GHI from assembled TMY; BHI from clear-sky; DHI = GHI − BHI |
| GHI / SIS + BHI / SID files | GHI from file (BHI ignored under ISO schemes such as `ISO-TMY`) | GHI from assembled TMY; BHI from file; DHI = GHI − BHI |
| No irradiance files | Clear-sky GHI | Clear-sky GHI, BHI, and DHI = GHI − BHI |

There is no `--*-series` option for diffuse horizontal irradiance (DHI). EPW
derives DHI as GHI − BHI.

For a data-driven EPW, provide at least `--global-horizontal-irradiance-series`
(GHI / SIS) and `--direct-horizontal-irradiance-series` (BHI / SID) over the
same period as the other inputs.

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

Inspect weights without running a full TMY calculation:

```bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis meteo weighting --weighting-scheme ISO-TMY
```

```bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis meteo weighting --weighting-scheme Sandia
```

```bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis meteo weighting --weighting-scheme NSRDB-TMY
```

## Examples

Minimal example using temperature over a multi-year window with the
`ISO-TMY` weighting scheme:

```bash exec="true" result="ansi" source="above" width="120"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --weighting-scheme ISO-TMY
```

Using separate NetCDF files for temperature, wind, global horizontal
irradiance, and direct horizontal irradiance:

```bash exec="true" result="ansi" source="above" width="120"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --weighting-scheme ISO-TMY
```

### Uniplot

Plot the assembled typical series in the terminal with `--uniplot`
(combine with `--quiet` to suppress the summary panels):

```bash exec="true" result="ansi" source="above" width="120"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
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
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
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
the terminal panels and in the series CSV, and how `--start-time` /
`--end-time` are interpreted when provided. The month→year selection CSV has
no timestamps. EPW `LOCATION` always uses the site’s local **standard-time**
offset from latitude and longitude, regardless of `--timezone`.

### CSV

```bash exec="true" result="ansi" source="block" width="120" hl_lines="5"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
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

    print(read_csv("docs/data/tmy.series.csv", nrows=24).to_markdown(index=False))
    ```

### EPW

EnergyPlus Weather (EPW) export writes a fixed **8760-hour** year. Request it
with `--epw`. The assembled TMY must be hourly; sub-daily TMY (for example
30-minute) must be resampled before EPW export.

EPW fields come from:

- **TMY results** for variables included in the weighting scheme (for example
  temperature, relative humidity, and GHI under `ISO-TMY`)
- **Supplemental hourly inputs** loaded from `--*-series` options when a variable
  is needed for EPW but was not part of month selection (typical for BHI / SID
  under ISO schemes)
- **Simulated values** when still missing: dew point from temperature and RH,
  surface pressure from `--elevation`, thermal radiation from meteorology, and
  clear-sky BHI with DHI derived as GHI − BHI

Under `ISO-TMY`, month selection uses GHI only; `--direct-horizontal-irradiance-series`
(BHI / SID) is still used for EPW beam when provided. DHI is derived as GHI − BHI.

```bash exec="true" result="ansi" source="block" width="120" hl_lines="9"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --global-horizontal-irradiance-series data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance-series data/sample_sarah3_sid_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --elevation 255 \
    --irradiance-time-offset data/sample_auxilary_time_offset_over_esti.nc \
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
    --irradiance-time-offset 0.233 \
    --epw tmy.epw
```

??? note "tmy.epw (header and first day)"

    ```bash exec="true" result="text"
    head -n 32 tmy.epw
    ```

`--irradiance-time-offset` accepts a float in hours (default `0`) or a NetCDF
path sampled at the requested location (for example SARAH-3 auxiliary time
offset). The offset is recorded in the EPW header comment.

### Fingerprint

Request a fingerprint of the assembled typical series with `--fingerprint`
(combine with `--quiet` to suppress the summary panels):

```bash exec="true" result="ansi" source="block" width="120" hl_lines="5 6"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --quiet \
    --fingerprint
```

### QR code

```bash exec="true" result="ansi" source="block" width="120" hl_lines="5"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    --qr Image
```

The QR payload summarises typical months and years, weighting scheme,
algorithm, PVGIS metadata, and a fingerprint of the typical timeseries.

### Verbosity

Add `-v` / `--verbose` to print the full assembled TMY time series (one column
per variable) after the summary panels. The table covers the entire typical
year.

```bash hl_lines="5"
pvgis meteo tmy 8.6 45.8 \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --start-time 2014-01-01 \
    --end-time 2016-12-31 \
    -v
```

??? note "See output"

    ```bash exec="true" result="ansi" source="block" width="120" hl_lines="5"
    pvgis meteo tmy 8.6 45.8 \
        --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
        --start-time 2014-01-01 \
        --end-time 2016-12-31 \
        -v
    ```
