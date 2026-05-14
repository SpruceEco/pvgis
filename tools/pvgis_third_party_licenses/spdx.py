"""Map pip-licenses license strings to SPDX license identifiers."""

from __future__ import annotations

import re

SPDX_LICENSE_ALIASES: dict[str, str] = {
    "mit": "MIT",
    "mit license": "MIT",
    "bsd license": "BSD-3-Clause",
    "bsd 3-clause license": "BSD-3-Clause",
    "bsd-3-clause": "BSD-3-Clause",
    "bsd 2-clause license": "BSD-2-Clause",
    "bsd-2-clause": "BSD-2-Clause",
    "simplified bsd": "BSD-2-Clause",
    "apache software license": "Apache-2.0",
    "apache license 2.0": "Apache-2.0",
    "apache-2.0": "Apache-2.0",
    "apache 2.0": "Apache-2.0",
    "isc license (iscl)": "ISC",
    "isc": "ISC",
    "python software foundation license": "PSF-2.0",
    "psf-2.0": "PSF-2.0",
    "lgpl-2.1-or-later": "LGPL-2.1-or-later",
    "eupl-1.2": "EUPL-1.2",
}


def to_spdx_license_id(license_name: str) -> str:
    normalized = " ".join(license_name.strip().lower().split())
    if not normalized:
        return "NOASSERTION"
    if normalized in SPDX_LICENSE_ALIASES:
        return SPDX_LICENSE_ALIASES[normalized]
    for part in normalized.split(";"):
        key = " ".join(part.strip().split())
        if key in SPDX_LICENSE_ALIASES:
            return SPDX_LICENSE_ALIASES[key]
    return "NOASSERTION"


def spdx_package_id(name: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9.-]+", "-", name).strip("-")
    return f"SPDXRef-Package-{safe or 'unknown'}"
