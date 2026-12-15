---
icon: material/qrcode-scan
description: Quick Response Code
title: QR Code
subtitle: Share PVGIS results via QR Codes
tags:
  - How-To
  - CLI
  - QR-Code
---

You can share PVGIS results easily using your portable device's camera and a
QR-Code enabled scanner application!

``` bash exec="true" result="ansi" source="block" width="120" hl_lines="5"
pvgis power series surface \
    8 45 214 167 \
    --start-time '2014-01-01' \
    --end-time '2014-01-31' \
    --qr Image
```

Tracked surface poses use a **mean diurnal** QR card (morning / noon / evening
anchors, tracker identity, fingerprint). See
[surface tracking](surface/tracking.md#qr-code).
