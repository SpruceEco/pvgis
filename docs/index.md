---
icon: material/eye
title: PVGIS
subtitle: Photovoltaic Geographic Information System
tags:
  - PVGIS
  - Overview
---

[![pipeline status](https://code.europa.eu/pvgis/pvgis/badges/main/pipeline.svg)](https://code.europa.eu/pvgis/pvgis/-/commits/main)
[![coverage report](https://code.europa.eu/pvgis/pvgis/badges/main/coverage.svg)](https://code.europa.eu/pvgis/pvgis/-/commits/main)
[![Latest Release](https://code.europa.eu/pvgis/pvgis/-/badges/release.svg)](https://code.europa.eu/pvgis/pvgis/-/releases)
---

# PVGIS

:material-human-greeting-variant: Welcome to the documentation of
the Photovoltaic Geographic Information System (PVGIS).

[Photovoltaic Geographic Information System (PVGIS)][PVGIS] is an open [web application][PVGIS Web Application] of the :flag_eu: European Commission. It is developed and maintained in the [Joint Research Centre (JRC)][JRC] for over two decades by the Energy Efficiency and Renewables Unit (Ispra) of the Energy, Transport and Climate directorate.


The content is designed to help you navigate through the features, capabilities, and detailed references for the PVGIS command line interface (CLI), its web application programming interface (web API), and its core API[^web-api-note][^web-api-link]. **==It applies only to version 6 and later==**. For documentation of version 5.3 and earlier, see the Joint Research Centre resources [here](https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en).

[^web-api-note]: The _web_ API is not the same as the _core_ API. The former _consumes_ the latter to produce a FastAPI-based web API interface.
[^web-api-link]: Visit https://photovoltaic-geographic-information-system.ec.europa.eu/api/ to explore PVGIS' web API interactive resources.

## Features & Capabilities

PVGIS offers cost-free public service insights on solar radiation and photovoltaic performance, providing location-specific estimates of power output for systems using various PV technologies.

<div class="grid cards" markdown>

- :material-solar-power-variant:{ .lg .middle } __Photovoltaic Potential__

    ---

    - :material-solar-power: Photovoltaic Performance Analysis
    - :material-power-plug: Grid-connected & :material-battery-high: Stand-alone
    - :material-fingerprint: [Fingerprinted](cli/fingerprint.md) reproducible calculations
    - :material-qrcode-scan: [QR-Code](cli/qrcode.md) shareable results

- :octicons-graph-24:{ .lg .middle } __Time Series__

    ---

    - :material-sun-wireless-outline: Solar Radiation
    - :material-thermometer: Temperature
    - :wind_blowing_face: Wind Speed 
    - :material-weather-partly-cloudy: [Typical Meteorological Year](cli/meteo/tmy.md)
    
- :material-map:{ .lg .middle } __Coverage & Maps__

    ---

    - Spatial coverage: :earth_africa: Global land coverage plus 25 km into the sea from the coastline.
    - Country/regional maps of solar resource & PV potential

- :fontawesome-solid-people-group:{ .lg .middle } __Public Service__

    ---

    - Supported by the 🇪🇺 European Commission
    - :material-currency-eur-off: Free to use
    - :material-lock-off: Open access
    - :material-search-web: [> 50K Web API requests / week]

- :octicons-feed-public-16:{ .lg .middle } __Open by design__

    ---

    ![](images/logo_EUPL.png){align=right height=100px width=100px}

    - :material-language-python: Python [API](api/index.md) based on :simple-numpy: NumPy
    - :material-web: [Web API](web_api/index.md) based on :simple-fastapi: FastAPI
    - :material-console: [CLI](cli/index.md) based on Typer
    - :material-open-source-initiative: Open Source [License](license.md) EUPL-1.2


- :material-translate:{ .lg .middle } __Languages__[^PVGIS_UI]

    ---

    ![](images/languages-in-pvgis.svg){align=right height=100px width=100px}

    - English
    - French ==_(Not available yet)_==
    - German ==_(Not available yet)_==
    - Italian ==_(Not available yet)_==
    - Spanish ==_(Not available yet)_==

</div>

[^PVGIS_UI]: The language options listed above refer to the PVGIS web application UI at https://photovoltaic-geographic-information-system.ec.europa.eu/.

## Components

<div class="grid cards" markdown>

- :material-web: __[Web API →](web_api/index.md)__

    ---

    **New to PVGIS web API?**

    Start with our entry level [Web API](web_api/index.md) guide to get up and running quickly.

- :material-console: __[CLI →](cli/index.md)__

    ---

    **Interested to work interactively?**

    Check out the [collection of command line tools](cli/index.md)

- :material-language-python: __Python [API →](api/index.md)__

    ---

    **For advanced users and programmers**

    Need to work programmatically with the [PVGIS API](api/index.md)?
    Peek over relevant [API examples](api/index.md) and the [source code](source_code/index.md) documentation.

</div>

**Interested in contributing?**

Head over to the [development](development/index.md) section
and checkout:

- [Contribution Guidelines](development/contribution_guidelines.md) & [Conventions](development/conventions.md)
- [Adding New Features](development/adding_new_features.md)
- [Testing](development/pytest.md)

## Support & Community

If you have questions or need support, please check the available resources first, then feel free to open a discussion or create an issue in our [repository](https://code.europa.eu/pvgis/pvgis).

### Contact points

<div class="grid cards" markdown>

- :material-at: __Support mailbox__

    ---

    Questions and comments can be sent to our mailbox:

    [JRC-PVGIS@ec.europa.eu](mailto:JRC-PVGIS@ec.europa.eu)

- :fontawesome-solid-map-location-dot: __Postal Address__

    ---

    European Commission, Joint Research Centre
    Energy Efficiency and Renewables Unit
    via E. Fermi 2749, TP 450
    I-21027 Ispra (VA)
    Italy

</div>


<!-- Links-->

[PVGIS]: https://joint-research-centre.ec.europa.eu/photovoltaic-geographical-information-system-pvgis_en

[JRC]: https://joint-research-centre.ec.europa.eu/index_en

[PVGIS Web Application]: https://photovoltaic-geographic-information-system.ec.europa.eu/api/
