"""Deprecated CLI aliases for former public broadband command names.

Remove this module and its registrations in ``power.power`` /
``energy.energy`` when compatibility aliases are dropped.
"""

from __future__ import annotations

import functools
import warnings
from collections.abc import Callable
from typing import TypeVar

import typer

from pvgis.cli.rich_help_panel_names import rich_help_panel_deprecated

F = TypeVar("F", bound=Callable)

# Canonical replacements shown in warnings and help text.
# Keys are the deprecated command names; values are defaults used when
# ``deprecated_command_kwargs`` / ``deprecated_alias`` are not given an
# explicit successor (power vs energy pass the group-specific successor).
DEPRECATED_CLI_SUCCESSORS: dict[str, str] = {
    "broadband": "series surface",
    "broadband-multi": "series multiple-surfaces",
}


def warn_deprecated_cli(old_name: str, successor: str) -> None:
    """Emit a visible deprecation warning for a removed-soon CLI alias."""
    message = (
        f"`{old_name}` is deprecated and will be removed; "
        f"use `{successor}` instead."
    )
    warnings.warn(message, DeprecationWarning, stacklevel=3)
    typer.echo(f"Warning: {message}", err=True)


def deprecated_alias(old_name: str, successor: str) -> Callable[[F], F]:
    """Wrap a command callback to warn, then run the canonical implementation."""

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            warn_deprecated_cli(old_name, successor)
            return func(*args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorator


def deprecated_command_kwargs(
    old_name: str,
    help_text: str,
    *,
    successor: str | None = None,
) -> dict:
    """Shared Typer ``command(...)`` kwargs for a deprecated alias."""
    replacement = successor or DEPRECATED_CLI_SUCCESSORS[old_name]
    return {
        "name": old_name,
        "help": (
            f"{help_text} [bold red]Deprecated[/bold red] — use "
            f"[bold]{replacement}[/bold] instead"
        ),
        "rich_help_panel": rich_help_panel_deprecated,
        "hidden": False,
    }
