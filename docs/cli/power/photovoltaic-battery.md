---
icon: material/battery-charging
title: Series / summary surface-with-battery
subtitle: Balance a battery against hourly PV production and a daily load profile
tags:
  - How-To
  - CLI
  - Photovoltaic Performance
  - Battery
  - Broadband Irradiance
  - Photovoltaic Energy
  - Photovoltaic Power
---

PVGIS can estimate how a battery behaves against PV production and a daily
electricity consumption profile. The
series may be hourly, minutely, or any other **regular** timestep: timestamps
define the step length (Wh = W × Δt) and calendar-day boundaries.

Use **`surface-with-battery` or `battery`** (same command).

- **`pvgis power series surface-with-battery` or `battery`** — state-of-charge
  series (CSV, `--uniplot`, `--statistics`, `--fingerprint`, `--metadata`, QR).
- **`pvgis energy summary surface-with-battery` or `battery`** — annual /
  monthly summary tables; add `--uniplot` for SOC and charge-state frequency.
- **[`series multiple-surfaces-with-battery`](photovoltaic-multiple-surfaces-battery.md)** — same battery path for multiple
  surfaces (comma-separated orientation, tilt, and peak power).

## Help

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis power series surface-with-battery --help
```

## Minimal example (hourly series)

`power series battery` prints the state-of-charge series (Wh). The examples use the
Esti sample files in `data/`. Run the commands from the repository root.
The hourly irradiance and meteorological samples cover 2014–2025:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="5 6 7 9 10"
pvgis power series battery \
    8.625 45.825 204 180 35 \
    --start-time '2014-06-01' \
    --end-time '2014-06-01 23:00:00' \
    --photovoltaic-model Simplified \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --peak-power 1 \
    --battery-size 1000 \
    --consumption 1000
```

Add `-v` to replace the CSV with a coloured hourly table (state of charge,
production, consumption, and related energy columns). Extra `-v` flags
reveal the same photovoltaic intermediate columns as `power series surface`
(efficiency, effective irradiance, reflectivity, solar position, …):

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="11"
pvgis power series battery \
    8.625 45.825 204 180 35 \
    --start-time '2014-06-01' \
    --end-time '2014-06-01 23:00:00' \
    --photovoltaic-model Simplified \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --peak-power 1 \
    --battery-size 1000 \
    --consumption 1000 \
    -v
```

## Summary tables (`energy summary battery`)

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis energy summary battery \
    8.625 45.825 204 180 35 \
    --start-time '2014-01-01' \
    --end-time '2014-12-31 23:00:00' \
    --photovoltaic-model Simplified \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --peak-power 1 \
    --battery-size 1000 \
    --consumption 1000
```

## Plots in the terminal

Add `--uniplot` to plot the state of charge. `--quiet` hides the CSV series
so the output shows the plot:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="11 12"
pvgis power series battery \
    8.625 45.825 204 180 35 \
    --start-time '2014-06-01' \
    --end-time '2014-06-01 23:00:00' \
    --photovoltaic-model Simplified \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --peak-power 1 \
    --battery-size 1000 \
    --consumption 1000 \
    --quiet \
    --uniplot
```

With `energy summary battery`, `--uniplot` also displays the charge-state
frequency plot alongside the summary tables.

!!! note "On the structure of the command"

    To improve readability, many example commands are broken in multiple
    lines. Each line, *except the last one*, is suffixed with the `\`
    (back-slash) character. Copy-pasting such commands into a terminal is
    safe.

## Reading irradiance from a sample file

Use `--photovoltaic-model Simplified` with global and direct horizontal irradiance NetCDF files.
Horizontal irradiance is converted to the inclined plane (tilt/orientation),
then multiplied by the system efficiency and peak power:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="5 6"
pvgis energy summary battery \
    8.625 45.825 204 \
    --photovoltaic-model Simplified \
    --battery-model Simple \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --peak-power 1 \
    --battery-size 1000 \
    --battery-cutoff 0 \
    --consumption 1000
```

Use the site elevation from the DEM (ESTI: **204 m**), not a rounded
placeholder. Every calendar day in the series is counted — zero-production
days are **not** skipped. With `--start-time` /
`--end-time`, pass a full last hour (e.g. `2023-12-31 23:00:00`) so the
final calendar day is not truncated as incomplete.

### SARAH-3 time offset

`--time-offset` is the same option as other power commands: hours or a NetCDF
map (`time_difference_SEVIRI`), applied when timestamps are built via
`generate_timestamps`. `--consumption-alignment longitude` matches the legacy (PVGIS ≤ 5.3) load clock (at ESTI, `trunc(lon/15) = 0`, so it coincides with UTC):

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="9 14"
pvgis energy summary battery \
    8.625 45.825 204 180 35 \
    --start-time "2014-01-01" \
    --end-time "2014-12-31 23:00:00" \
    --photovoltaic-model Simplified \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --horizon-profile data/sample_horizon_profile_reference_north_over_esti.nc \
    --time-offset data/sample_auxilary_time_offset_over_esti.nc \
    --peak-power 1 \
    --battery-size 1000 \
    --battery-cutoff 40 \
    --consumption 1000 \
    --consumption-alignment longitude
```

## Options that choose the physics

### PV production (`--photovoltaic-model`)

| Value | Behaviour |
|-------|-----------|
| `Simplified` | Inclined (POA) irradiance from tilt/orientation × `--system-efficiency-factor` × peak power (kWp) — same idea as legacy SHScalc / `rstandalone` |
| `PVGIS` | Full PVGIS photovoltaic power series (same stack as `power series surface`) |

!!! warning
    `--photovoltaic-model` is ignored when `--battery-model Coupled-IV` is selected.

For `Simplified`, supply both `--global-horizontal-irradiance` and
`--direct-horizontal-irradiance` together (W/m²). Supplying only one
component raises an error. Omitting both gives zero production.

Angular reflection losses are disabled by default for `Simplified`. Use `--apply-reflectivity-factor` to enable them explicitly.
`PVGIS` retains its usual default with reflection losses enabled; use
`--no-apply-reflectivity-factor` to disable them.

| Option | Meaning |
|--------|---------|
| `--system-efficiency-factor` / `-se` | Scales `Simplified` production and the `PVGIS` power series. Photovoltaic-battery default is `0.76` (vs `0.86` for PV-only) — a lower proxy for battery/charge-path losses that PVGIS does not model. |

### Battery SOC (`--battery-model`)

How the battery state of charge is updated each step:

| Value | Behaviour |
|-------|-----------|
| `Simple` | Wh bookkeeping only: `SOC += produced − load`, clamp to usable capacity. No voltages or currents. |
| `Maximum-Power-Point` | Same Wh PV input as `Simple`, then a battery **V(I)** Newton solve on the charge matrix so charging/discharging follows the battery curve. |
| `Coupled-IV` | Ignores `--photovoltaic-model`. Converts GHI/DHI to **fixed-tilt POA** (same transposition as `Simplified`), then fits PV **I(V)** from the built-in CSI power surface and battery **V(I)** from the charge matrix and Newton-solves a shared operating point with the load. Tracking mounts are not supported. |

The battery **V(I)** curve is terminal voltage versus current at a given
state of charge, taken from `--battery-type` (see below). For `Coupled-IV`,
POA irradiance and temperature are truncated together to complete calendar days.

### Battery chemistry (`--battery-type`)

Selects the built-in voltage table (charge matrix) used when the electrical
solvers need a **V(I)** grid. Unused by `--battery-model Simple`.

| Value | Behaviour |
|-------|-----------|
| `LI-ION-12V` | Legacy 12 V Li-ion current × SOC voltage grid (default) |

### Consumption alignment (`--consumption-alignment`)

Applies when `--consumption` is a daily total (a scalar, 365/366 yearly
days, or one Wh/day per requested day). Hourly inputs ignore it.

| Value | Behaviour |
|-------|-----------|
| `timezone` | Default. Map the built-in local-hour profile via timestamps; UTC/omitted timezone uses ``timezonefinder`` at the site |
| `longitude` | Legacy roll of the site longitude by ``trunc(longitude / 15)`` |

### Battery and load

| Option | Meaning |
|--------|---------|
| `--battery-size` | Battery capacity in Wh |
| `--battery-cutoff` | Discharge cutoff as percent of capacity |
| `--consumption` | Wh: a value, comma-separated values, or a `.json` / `.csv` file (see below) |
| `--peak-power` | Array peak power in kWp |

## Consumption

`--consumption` is electricity in **Wh**. A single value is **Wh per day**.
A comma-separated list is read by its **count**. A `.json` or `.csv` file
holds values with or without timestamps.

| Count | Meaning |
|-------|---------|
| `1` | Wh per day; within-day shape from the built-in profile (`--consumption-alignment`) |
| `24` | Wh per local hour of a **typical day**, repeated every day |
| `365` / `366` | Wh per day of a **typical year**, repeated every year |
| `8760` / `8784` | Wh per local hour of a **typical year**, repeated every year |
| One value per requested day | Wh per day of the period (any other length that matches the number of days) |
| One value per time step | Hourly (or sub-hourly) Wh for the period |

**Leap years.** `365` (and `8760`) is a common year: 29 February reuses
28 February. `366` (and `8784`) includes 29 February; that extra day is
unused in common years.

JSON is `{"timestamps": [...], "values": [...], "timezone": "UTC",
"units": "Wh"}`. CSV has the columns `timestamps,values,timezone,units`.
`timestamps`, `timezone` and `units` may be omitted; values without
timestamps are then read by count as above. Naive timestamps are read in
`timezone` (default UTC). `units` is `Wh` (default) or `kWh`. With
timestamps:

- midnight stamps are **daily** totals
- other stamps are **hourly** Wh
- 24 hourly stamps of one day are a **typical day**, repeated every day
- they either cover every requested day/hour, or span at most one year
  and are reused as a typical year (29 February reuses 28 February when
  missing)

Example with two daily consumption totals and 48 hours selected from the
sample irradiance files:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="8"
pvgis power series battery \
    8.625 45.825 204 180 35 \
    --start-time '2014-06-01' \
    --end-time '2014-06-02 23:00:00' \
    --photovoltaic-model Simplified \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --consumption 500,1500 \
    --peak-power 1 \
    --battery-size 1000 \
    --battery-cutoff 0
```

## PVGIS PV path

When `--photovoltaic-model PVGIS`, the same location, surface, irradiance,
temperature, and wind options as `power series surface` apply. This example reads
irradiance, spectral effects, temperature, and wind speed from `data/`:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="3 7 8 9 10 11"
pvgis power series battery \
    8.625 45.825 204 180 35 \
    --photovoltaic-model PVGIS \
    --battery-model Simple \
    --start-time '2014-06-01' \
    --end-time '2014-06-01 23:00:00' \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --spectral-factor-series data/sample_spectral_effect_cSi_over_esti.nc \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --wind-speed-series data/sample_era5landplus_wind_speed_2m_over_esti.nc \
    --battery-size 1000 \
    --consumption 1000
```

## Coupled I–V path

`--battery-model Coupled-IV` does not use `--photovoltaic-model`. It needs
GHI and beam (same pair as `Simplified`) plus tilt/orientation to build
fixed-tilt POA, then uses ambient temperature when provided (otherwise a
default is repeated). The built-in crystalline-silicon power surface supplies
relative PV power versus POA irradiance, temperature, and voltage:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="5 6 7 8"
pvgis energy summary battery \
    8.625 45.825 204 180 0 \
    --start-time "2014-01-01" \
    --end-time "2014-12-31 23:00:00" \
    --battery-model Coupled-IV \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --temperature-series data/sample_era5landplus_t2m_over_esti.nc \
    --peak-power 1 \
    --battery-size 1000 \
    --battery-cutoff 40 \
    --consumption 1000 \
    --consumption-alignment longitude
```
