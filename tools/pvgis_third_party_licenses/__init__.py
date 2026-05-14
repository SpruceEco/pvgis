"""Generate NOTICE and third_party/ from pip-licenses."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pvgis_third_party_licenses.config import ArtifactPaths, default_repository_root
from pvgis_third_party_licenses.outputs import (
    write_notice,
    write_third_party_tree,
)
from pvgis_third_party_licenses.packages import load_packages


def generate(*, repo_root: Path | None = None) -> list[dict[str, Any]]:
    """
    Read licenses from the active environment, then write artifacts under ``repo_root``.

    When ``repo_root`` is omitted, uses the repository checkout that contains this
    package (not ``Path.cwd()``), so running ``python scripts/...`` from any directory
    still targets the PVGIS tree. Pass ``repo_root`` explicitly in CI if needed.
    """
    root = (repo_root if repo_root is not None else default_repository_root()).resolve()
    paths = ArtifactPaths(repo_root=root)
    packages = load_packages(repo_root=root)
    write_notice(paths, packages)
    write_third_party_tree(paths, packages)
    return packages


def main() -> None:
    generate()


__all__ = [
    "ArtifactPaths",
    "default_repository_root",
    "generate",
    "main",
]
