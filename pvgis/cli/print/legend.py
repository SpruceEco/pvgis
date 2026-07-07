from collections.abc import Iterable
from math import ceil

from rich.table import Table

from pvgis.cli.formatting import get_symbol_descriptions_for_columns
from pvgis.constants import (
    SYMBOL_LOSS_NAME,
    SYMBOL_MEAN,
    SYMBOL_MEAN_NAME,
    SYMBOL_POWER_NAME,
    SYMBOL_SUMMATION,
    SYMBOL_SUMMATION_NAME,
)


def build_legend_table(
    dictionary: dict,
    caption: str,
    column_names: Iterable[str],
    show_sum: bool = False,
    show_mean: bool = False,
    show_header: bool = False,
    box: str | None = None,  # box=SIMPLE_HEAD,
):
    """Return a populated legend Table for the visible table columns.

    ``column_names`` must list the columns currently shown in the data table,
    in display order. The legend is rebuilt from that list on every call so it
    follows the active verbosity level.
    """
    filtered_symbols = get_symbol_descriptions_for_columns(column_names)

    if show_sum:
        filtered_symbols[SYMBOL_SUMMATION] = f"[purple]{SYMBOL_SUMMATION_NAME}[/purple]"

    if show_mean:
        filtered_symbols[SYMBOL_MEAN] = f"[blue]{SYMBOL_MEAN_NAME}[/blue]"

    if not filtered_symbols:
        return None

    legend = Table(
        show_header=show_header,
        box=box,
    )

    number_of_symbols = len(filtered_symbols)
    number_of_rows = max(len(caption.splitlines()), 1)
    number_of_columns = ceil(number_of_symbols / number_of_rows) * 2
    for _ in range(number_of_columns // 2):
        legend.add_column("Symbol", justify="center", style="bold blue", no_wrap=True)
        legend.add_column("Description", justify="left", style="dim", no_wrap=False)

    rows = [["" for _ in range(number_of_columns)] for _ in range(number_of_rows)]
    current_row = 0
    current_column = 0

    for symbol, description in filtered_symbols.items():
        rows[current_row][current_column * 2] = f"[yellow]{symbol}[/yellow]"
        if description == SYMBOL_POWER_NAME:
            rows[current_row][
                current_column * 2 + 1
            ] = f"[dark_orange]{description}[/dark_orange]"
        elif description == SYMBOL_LOSS_NAME:
            rows[current_row][
                current_column * 2 + 1
            ] = f"[red bold]{description}[/red bold]"
        else:
            rows[current_row][current_column * 2 + 1] = description

        current_row += 1
        if current_row >= number_of_rows:
            current_row = 0
            current_column += 1

    for row in rows:
        legend.add_row(*row)

    return legend
