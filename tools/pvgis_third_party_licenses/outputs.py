"""Write NOTICE and third_party/ tree (manifest + SPDX SBOM)."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from datetime import datetime, timezone
from typing import Any

from pvgis_third_party_licenses.config import ArtifactPaths
from pvgis_third_party_licenses.packages import is_unknown
from pvgis_third_party_licenses.resolution import resolve_license, sanitize_license_file
from pvgis_third_party_licenses.spdx import spdx_package_id, to_spdx_license_id


def _spdx_document_namespace(spdx_packages: list[dict[str, Any]]) -> str:
    lines = [
        f'{p["name"]}\t{p["versionInfo"]}\t{p["licenseDeclared"]}\t{p["licenseConcluded"]}'
        for p in sorted(spdx_packages, key=lambda x: (x["name"], x["versionInfo"]))
    ]
    digest = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()
    return f"urn:pvgis:third-party-sbom:{digest}"


def _spdx_creation_iso() -> str:
    raw = os.environ.get("CI_COMMIT_TIMESTAMP")
    if raw:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            pass
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_notice(paths: ArtifactPaths, packages: list[dict[str, Any]]) -> None:
    lines: list[str] = []
    lines.append("PVGIS - Photovoltaic Geographic Information System")
    lines.append("")
    lines.append(
        f"Copyright (C) {datetime.now(timezone.utc).year} European Union"
    )
    lines.append("")
    lines.append("=======================================================================")
    lines.append("PVGIS Third-Party Software Notice")
    lines.append("=======================================================================")
    lines.append("This distribution bundles third-party software components.")
    lines.append("Full license texts are provided in third_party/licenses.")
    lines.append("A machine-readable index is available in third_party/manifest.json.")
    lines.append("")
    lines.append("=======================================================================")
    lines.append("Third-Party Components")
    lines.append("=======================================================================")

    for pkg in packages:
        name = pkg.get("Name", "")
        license_name = pkg.get("License", "")
        lines.append(f"- {name} ({license_name})")

    content = "\n".join(lines) + "\n"
    paths.notice.write_text(content, encoding="utf-8")


def _safe_filename(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", name.strip().lower()).strip("-")
    return slug or "unknown-package"


def write_third_party_tree(paths: ArtifactPaths, packages: list[dict[str, Any]]) -> None:
    if paths.third_party_dir.exists():
        shutil.rmtree(paths.third_party_dir)

    paths.third_party_licenses_dir.mkdir(parents=True, exist_ok=True)

    paths.third_party_readme.write_text(
        "This folder contains third-party dependency license artifacts used by PVGIS.\n"
        "Each file in licenses/ corresponds to one dependency.\n",
        encoding="utf-8",
    )

    manifest: list[dict[str, Any]] = []
    spdx_packages: list[dict[str, Any]] = []
    repo_root = paths.repo_root.resolve()
    for pkg in packages:
        name = str(pkg.get("Name", ""))
        version = str(pkg.get("Version", ""))
        license_name = str(pkg.get("License", "UNKNOWN"))
        license_file, license_text = resolve_license(pkg)
        safe_license_file = sanitize_license_file(license_file)
        spdx_license_id = to_spdx_license_id(license_name)

        file_name = f"{_safe_filename(name)}.txt"
        license_path = paths.third_party_licenses_dir / file_name
        body = [
            f"Package: {name}",
            f"License: {license_name}",
            f"License file: {safe_license_file}",
            "",
            (
                license_text.rstrip()
                if not is_unknown(license_text)
                else "[Missing license text in package metadata]"
            ),
            "",
        ]
        license_path.write_text("\n".join(body), encoding="utf-8")

        try:
            license_text_rel = str(
                license_path.resolve().relative_to(repo_root).as_posix()
            )
        except ValueError:
            license_text_rel = f"third_party/licenses/{file_name}"

        manifest.append(
            {
                "name": name,
                "version": version,
                "license": license_name,
                "license_spdx": spdx_license_id,
                "license_file": safe_license_file,
                "license_text_file": license_text_rel,
            }
        )

        spdx_packages.append(
            {
                "name": name,
                "SPDXID": spdx_package_id(name),
                "versionInfo": version,
                "licenseDeclared": spdx_license_id,
                "licenseConcluded": spdx_license_id,
                "downloadLocation": "NOASSERTION",
                "filesAnalyzed": False,
                "copyrightText": "NOASSERTION",
            }
        )

    paths.third_party_manifest.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    document_namespace = _spdx_document_namespace(spdx_packages)
    spdx_doc = {
        "spdxVersion": "SPDX-2.3",
        "dataLicense": "CC0-1.0",
        "SPDXID": "SPDXRef-DOCUMENT",
        "name": "pvgis-third-party-sbom",
        "documentNamespace": document_namespace,
        "creationInfo": {
            "created": _spdx_creation_iso(),
            "creators": ["Organization: JRC, C2, PVGIS Team"],
        },
        "documentDescribes": [p["SPDXID"] for p in spdx_packages],
        "packages": spdx_packages,
    }
    paths.third_party_spdx.write_text(
        json.dumps(spdx_doc, indent=2) + "\n", encoding="utf-8"
    )
