"""Load and normalize dependency rows from pip-licenses."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import piplicenses

from pvgis_third_party_licenses.config import FIRST_PARTY_PACKAGES, default_repository_root


def is_unknown(value: str) -> bool:
    return not value or value.strip().upper() == "UNKNOWN"


def _package_sort_key(pkg: dict[str, Any]) -> tuple[str, str]:
    return (pkg.get("Name", "").lower(), pkg.get("Version", ""))


def dedupe_packages(packages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: dict[str, dict[str, Any]] = {}

    for pkg in packages:
        name = pkg.get("Name", "")
        if not name or name.lower() in FIRST_PARTY_PACKAGES:
            continue

        key = name.lower()
        current = deduped.get(key)
        if current is None:
            deduped[key] = pkg
            continue

        current_unknown = is_unknown(str(current.get("LicenseText", "")))
        candidate_unknown = is_unknown(str(pkg.get("LicenseText", "")))
        if current_unknown and not candidate_unknown:
            deduped[key] = pkg

    return sorted(deduped.values(), key=_package_sort_key)


def load_packages(*, repo_root: Path | None = None) -> list[dict[str, Any]]:
    """Collect installed-distribution license metadata via pip-licenses (in-process)."""
    root = (repo_root or default_repository_root()).resolve()
    parser = piplicenses.create_parser(str(root / "pyproject.toml"))
    args = parser.parse_args(
        ["--format", "json", "--with-license-file", "--with-urls"]
    )
    raw = piplicenses.create_output_string(args).strip()
    if not raw:
        raise RuntimeError("pip-licenses produced empty output.")
    return dedupe_packages(json.loads(raw))
