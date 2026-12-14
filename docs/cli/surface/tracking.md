---
icon: material/axis-z-rotate-clockwise
title: Tracking
tags:
  - How-To
  - CLI
  - Solar Surface
  - Tracking
  - Mounting
  - Power
  - Energy
hide:
  - toc
---

Tracked mounts share one pose cascade across
[`pvgis surface tracking`](#surface-tracking),
[`pvgis power series …`](#power-series), and
[`pvgis energy summary …`](#energy-summary).

`--tracking-type` selects the joint. The positional tilt argument is the
**axis tilt** (panel tilt for Vertical; axis lean for Inclined). It is unused
for Horizontal-NS, Horizontal-EW, and Two-Axis.

## Tracking types

![PVGIS tracking types](../../images/tracking_types.gif){width=100%}

| `--tracking-type` | Joint | Notes |
|-------------------|-------|-------|
| `Horizontal-NS` | Roll around a north–south axis | Diurnal E↔W motion |
| `Horizontal-EW` | Roll around an east–west axis | N↔S motion |
| `Two-Axis` | Surface orientation & surface tilt | Follows both |
| `Vertical` | Surface orientation only; surface tilt fixed | Axis tilt = panel tilt |
| `Inclined` | Spin on a leaned axis | Axis tilt = lean |

Night samples (solar altitude ≤ 0) set face tilt to **0**. For Vertical, daytime
tilt stays at the axis tilt.

## Surface tracking

Pose-only orientation and tilt (no irradiance / power). `--tracking-type` is
required.

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="4"
pvgis surface tracking \
    8.628 45.812 214 \
    --start-time '2014-06-21' \
    --end-time '2014-06-22' \
    --tracking-type Two-Axis \
    -aou degrees \
    --uniplot \
    --fp
```

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="4"
pvgis surface tracking \
    8.628 45.812 214 40 \
    --start-time '2014-06-21' \
    --end-time '2014-06-22' \
    --tracking-type Vertical \
    -aou degrees \
    --uniplot
```

### QR code

`--qr` encodes a compact **mean diurnal** pose card: tracker identity, period,
fingerprint, and three stable daytime anchors (morning / noon / evening local
hours) averaged over the whole series. Use `--timezone` so hour bins follow
civil local time.

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="6 7"
pvgis surface tracking \
    8.628 45.812 214 \
    --start-time '2014-06-21' \
    --end-time '2014-06-22' \
    --tracking-type Two-Axis \
    --timezone Europe/Rome \
    -aou degrees \
    --qr Image \
    --fp
```

## Power series

Same trackers via `--mounting Tracking` and `--tracking-type` on
`pvgis power series surface` (and sibling series leaves):

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="5 6"
pvgis power series surface \
    8.628 45.812 214 \
    --start-time '2014-06-21' \
    --end-time '2014-06-22' \
    --mounting Tracking \
    --tracking-type Two-Axis \
    -aou degrees \
    --uniplot
```

## Energy summary

Same flags on `pvgis energy summary surface`:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="5 6"
pvgis energy summary surface \
    8.628 45.812 214 \
    --start-time '2014-06-21' \
    --end-time '2014-06-22' \
    --mounting Tracking \
    --tracking-type Two-Axis \
    -aou degrees \
    --uniplot
```

## Optimise axis tilt

For **Vertical** and **Inclined** only, `--optimise Tilt` on power / energy
searches one constant axis tilt that maximises mean tracked power:

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="5 6 7"
pvgis power series surface \
    8.628 45.812 214 180 30 \
    --start-time '2014-06-21' \
    --end-time '2014-06-22' \
    --mounting Tracking \
    --tracking-type Inclined \
    --optimise Tilt \
    -aou degrees \
    -v
```

!!! note "What cannot be optimised on a tracker"

    `--optimise Orientation` and `--optimise Orientation & Tilt` apply only to
    **fixed** mounts. Horizontal and two-axis trackers do not accept
    `--optimise Tilt`.
