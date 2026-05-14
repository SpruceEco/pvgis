"""Paths and small knobs for generated artifacts (repo-root relative by default)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

NOTICE_REQUIRED = (
    "Apache",
    "BSD",
)
FIRST_PARTY_PACKAGES = frozenset({"pvgis"})


def default_repository_root() -> Path:
    """Checkout root (directory that contains ``pyproject.toml`` for this repo)."""
    # This file: <repo>/tools/pvgis_third_party_licenses/config.py
    return Path(__file__).resolve().parent.parent.parent


@dataclass(frozen=True)
class ArtifactPaths:
    """All generated paths under a single repository root."""

    repo_root: Path

    @property
    def notice(self) -> Path:
        return self.repo_root / "NOTICE"

    @property
    def third_party_dir(self) -> Path:
        return self.repo_root / "third_party"

    @property
    def third_party_licenses_dir(self) -> Path:
        return self.third_party_dir / "licenses"

    @property
    def third_party_readme(self) -> Path:
        return self.third_party_dir / "README.md"

    @property
    def third_party_manifest(self) -> Path:
        return self.third_party_dir / "manifest.json"

    @property
    def third_party_spdx(self) -> Path:
        return self.third_party_dir / "sbom.spdx.json"
