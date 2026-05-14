from rich.columns import Columns
from rich.panel import Panel
from pvgis.cli.print.version import build_pvgis_version_panel
from pvgis.cli.print.fingerprint import build_fingerprint_panel


def build_version_and_fingerprint_panels(
    version: bool = False,
    fingerprint: str | bool | None = None,
) -> list[Panel]:
    """Dynamically build panels based on available data."""
    # Always yield version panel
    panels = []
    if version:
        panels.append(build_pvgis_version_panel())
    # Yield fingerprint panel only if fingerprint is provided
    if fingerprint is not None and not isinstance(fingerprint, bool):
        panels.append(build_fingerprint_panel(str(fingerprint)))

    return panels


def build_version_and_fingerprint_columns(
    version: bool = False,
    fingerprint: str | bool | None = None,
) -> Columns | None:
    """Combine software version and fingerprint panels into a single Columns
    object."""
    version_and_fingeprint_panels = build_version_and_fingerprint_panels(
        version=version,
        fingerprint=fingerprint,
    )

    if not version_and_fingeprint_panels:
        return None

    return Columns(version_and_fingeprint_panels, expand=False, padding=2)
