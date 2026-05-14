"""Create a GitLab merge request for third-party license artifact updates (CI helper).

Expects a project access token and GitLab CI variables set by the caller (typically the
third-party license job on ``DEVELOPMENT_BRANCH``). Posts JSON to the merge requests API and prints
the new MR URL.

Environment (required unless noted):

- ``PVGIS_BOT_TOKEN`` — project access token (``api`` scope).
- ``BRANCH`` — source branch name that already exists on the remote.
- ``CI_PROJECT_ID`` — numeric or URL-encoded project id.
- ``CI_API_V4_URL`` — GitLab API base URL (e.g. ``https://gitlab.example/api/v4``).

Optional:

- ``DEVELOPMENT_BRANCH`` — used as merge-request **target** when ``THIRD_PARTY_LICENSES_MR_TARGET``
  is unset (set in GitLab CI/CD variables; same value as the branch that runs this job).
- ``THIRD_PARTY_LICENSES_MR_TARGET`` — merge-request target branch when set (overrides
  ``DEVELOPMENT_BRANCH``).
- ``THIRD_PARTY_LICENSES_MR_TITLE`` — MR title (default: conventional-commit style string).
- ``CI_PIPELINE_URL`` / ``CI_JOB_URL`` — appended to the MR description when set.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


def _require(name: str) -> str:
    """Return ``os.environ[name]`` or exit the process with an error if unset or empty."""
    value = os.environ.get(name)
    if not value:
        print(f"Missing required environment variable: {name}", file=sys.stderr)
        sys.exit(1)
    return value


def _merge_request_url(api_v4: str, project_id: str) -> str:
    """Return the REST URL to create merge requests for ``project_id`` under ``api_v4``."""
    base = api_v4.rstrip("/")
    encoded = urllib.parse.quote(str(project_id), safe="")
    return f"{base}/projects/{encoded}/merge_requests"


def _merge_request_description(pipeline_url: str) -> str:
    """Build GitLab-flavoured Markdown for the MR body.

    ``pipeline_url`` is echoed when non-empty; ``CI_JOB_URL`` is appended when set.
    """
    ref = os.environ.get("CI_COMMIT_REF_NAME", "").strip()
    opener = (
        f"This merge request was opened automatically by the third-party license job on "
        f"branch `{ref}` that "
        if ref
        else "This merge request was opened automatically by the third-party license CI job that "
    )
    lines = [
        opener
        + "refreshes third-party license artifacts when they drift from the generator output. "
        "",
        "**What changes**",
        "",
        "- `NOTICE` — human-readable third-party section (component names and declared license labels).",
        "- `third_party/licenses/` — one file per dependency with resolved license text where metadata provides it.",
        "- `third_party/manifest.json` — sorted, machine-readable index (including paths into `licenses/`).",
        "- `third_party/sbom.spdx.json` — SPDX-style SBOM built from the same resolved dependency set.",
        "- `third_party/README.md` — short orientation for readers browsing the folder.",
        "",
    ]
    if pipeline_url.strip():
        lines.append(f"**Pipeline:** {pipeline_url.strip()}")
    job_url = os.environ.get("CI_JOB_URL", "").strip()
    if job_url:
        lines.append(f"**Job:** {job_url}")
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    """POST a new merge request; on success print its web URL, on HTTP error exit non-zero."""
    token = _require("PVGIS_BOT_TOKEN")
    branch = _require("BRANCH")
    project_id = _require("CI_PROJECT_ID")
    api = _require("CI_API_V4_URL")
    target = (
        os.environ.get("THIRD_PARTY_LICENSES_MR_TARGET", "").strip()
        or os.environ.get("DEVELOPMENT_BRANCH", "").strip()
        or "development"
    )
    pipeline_url = os.environ.get("CI_PIPELINE_URL", "")

    body = {
        "source_branch": branch,
        "target_branch": target,
        "title": os.environ.get(
            "THIRD_PARTY_LICENSES_MR_TITLE",
            "chore(licenses): update NOTICE and third_party artefacts",
        ),
        "description": _merge_request_description(pipeline_url),
        "remove_source_branch": True,
    }
    payload = json.dumps(body).encode("utf-8")
    url = _merge_request_url(api, project_id)
    request = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "PRIVATE-TOKEN": token,
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request) as response:
            data = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        print(exc.read().decode(errors="replace"), file=sys.stderr)
        raise SystemExit(exc.code) from exc

    print("Opened merge request:", data.get("web_url", data))


if __name__ == "__main__":
    main()
