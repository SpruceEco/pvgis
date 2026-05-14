"""Launcher for :mod:`pvgis_third_party_licenses` (lives under ``tools/``, not shipped)."""

from __future__ import annotations

import sys
from pathlib import Path


def _run() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    tools_dir = repo_root / "tools"
    if str(tools_dir) not in sys.path:
        sys.path.insert(0, str(tools_dir))
    from pvgis_third_party_licenses import main  # type: ignore

    main()


if __name__ == "__main__":
    _run()
