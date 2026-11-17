"""Read consumption inputs from text, JSON or CSV.

- values: ``"1000"`` or a comma-separated list ``"40,40,...,60"``
- JSON: ``{"timestamps": [...], "values": [...], "timezone": "UTC", "units": "Wh"}``
- CSV: columns ``timestamps,values,timezone,units``

``timestamps``, ``timezone`` and ``units`` may be left out. Values without
timestamps are interpreted by their count (see
:mod:`pvgis.algorithms.pvgis.battery.consumption.series`). Naive timestamps
are read in ``timezone`` (default UTC). ``units`` is ``Wh`` (default) or
``kWh``.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import numpy as np
from pandas import DatetimeIndex, Series, read_csv, to_datetime

TIMESTAMPS_FIELD = "timestamps"
VALUES_FIELD = "values"
TIMEZONE_FIELD = "timezone"
UNITS_FIELD = "units"
CONSUMPTION_FILE_SUFFIXES = (".json", ".csv")
DEFAULT_TIMEZONE = "UTC"
DEFAULT_UNITS = "Wh"
_UNITS_TO_WH = {
    "wh": 1.0,
    "kwh": 1000.0,
}
_EMPTY_METADATA = frozenset({"", "nan", "none", "nat", "null"})


def parse_consumption_values(text: str) -> float | np.ndarray:
    """Parse ``"1000"`` into a float or ``"40,60,..."`` into an array.

    Raises
    ------
    ValueError
        If an item is not a number.
    """
    items = [item.strip() for item in str(text).split(",") if item.strip()]
    if not items:
        raise ValueError("The consumption input contains no values.")
    try:
        values = np.array([float(item) for item in items])
    except ValueError as error:
        raise ValueError(
            f"Consumption values must be numbers separated by commas; got {text!r}."
        ) from error
    return float(values[0]) if values.size == 1 else values


def _clean_metadata(value, default: str) -> str:
    if value is None:
        return default
    text = str(value).strip()
    if not text or text.lower() in _EMPTY_METADATA:
        return default
    return text


def _one_column_value(table, column: str, default: str, source: str) -> str:
    if column not in table.columns:
        return default
    items = [_clean_metadata(value, "") for value in table[column].tolist()]
    items = [item for item in items if item]
    unique = list(dict.fromkeys(items))
    if not unique:
        return default
    if len(unique) > 1:
        raise ValueError(
            f"{source} {column!r} must be the same on every row; got {unique}."
        )
    return unique[0]


def _values_in_wh(values: np.ndarray, units: str, source: str) -> np.ndarray:
    factor = _UNITS_TO_WH.get(units.strip().lower())
    if factor is None:
        known = ", ".join(repr(name) for name in ("Wh", "kWh"))
        raise ValueError(f"{source} {UNITS_FIELD!r} must be {known}; got {units!r}.")
    return values * factor


def _index_in_timezone(index: DatetimeIndex, timezone: str, source: str) -> DatetimeIndex:
    try:
        zone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, KeyError, ValueError) as error:
        raise ValueError(
            f"{source} {TIMEZONE_FIELD!r} must be an IANA timezone "
            f"(e.g. 'UTC', 'Europe/Rome'); got {timezone!r}."
        ) from error
    if index.tz is None:
        return index.tz_localize(zone)
    return index.tz_convert(zone)


def _values_with_optional_timestamps(
    values,
    timestamps,
    source: str,
    timezone: str = DEFAULT_TIMEZONE,
    units: str = DEFAULT_UNITS,
) -> Series | np.ndarray:
    try:
        values = np.asarray(values, dtype=float).reshape(-1)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{source} {VALUES_FIELD!r} must be numbers.") from error
    values = _values_in_wh(values, _clean_metadata(units, DEFAULT_UNITS), source)
    timezone = _clean_metadata(timezone, DEFAULT_TIMEZONE)
    if timezone.upper() == "UTC":
        timezone = "UTC"
    if timestamps is None:
        return float(values[0]) if values.size == 1 else values
    if len(timestamps) != values.size:
        raise ValueError(
            f"{source} has {len(timestamps)} {TIMESTAMPS_FIELD} "
            f"but {values.size} {VALUES_FIELD}."
        )
    try:
        index = DatetimeIndex(to_datetime(list(timestamps), format="ISO8601"))
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"{source} {TIMESTAMPS_FIELD!r} must be ISO 8601 date-times: {error}"
        ) from error
    index = _index_in_timezone(index, timezone, source)
    return Series(values, index=index, name=VALUES_FIELD)


def read_consumption_json(content: str | bytes) -> Series | np.ndarray:
    """Read JSON with ``values`` and optional ``timestamps``, ``timezone``, ``units``."""
    try:
        data = json.loads(content)
    except json.JSONDecodeError as error:
        raise ValueError(f"Consumption JSON is not valid: {error}") from error
    if not isinstance(data, dict) or VALUES_FIELD not in data:
        raise ValueError(
            f"Consumption JSON must be an object with {VALUES_FIELD!r} "
            f"and optionally {TIMESTAMPS_FIELD!r}, {TIMEZONE_FIELD!r} "
            f"and {UNITS_FIELD!r}."
        )
    return _values_with_optional_timestamps(
        data[VALUES_FIELD],
        data.get(TIMESTAMPS_FIELD),
        "Consumption JSON",
        timezone=data.get(TIMEZONE_FIELD, DEFAULT_TIMEZONE),
        units=data.get(UNITS_FIELD, DEFAULT_UNITS),
    )


def read_consumption_csv(content: str | bytes) -> Series | np.ndarray:
    """Read CSV with ``values`` and optional ``timestamps``, ``timezone``, ``units``."""
    if isinstance(content, bytes):
        content = content.decode("utf-8")
    try:
        table = read_csv(io.StringIO(content), dtype=str, skipinitialspace=True)
    except Exception as error:
        raise ValueError(f"Consumption CSV could not be read: {error}") from error
    table.columns = [str(column).strip().lower() for column in table.columns]
    if VALUES_FIELD not in table.columns:
        raise ValueError(
            f"Consumption CSV needs a header with {VALUES_FIELD!r} and "
            f"optionally {TIMESTAMPS_FIELD!r}, {TIMEZONE_FIELD!r} and "
            f"{UNITS_FIELD!r}; got {list(table.columns)}."
        )
    timestamps = (
        table[TIMESTAMPS_FIELD].str.strip().tolist()
        if TIMESTAMPS_FIELD in table.columns
        else None
    )
    return _values_with_optional_timestamps(
        table[VALUES_FIELD].str.strip().tolist(),
        timestamps,
        "Consumption CSV",
        timezone=_one_column_value(table, TIMEZONE_FIELD, DEFAULT_TIMEZONE, "Consumption CSV"),
        units=_one_column_value(table, UNITS_FIELD, DEFAULT_UNITS, "Consumption CSV"),
    )


def read_consumption_file(path: str | Path) -> Series | np.ndarray:
    """Read a ``.json`` or ``.csv`` consumption file."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in CONSUMPTION_FILE_SUFFIXES:
        raise ValueError(
            f"Consumption files must be {' or '.join(CONSUMPTION_FILE_SUFFIXES)}; "
            f"got {path.name!r}."
        )
    content = path.read_text(encoding="utf-8")
    if suffix == ".json":
        return read_consumption_json(content)
    return read_consumption_csv(content)


def read_consumption(source: str | Path) -> float | np.ndarray | Series:
    """Read a consumption value, comma-separated values, or a JSON/CSV file path."""
    text = str(source).strip()
    if Path(text).suffix.lower() in CONSUMPTION_FILE_SUFFIXES:
        return read_consumption_file(text)
    return parse_consumption_values(text)
