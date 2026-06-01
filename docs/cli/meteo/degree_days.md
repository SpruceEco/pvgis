---
icon: material/weather-partly-snowy
title: Degree Days
tags:
  - CLI
  - Typical Meteorological Year
  - TMY
  - Meteorology
  - Cooling Degree Days (CDD)
  - Heating Degree Days (HDD)
---

You can compute cooling and heating degree days with the PVGIS CLI:

```bash exec="true" result="ansi" source="above"
pvgis meteo degree-days --help
```

You can select different modes and adjust thresholds.
For example, for the location (longitude=8.628, latitude=45.812),
using a temperature series from 2014 to 2024, you can calculate:

1. Cooling degree days for a month:

```bash exec="true" result="ansi" source="above" hl_lines="6"
pvgis meteo degree-days 8.628 45.812 \
--start-time '2014-01-01' \
--end-time '2014-01-31' \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--mode cooling
```

2. Heating degree days for a month:

```bash exec="true" result="ansi" source="above" hl_lines="6"
pvgis meteo degree-days 8.628 45.812 \
--start-time '2014-01-01' \
--end-time '2014-01-31' \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--mode heating
```

3. Or both over a longer period:

```bash exec="true" result="ansi" source="above" hl_lines="6"
pvgis meteo degree-days 8.628 45.812 \
--start-time '2014-01-01' \
--end-time '2024-12-31' \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--mode all
```

You can also request different output units and aggregation periods using
`--temperature-output-unit` and `--period`, as in the example below:

```bash exec="true" result="ansi" source="above" hl_lines="7 8"
pvgis meteo degree-days 8.628 45.812 \
--start-time '2014-01-01' \
--end-time '2024-12-31' \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--mode all \
--temperature-output-unit K \
--period yearly
```

Or for one year, aggregated weekly:

```bash exec="true" result="ansi" source="above" hl_lines="7 8"
pvgis meteo degree-days 8.628 45.812 \
--start-time '2014-01-01' \
--end-time '2014-12-31' \
--temperature-series data/sample_era5landplus_t2m_over_esti.nc \
--mode all \
--temperature-output-unit C \
--period weekly
```