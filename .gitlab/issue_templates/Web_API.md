<!--
  Report a problem with the public PVGIS Web API (FastAPI service).
  Implementation lives in the private pvgis-backend repository; this template
  is used in the PVGIS project issue tracker on code.europa.eu.
-->

## Summary

<!-- Short description: wrong result, unexpected status code, timeout, documentation mismatch, etc. -->



## Checklist

Please confirm before submitting (check each box in the issue editor):

- [ ] I used the [GitLab issue search](https://code.europa.eu/pvgis/pvgis/-/issues) to find a similar issue and did not find one.
- [ ] I added a descriptive title to this issue.
- [ ] **`request_id`** included (from `X-Request-ID` header or error JSON)
- [ ] **Exact reproduction** provided (`curl` command and/or raw HTTP request)
- [ ] **When it happened** noted (approximate date/time in UTC)
- [ ] **HTTP status** and relevant **response** pasted (body or headers)
- [ ] **Expected vs actual** behaviour described
- [ ] **Documentation** — I checked the relevant Web API documentation before opening this issue:
  - [ ] ![Swagger](https://cdn.jsdelivr.net/gh/squidfunk/mkdocs-material@9.7.6/material/templates/.icons/simple/swagger.svg){width=18 height=18} [Swagger UI `/v6/docs`](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/docs)
  - [ ] ![ReDoc](https://cdn.jsdelivr.net/gh/squidfunk/mkdocs-material@9.7.6/material/templates/.icons/simple/readthedocs.svg){width=18 height=18} [ReDoc `/v6/redoc`](https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/redoc)
  - [ ] ![Material for MkDocs](https://cdn.jsdelivr.net/gh/squidfunk/mkdocs-material@9.7.6/material/templates/.icons/simple/materialformkdocs.svg){width=18 height=18} I searched the [PVGIS documentation](https://pvgis.pages.code.europa.eu/pvgis/) with the integrated search and read the [Web API guide](https://pvgis.pages.code.europa.eu/pvgis/web_api/)

## Request ID

<!-- Required for server-side log lookup. The Web API assigns a UUID per HTTP call. -->

**`request_id`:** `<!-- paste UUID here -->`

How to obtain it:

1. **Response header** — every response includes `X-Request-ID` (check with `curl -i` or your client’s response headers).
2. **Error JSON body** — on many error responses, the payload also contains a `"request_id"` field.

Example (replace the URL with your failing call):

```bash
curl -sS -D /tmp/pvgis-headers.txt -o /tmp/pvgis-response.json \
  'https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/REPLACE/PATH?param=value'
grep -i '^x-request-id:' /tmp/pvgis-headers.txt
```

## Steps to reproduce

<!-- Exact steps so we can replay the call. Prefer a copy-pasteable HTTP request. -->

### HTTP request

Choose one (or provide both):

**cURL**

```bash
# Example — replace with your exact command
curl -v 'https://photovoltaic-geographic-information-system.ec.europa.eu/api/v6/...'
```

**Raw HTTP** (method, path, query, relevant headers, body if any)

```http
GET /api/v6/... HTTP/1.1
Host: photovoltaic-geographic-information-system.ec.europa.eu
Accept: application/json
```

### When did it happen?

- **Approximate time (UTC):** `YYYY-MM-DD HH:MM UTC`
- **API version** (if not v6): `v6`


## Expected behaviour

<!-- What you expected to receive. -->



## Actual behaviour

- **HTTP status code:**
- **Response snippet** (body or headers):

```json

```

## Environment (optional)

- **Client:** browser / curl / Postman / custom app / language & library version
- **Integration context:** one-off test vs production integration



## Additional context

<!-- Screenshots from Swagger UI, rate-limit (429) details, related docs links, etc. -->



/label ~"Web API"
