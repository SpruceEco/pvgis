---
icon: material/information-box
title: Interactive Resources
tags:
  - How-To
  - Web API
  - FastAPI
  - SaaS
---

Beyond the CLI and the Python package, PVGIS is also served as SaaS:
a public HTTPS web API hosted by the [Joint Research Centre](https://joint-research-centre.ec.europa.eu/index_en) that returns
the same physical results — solar position, irradiance, photovoltaic
power, etc. — as JSON or CSV. It is the recommended way to integrate
PVGIS into web applications, dashboards, or scientific workflows
written in any language.

The links below point to the **production deployment** (current major
version: `v6`):

<div class="grid cards" markdown>

- :material-airplane-landing: __[Web API landing page →](https://photovoltaic-geographic-information-system.ec.europa.eu/api/)__

    ---

    Service overview, current API version, status, and contact details.

- :simple-swagger: __[Swagger UI `/v6/docs` →](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/docs)__

    ---

    Interactive *try-it-out* reference. Pick an endpoint, fill in the
    parameters, and execute the request directly from your browser.
    Best for **first-time exploration**.

- :simple-readthedocs: __[ReDoc `/v6/redoc` →](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/redoc)__

    ---

    Three-pane, read-only reference. Better for **browsing the full
    schema**, response models and code samples without the noise of
    interactive widgets.

- :material-code-json: __[OpenAPI spec `/v6/openapi.json` →](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/openapi.json)__

    ---

    The raw OpenAPI 3.x JSON. Feed it to
    [`openapi-generator`](https://openapi-generator.tech/) or
    [`datamodel-code-generator`](https://github.com/koxudaxi/datamodel-code-generator)
    to scaffold a typed client, or import into
    Postman / Insomnia / Bruno.

</div>

!!! tip "Base URL"

    All endpoints documented in the references above are rooted at:

    ```text
    https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/
    ```
    