from pathlib import Path

import typer


def validate_path(path: Path) -> Path:
    """Validate the path according to custom constraints."""
    if not path.exists():
        raise typer.BadParameter("Path does not exist.")
    if not path.is_file() and not path.is_dir():
        raise typer.BadParameter("Path is not a file or directory.")
    # if not path.is_readable():
    #     raise typer.BadParameter("File is not readable.")
    return path.resolve()
