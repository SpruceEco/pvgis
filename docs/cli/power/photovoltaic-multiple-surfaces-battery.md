---
icon: material/battery-charging
title: Series / summary multiple-surfaces-with-battery
subtitle: Sum PV from several orientations/tilts, then balance a battery against a daily load
tags:
  - How-To
  - CLI
  - Photovoltaic Performance
  - Battery
  - Multiple Surfaces
  - Broadband Irradiance
  - Photovoltaic Energy
  - Photovoltaic Power
---

Similarly to the previous [command](photovoltaic-battery.md), and like
[`series multiple-surfaces`](photovoltaic-multiple-surfaces.md), several solar surfaces can be
combined into one battery run: photovoltaic energy is summed into a single
hourly series, then the same battery solvers as `series battery` are applied.

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis power series multiple-surfaces-with-battery --help
```

## Input differences

`--surface-orientation`, `--surface-tilt`, and `--peak-power` are
comma-separated lists of **equal length** (one entry per surface).

The examples read ESTI irradiance samples from `data/`. Run them from the
repository root; the sample time series cover 2014–2025.

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="8 9 10"
pvgis power series multiple-surfaces-with-battery \
    8.625 45.825 204 \
    --start-time '2014-06-01' \
    --end-time '2014-06-01 23:00:00' \
    --photovoltaic-model Simplified \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --surface-orientation '0, 180' \
    --surface-tilt '35, 35' \
    --peak-power '1, 1' \
    --battery-size 1000 \
    --consumption 1000
```

!!! info "`--peak-power` option"
    For multiple surfaces, `--peak-power` must be a list (one kWp per
    surface). How that list is used depends on `--photovoltaic-model` and
    `--battery-model` (see below).

## How PV is built from multiple surfaces

After PV energy is available as one hourly Wh series, the battery path is
identical to [`series battery`](photovoltaic-battery.md) (`Simple`, `Maximum-Power-Point`, or
`Coupled-IV`). Only the **photovoltaic** step differs.

### `Simplified` (default)

Matches legacy PVGIS: horizontal irradiance is
converted to **inclined (POA)** irradiance with each surface’s tilt and
orientation, then:

```text
power_i ≈ POA(tilt_i, aspect_i) × system_efficiency × peak_i
hourly power ≈ sum_i power_i
```

Tilt and orientation therefore matter (they are not raw GHI when tilt ≠ 0).
Supply both global and direct horizontal irradiance together, as in the
sample-file examples above and below.
Angular reflection losses are disabled by default; use
`--apply-reflectivity-factor` to enable them. Reported array irradiance is
weighted by each surface's peak power, so it remains consistent with the
summed photovoltaic power.
When every surface shares the same geometry, `series multiple-surfaces-with-battery --peak-power
1,1` matches `series battery --peak-power 2` with that same tilt/orientation.

### `PVGIS`

Each surface is evaluated with the multi-surface PV stack (same idea as
`series multiple-surfaces`). Hourly Wh from all surfaces is **summed**, then that
combined series feeds the battery. Orientation, tilt, and peak power per
surface all matter.

### `Coupled-IV` (`--battery-model`)

Ignores `--photovoltaic-model`. Only `sum(peak_power)` is used: one
electrical solve for the total array size on the built-in CSI power
surface. Orientation/tilt lists are unused for that irradiance path.

| Mode | Orientation / tilt | Peak power |
|------|--------------------|------------|
| `Simplified` | per-surface POA | per-surface; powers summed |
| `PVGIS` | one geometry per surface | one kWp per surface; powers summed |
| `Coupled-IV` | unused | `sum(peaks)` |

## Summary tables

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="1"
pvgis energy summary multiple-surfaces-with-battery \
    8.625 45.825 204 \
    --start-time '2014-01-01' \
    --end-time '2014-12-31 23:00:00' \
    --photovoltaic-model Simplified \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --surface-orientation '0, 180' \
    --surface-tilt '35, 35' \
    --peak-power '0.5, 0.5' \
    --battery-size 1000 \
    --consumption 1000
```

## Plots in the terminal

Use `--uniplot` to plot the battery state of charge for the combined
surfaces. `--quiet` hides the CSV series:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="13 14"
pvgis power series multiple-surfaces-with-battery \
    8.625 45.825 204 \
    --start-time '2014-06-01' \
    --end-time '2014-06-01 23:00:00' \
    --photovoltaic-model Simplified \
    --global-horizontal-irradiance data/sample_sarah3_sis_over_esti.nc \
    --direct-horizontal-irradiance data/sample_sarah3_sid_over_esti.nc \
    --surface-orientation '0, 180' \
    --surface-tilt '35, 35' \
    --peak-power '1, 1' \
    --battery-size 1000 \
    --consumption 1000 \
    --quiet \
    --uniplot
```

Battery, consumption, and other output options match [`series battery`](photovoltaic-battery.md).
