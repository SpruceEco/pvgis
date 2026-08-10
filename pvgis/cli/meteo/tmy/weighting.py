"""CLI command for inspecting TMY weighting schemes."""

from rich import print
from rich.panel import Panel
from rich.table import Table
import typer
from typing_extensions import Annotated

from pvgis.algorithms.tmy.models import select_meteorological_variables
from pvgis.algorithms.tmy.weighting_scheme_model import (
    MeteorologicalVariable,
    TypicalMeteorologicalMonthWeightingScheme,
    TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT,
    WEIGHTING_SCHEMES,
    coerce_typical_meteorological_month_weighting_scheme,
    get_typical_meteorological_month_weighting_scheme,
    tmy_weighting_variable_display_name,
)
from pvgis.cli.meteo.tmy.helpers.output import format_weighting_scheme_label_and_reference
from pvgis.cli.typer.tmy import typer_option_iso_weighting_scheme


def _format_scheme_weights(
    scheme: TypicalMeteorologicalMonthWeightingScheme,
    meteorological_variable: MeteorologicalVariable | None,
) -> str:
    if meteorological_variable is not None:
        variables = select_meteorological_variables(
            MeteorologicalVariable, [meteorological_variable]
        )
        lines: list[str] = []
        for variable in variables:
            weight = get_typical_meteorological_month_weighting_scheme(
                weighting_scheme=scheme,
                meteorological_variable=variable,
            )
            lines.append(
                f"• {tmy_weighting_variable_display_name(variable)}: {float(weight):g}"
            )
        return "\n".join(lines)

    scheme_weights = WEIGHTING_SCHEMES[scheme]
    return "\n".join(
        f"• {tmy_weighting_variable_display_name(variable)}: {float(weight):g}"
        for variable, weight in scheme_weights.items()
    )


def _print_weighting_scheme(
    scheme: TypicalMeteorologicalMonthWeightingScheme,
    meteorological_variable: MeteorologicalVariable | None,
) -> None:
    label, reference = format_weighting_scheme_label_and_reference(scheme.value)
    table = Table(box=None, show_header=False, show_edge=False, pad_edge=False)
    table.add_column(justify="right", style="bold cyan", no_wrap=True)
    table.add_column(justify="left", no_wrap=False)
    table.add_row("Scheme:", f"[bold green]{label}[/bold green]")
    if reference is not None:
        table.add_row("Reference:", f"[bold blue]{reference}[/bold blue]")
    table.add_row(
        "Weights:",
        f"[bold white]{_format_scheme_weights(scheme, meteorological_variable)}[/bold white]",
    )
    print(
        Panel(
            table,
            subtitle="TMY weighting scheme",
            subtitle_align="right",
            safe_box=True,
            border_style="dim",
            padding=(0, 2),
            expand=False,
        )
    )


def tmy_weighting(
    meteorological_variable: Annotated[
        MeteorologicalVariable | None,
        typer.Argument(
            help="Optional meteorological variable to show a single weight for",
        ),
    ] = None,
    weighting_scheme: Annotated[
        str,
        typer_option_iso_weighting_scheme,
    ] = TYPICAL_METEOROLOGICAL_MONTH_WEIGHTING_SCHEME_DEFAULT.value,
):
    """Inspect month-selection weights for a TMY weighting scheme.

    Weights apply to daily statistics derived from the input time series
    (daily mean, maximum, or minimum, depending on the variable). Literature
    schemes labeled ``[n]`` follow Sun et al. (2020), Table 1. Aliases such as
    ``Pusat2015`` are accepted as well as canonical values.

    Parameters
    ----------
    meteorological_variable : MeteorologicalVariable or None, optional
        When set, print only the weight for this variable.
    weighting_scheme : str, optional
        Canonical scheme value or literature alias. Default is
        ``ISO-15927-4``.

    Returns
    -------
    None
        Prints one or more Rich panels to the console.
    """
    scheme = coerce_typical_meteorological_month_weighting_scheme(weighting_scheme)
    if scheme == TypicalMeteorologicalMonthWeightingScheme.all:
        for named_scheme in WEIGHTING_SCHEMES:
            _print_weighting_scheme(named_scheme, meteorological_variable)
        return

    _print_weighting_scheme(scheme, meteorological_variable)
