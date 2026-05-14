"""Resolve license file path and text for a pip-licenses JSON row."""

from __future__ import annotations

import importlib.metadata as metadata
import re
from pathlib import Path
from typing import Any

from pvgis_third_party_licenses.overrides import MANUAL_LICENSE_OVERRIDES
from pvgis_third_party_licenses.packages import is_unknown

_LICENSE_FILE_NAME = re.compile(
    r"[Ll][Ii][Cc][Ee][Nn][CScs][Ee].*|[Cc][Oo][Pp][Yy][Ii][Nn][Gg].*"
)


def _read_license_file_if_present(license_file: str) -> str | None:
    if is_unknown(license_file) or "://" in license_file:
        return None
    path = Path(license_file).expanduser()
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def _license_from_installed_distribution(package_name: str) -> tuple[str, str] | None:
    """Find LICENSE/COPYING in the installed wheel/sdist when pip-licenses omits text."""
    raw = package_name.strip()
    candidates = {raw, raw.lower(), raw.replace(" ", "-").lower()}
    for cand in list(candidates):
        if cand:
            candidates.add(cand.replace("_", "-"))

    for cand in candidates:
        if not cand:
            continue
        try:
            dist = metadata.distribution(cand)
        except metadata.PackageNotFoundError:
            continue
        for rel in dist.files or ():
            if not _LICENSE_FILE_NAME.match(rel.name):
                continue
            try:
                path = rel.locate()
            except OSError:
                continue
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if text.strip():
                return str(path.resolve()), text
    return None


def resolve_license(pkg: dict[str, Any]) -> tuple[str, str]:
    license_file = str(pkg.get("LicenseFile", "UNKNOWN"))
    license_text = str(pkg.get("LicenseText", "UNKNOWN"))

    if not is_unknown(license_text):
        return license_file, license_text

    package_name = str(pkg.get("Name", "")).lower()
    override = MANUAL_LICENSE_OVERRIDES.get(package_name)
    if override:
        return override["license_file"], override["license_text"]

    from_file = _read_license_file_if_present(license_file)
    if from_file is not None and from_file.strip():
        return license_file, from_file

    from_dist = _license_from_installed_distribution(str(pkg.get("Name", "")))
    if from_dist is not None:
        return from_dist

    return license_file, license_text


def sanitize_license_file(license_file: str) -> str:
    if is_unknown(license_file):
        return "UNKNOWN"
    if "://" in license_file:
        return license_file
    return Path(license_file).name
