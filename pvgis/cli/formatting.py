from collections.abc import Iterable, Mapping

from pvgis.core.labels import column_display_name, parse_individual_surface_series_key
from pvgis.constants import (
    ANGLE_UNITS_COLUMN_NAME,
    COLUMN_NAME_TO_COLUMN_NAME_WITH_SYMBOL_MAP,
    COLUMN_NAME_TO_SYMBOL_MAP,
    DEGREES,
    RADIANS,
    SYMBOL_DEGREES,
    SYMBOL_RADIANS,
    SYMBOL_DESCRIPTIONS,
    UNITLESS,
)


_COLUMN_NAME_WITH_SYMBOL_TO_COLUMN_NAME_MAP = {
    with_symbol: plain
    for plain, with_symbol in COLUMN_NAME_TO_COLUMN_NAME_WITH_SYMBOL_MAP.items()
}

# Two spaces keep emoji/symbol prefixes visually separated from titles in terminals.
SYMBOL_LABEL_SEPARATOR = "  "

# Above this many data columns, table headers use abbreviated labels (see legend).
COMPACT_TABLE_COLUMN_THRESHOLD = 12

# Applied in order when building compact column headers.
_COMPACT_LABEL_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("Rear Side ", "Rear "),
    ("Photovoltaic ", "PV "),
    ("Surface ", "S"),
    (" without ", " w/o "),
    ("Standard Deviation ", "Std "),
    ("Percentage", "%"),
    ("Irradiance", "Irr"),
    ("Reflectivity", "Refl"),
    ("Effective ", "Eff "),
    ("Global ", "Glob "),
    ("Direct ", "Dir "),
    ("Diffuse ", "Diff "),
    ("Ground reflected ", "Grnd Refl "),
    ("Inclined ", "Incl "),
    ("Horizontal ", "Hor "),
    ("Before ", "Bef "),
    ("After ", "Aft "),
    ("Spectral ", "Spec "),
    ("Temperature ", "Temp "),
    ("Algorithm", "Algo"),
    ("Position", "Pos"),
    ("System ", "Sys "),
    ("Performance", "Perf"),
    ("Sun-Horizon ", "Sun-Hor "),
)


def join_symbols_with_label(symbols: str, label: str) -> str:
    """Join leading symbols and a plain column title for CLI display."""
    normalized_symbols = " ".join(symbols.split())
    normalized_label = label.strip()
    if not normalized_symbols:
        return normalized_label
    return f"{normalized_symbols}{SYMBOL_LABEL_SEPARATOR}{normalized_label}"


def get_display_column_name(column_name: str) -> str:
    """Return the human-readable column title for CSV and similar exports."""
    return column_display_name(column_name)


def format_mounting_or_tracking_label(value) -> str:
    """Display mounting / tracking enum values in CamelCase with hyphen segments.

    Examples
    --------
    ``tracking`` → ``Tracking``
    ``two-axis`` → ``Two-Axis``
    ``horizontal-ns`` → ``Horizontal-NS``
    """
    if value is None:
        return ""
    text = value.value if hasattr(value, "value") else str(value)
    parts: list[str] = []
    for part in text.split("-"):
        if not part:
            continue
        if len(part) <= 2:
            parts.append(part.upper())
        else:
            parts.append(part[:1].upper() + part[1:].lower())
    return "-".join(parts)


def resolve_angle_output_units(
    angle_output_units: str,
    dictionary: Mapping | None = None,
) -> str:
    """Resolve the angular units used for solar-geometry values in a table."""
    if angle_output_units != UNITLESS:
        return angle_output_units
    if dictionary is not None:
        from_dictionary = dictionary.get(ANGLE_UNITS_COLUMN_NAME)
        if from_dictionary:
            return from_dictionary
    return RADIANS


def format_angle_units_caption(angle_output_units: str) -> str:
    """Format angular units for the reference-panel caption."""
    if angle_output_units == DEGREES:
        return f"{SYMBOL_DEGREES} {DEGREES}"
    if angle_output_units == RADIANS:
        return f"{SYMBOL_RADIANS} {RADIANS}"
    return angle_output_units


def format_reference_selection(
    values,
    *,
    all_label: str = "All",
) -> str | None:
    """Format metadata selections for the reference caption without list syntax."""
    from pvgis.constants import NOT_AVAILABLE

    if values is None or values == NOT_AVAILABLE:
        return None
    if isinstance(values, str):
        text = values.strip()
        if not text:
            return None
        return all_label if text.lower() == "all" else text

    if not isinstance(values, (list, tuple)):
        values = [values]

    labels: list[str] = []
    for value in values:
        if hasattr(value, "value"):
            labels.append(str(value.value))
        else:
            labels.append(str(value))

    if not labels:
        return None

    if len(labels) == 1 and labels[0].lower() == "all":
        return all_label

    seen: set[str] = set()
    unique_labels: list[str] = []
    for label in labels:
        if label not in seen:
            seen.add(label)
            unique_labels.append(label)

    return ", ".join(unique_labels)


def format_enum_value(value) -> str | None:
    """Format enum metadata values for captions and tables."""
    if value is None:
        return None
    if hasattr(value, "value"):
        return str(value.value)
    return str(value)


def format_shading_states_reference(
    values,
    *,
    all_label: str = "All",
) -> str | None:
    """Format shading-state selections with state-specific colors."""
    from pvgis.api.position.models import ShadingState

    if values is None:
        return None

    if not isinstance(values, (list, tuple)):
        values = [values]

    labels: list[str] = []
    for value in values:
        if hasattr(value, "value"):
            labels.append(str(value.value))
        else:
            labels.append(str(value))

    if not labels:
        return None

    def colorize(label: str) -> str:
        if label == ShadingState.in_shade.value:
            return f"[dim]{label}[/dim]"
        if label == ShadingState.sunlit.value:
            return f"[bold yellow]{label}[/bold yellow]"
        if label == ShadingState.potentially_sunlit.value:
            return f"[dark_orange]{label}[/dark_orange]"
        return f"[bold]{label}[/bold]"

    unique_labels = list(dict.fromkeys(labels))
    all_states = {
        ShadingState.sunlit.value,
        ShadingState.potentially_sunlit.value,
        ShadingState.in_shade.value,
    }
    ordered_states = (
        ShadingState.sunlit.value,
        ShadingState.potentially_sunlit.value,
        ShadingState.in_shade.value,
    )

    if len(labels) == 1 and labels[0].lower() == ShadingState.all.value:
        return ", ".join(colorize(label) for label in ordered_states)

    if all_states.issubset(set(unique_labels)):
        return ", ".join(colorize(label) for label in ordered_states)

    return ", ".join(colorize(label) for label in unique_labels)


def style_for_shading_state(state: str | None) -> str | None:
    from pvgis.api.position.models import ShadingState

    if state is None:
        return None

    state_label = str(state)
    if state_label == ShadingState.in_shade.value:
        return "dim"
    if state_label == ShadingState.sunlit.value:
        return "bold yellow"
    if state_label == ShadingState.potentially_sunlit.value:
        return "dark_orange"
    return None


def _colorize_sun_horizon_position_label(label: str) -> str:
    from pvgis.api.position.models import SunHorizonPositionModel

    if label == SunHorizonPositionModel.above.value:
        return f"[bold yellow]{label}[/bold yellow]"
    if label == SunHorizonPositionModel.low_angle.value:
        return f"[dark_orange]{label}[/dark_orange]"
    if label == SunHorizonPositionModel.below.value:
        return f"[red]{label}[/red]"
    return f"[bold]{label}[/bold]"


def format_sun_horizon_positions_reference(
    values,
    *,
    all_label: str = "All",
) -> str | None:
    """Format sun-horizon position selections with position-specific colors."""
    plain = format_reference_selection(values, all_label=all_label)
    if plain is None:
        return None
    if plain == all_label:
        return f"[bold]{plain}[/bold]"
    return ", ".join(
        _colorize_sun_horizon_position_label(label.strip())
        for label in plain.split(", ")
    )


def get_symbolized_column_name(column_name: str) -> str:
    """Return display column name with symbols when known."""
    if column_name in COLUMN_NAME_TO_COLUMN_NAME_WITH_SYMBOL_MAP:
        return COLUMN_NAME_TO_COLUMN_NAME_WITH_SYMBOL_MAP[column_name]
    display_name = get_display_column_name(column_name)
    symbols = get_column_symbols(column_name)
    if symbols:
        return join_symbols_with_label(symbols, display_name)
    return display_name


def get_column_symbols(column_name: str) -> str:
    """Return the symbols associated with a column name."""
    parsed_surface_series = parse_individual_surface_series_key(column_name)
    if parsed_surface_series is not None:
        return get_column_symbols(parsed_surface_series[1])
    if column_name in COLUMN_NAME_TO_SYMBOL_MAP:
        return COLUMN_NAME_TO_SYMBOL_MAP[column_name]
    plain_name = _COLUMN_NAME_WITH_SYMBOL_TO_COLUMN_NAME_MAP.get(column_name)
    if plain_name is None:
        return ""
    return COLUMN_NAME_TO_SYMBOL_MAP.get(plain_name, "")


def _split_label_lines(label: str, *, max_line_len: int) -> str:
    words = label.split()
    if not words:
        return label
    if len(label) <= max_line_len:
        return label

    line1: list[str] = []
    line2: list[str] = []
    for word in words:
        target = line1 if len(" ".join(line1 + [word])) <= max_line_len else line2
        target.append(word)

    if not line2:
        midpoint = max(1, len(words) // 2)
        line1 = words[:midpoint]
        line2 = words[midpoint:]

    if not line2:
        return label[: max_line_len * 2]

    return "\n".join([" ".join(line1), " ".join(line2)])


def _shorten_column_name(column_name: str, *, max_line_len: int = 11) -> str:
    """Return a readable abbreviated column title for wide tables."""
    label = get_display_column_name(column_name)
    for source, target in _COMPACT_LABEL_REPLACEMENTS:
        label = label.replace(source, target)
    label = " ".join(label.split())
    return _split_label_lines(label, max_line_len=max_line_len)


def get_table_column_header(column_name: str, *, compact: bool = False) -> str:
    """Return a table column header, optionally compact for wide tables."""
    from pvgis.constants import LOCAL_TIME_COLUMN_NAME, TIME_COLUMN_NAME

    if not compact:
        return get_symbolized_column_name(column_name)
    if column_name in {TIME_COLUMN_NAME, LOCAL_TIME_COLUMN_NAME}:
        return get_display_column_name(column_name)
    return _shorten_column_name(column_name)


def get_symbol_descriptions_for_columns(column_names: Iterable[str]) -> dict[str, str]:
    """Collect symbol descriptions for visible table columns, in column order."""
    symbols: dict[str, str] = {}
    for column_name in column_names:
        symbolized_name = get_symbolized_column_name(column_name)
        symbol_candidates: list[str] = []

        for symbol in get_column_symbols(column_name).split():
            if symbol and symbol not in symbol_candidates:
                symbol_candidates.append(symbol)

        for symbol in SYMBOL_DESCRIPTIONS:
            if symbol in symbolized_name and symbol not in symbol_candidates:
                symbol_candidates.append(symbol)

        for symbol in symbol_candidates:
            description = SYMBOL_DESCRIPTIONS.get(symbol)
            if description is not None and symbol not in symbols:
                symbols[symbol] = description

    return symbols


def map_response_fields_with_symbols(
    response: Mapping[str, object],
) -> dict[str, object]:
    """Map response dictionary keys to symbolized display names."""
    return {get_symbolized_column_name(key): value for key, value in response.items()}
