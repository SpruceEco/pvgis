<!--
  Report a problem with the PVGIS Python command-line interface (Typer CLI).
-->

## Summary

<!-- Short description: unexpected output, crash, wrong result, documentation mismatch, etc. -->



## Checklist

Please confirm before submitting (check each box in the issue editor):

- [ ] I used the [GitLab issue search](https://code.europa.eu/pvgis/pvgis/-/issues) to find a similar issue and did not find one.
- [ ] I added a descriptive title to this issue.
- [ ] **Documentation** — I checked the relevant documentation before opening this issue:
  - [ ] ![Material for MkDocs](https://cdn.jsdelivr.net/gh/squidfunk/mkdocs-material@9.7.6/material/templates/.icons/simple/materialformkdocs.svg){width=18 height=18} I searched the [PVGIS documentation](https://pvgis.pages.code.europa.eu/pvgis/) with the integrated search
  - [ ] ![Tutorials](https://cdn.jsdelivr.net/gh/squidfunk/mkdocs-material@9.7.6/material/templates/.icons/material/compass.svg){width=18 height=18} I read and followed the [tutorials](https://pvgis.pages.code.europa.eu/pvgis/tutorials/) and did not find an answer
  - [ ] ![CLI](https://cdn.jsdelivr.net/gh/squidfunk/mkdocs-material@9.7.6/material/templates/.icons/material/console-line.svg){width=18 height=18} I read the [CLI guides](https://pvgis.pages.code.europa.eu/pvgis/cli/) and did not find an answer



## Commit to help

- [ ] I commit to help with one of those options 👆 (e.g. clarify the report, test a fix, or improve docs).



## Example code

<!-- Minimal command(s) that reproduce the problem. Include flags and input files if relevant. -->

```bash
# Replace with your exact command(s)
pvgis ...
```



## Description

<!-- What went wrong? What did you expect instead? Include full error output or traceback. -->



## Operating system details

<!-- OS name and version, architecture (x86_64 / arm64), how PVGIS was installed (pip, venv, conda, etc.). -->

Example (run and paste the output):

```bash
uname -a
# Linux / WSL:
cat /etc/os-release 2>/dev/null || true
# macOS:
sw_vers 2>/dev/null || true
```



## Application version

Run and paste the output of:

```bash
pvgis --version
```

```
<!-- e.g. PVGIS prototype version: 6.x.x -->
```



## Python version

Run and paste the output of:

```bash
python --version
which python
python -c "import sys; print(sys.executable)"
```

```
<!-- e.g. Python 3.11.x -->
```



## Additional context

<!-- Screenshots, log files (`--logfile`), related issues, data sample paths (no secrets), etc. -->



/label ~"CLI"
