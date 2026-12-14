from typing import List
from zoneinfo import ZoneInfo

import numpy
import xarray
from devtools import debug
from numpy import ndarray
from pandas import DatetimeIndex
from rich import print

from pvgis.api.position.models import (
    SOLAR_POSITION_PARAMETER_COLUMN_NAMES,
    SolarPositionParameter,
    SolarPositionParameterColumnName,
)
from pvgis.api.series.hardcodings import exclamation_mark
from pvgis.constants import (
    AZIMUTH_ORIGIN_NAME,
    DEBUG_AFTER_THIS_VERBOSITY_LEVEL,
    INCIDENCE_ALGORITHM_NAME,
    INCIDENCE_DEFINITION,
    NOT_AVAILABLE,
    SPECTRAL_FACTOR_COLUMN_NAME,
    TERMINAL_WIDTH_FRACTION,
    UNIT_NAME,
    UNITLESS,
    VERBOSE_LEVEL_DEFAULT,
)
from pvgis.log import log_function_call, logger


def convert_and_resample(
    array: ndarray,
    timestamps: DatetimeIndex,
    convert_false_to_none: bool = False,
    resample_large_series: bool = False,
    freq: str = "1ME",
) -> xarray.DataArray:
    """
    Parameters
    ----------
    convert_false_to_none : bool
        Convert False to None for arrays of type bool. This is meaningful in
        the context of Uniplot in order to plot series of Boolean values along
        with numeric ones.  For example, plot series of _surface in-shade_,
        which is a series of True or False _states_, alongside other soloar
        position series, i.e. solar altitude.  Only True entries are then
        visualised which shows when the solar surface in question
        is directly sunlit.
    """
    # Ensure array and timestamps are of the same size
    if array.size != timestamps.size:

        # Handle empty array case
        if array.size == 0:
            logger.warning("The provided array is empty!")
            return xarray.DataArray([])

        else:
            raise ValueError(
                f"The size of the data array {array.size} and timestamps {timestamps.size} must match."
            )

    # In the context of Uniplot : convert False to None
    # This is meaningful to plot series of Boolean values alongside with numeric ones.
    if convert_false_to_none:
        if array.dtype == bool:
            array = numpy.where(array, True, None)

    # Create xarray DataArray with time dimension
    data_array = xarray.DataArray(array, coords=[timestamps], dims=["time"])
    # print(f'data_array with time : {data_array}')
    if resample_large_series:
        return data_array.resample(time=freq).mean()

    return data_array


@log_function_call
def uniplot_data_array_series(
    data_array,
    list_extra_data_arrays=None,
    longitude: float | None = None,
    latitude: float | None = None,
    orientation: List[float] | float | None = None,
    tilt: List[float] | float | None = None,
    # time_series_2: Path = None,
    timestamps: DatetimeIndex | None = DatetimeIndex([]),
    convert_false_to_none: bool = True,
    resample_large_series: bool = False,
    lines: bool = True,
    color: str | bool | list | None = None,
    y_min: float | None = None,
    y_max: float | None = None,
    y_gridlines: list[float] | None = None,
    y_gridlines_color: bool | list | None = None,
    x_gridlines: list[float] | None = None,
    x_gridlines_color: bool | list | None = None,
    legend_placement: str | None = None,
    height: int | None = None,
    character_set: str | None = None,
    rounded_corners: bool | None = None,
    supertitle: str | None = None,
    title: str | None = None,
    label: str | None = None,
    extra_legend_labels: List[str] | None = None,
    unit: str = UNIT_NAME,
    terminal_width_fraction: float = TERMINAL_WIDTH_FRACTION,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
):
    """Plot time series in the terminal"""
    import shutil
    from functools import partial

    from uniplot import plot as default_plot

    terminal_columns, _ = shutil.get_terminal_size()  # we don't need lines!
    terminal_length = int(terminal_columns * terminal_width_fraction)
    plot = partial(default_plot, width=terminal_length)

    # Convert data_array to an Xarray DataArray, possible resample
    data_array = convert_and_resample(
        array=data_array,
        timestamps=timestamps,
        convert_false_to_none=convert_false_to_none,
        resample_large_series=resample_large_series,
    )
    if list_extra_data_arrays:
        list_extra_data_arrays = [
            convert_and_resample(
                array=extra_array,
                timestamps=timestamps,
                convert_false_to_none=convert_false_to_none,
                resample_large_series=resample_large_series,
            )
            for extra_array in list_extra_data_arrays
            if extra_array.size > 0  # Process only non-empty arrays
        ]

    y_series = [data_array] + (list_extra_data_arrays if list_extra_data_arrays else [])

    timestamps_series = [DatetimeIndex(data_array.time)] * len(
        y_series
    )  # list same DatetimeIndex for each series

    if isinstance(data_array, float):
        logger.error(
            f"{exclamation_mark} Aborting as I cannot plot the single float value {data_array}!",
            alt=f"{exclamation_mark} [red]Aborting[/red] as I [red]cannot[/red] plot the single float value {data_array}!",
        )
        return

    if longitude and latitude:
        title = (
            title or ""
        ) + f" observed from (longitude, latitude) {longitude}, {latitude}"

    # supertitle = getattr(photovoltaic_power_output_series, 'long_name', 'Untitled')
    # label = getattr(photovoltaic_power_output_series, 'name', None)
    # label_2 = getattr(photovoltaic_power_output_series_2, 'name', None) if photovoltaic_power_output_series_2 is not None else None
    # unit = getattr(photovoltaic_power_output_series, 'units', None)
    supertitle = getattr(data_array, "long_name", "Untitled")
    label = label if label else getattr(data_array, "name", None)
    list_extra_data_arrays = (
        list_extra_data_arrays if list_extra_data_arrays is not None else []
    )
    # legend_labels = [label] + [getattr(extra_array, 'name', None) for extra_array in list_extra_data_arrays]
    legend_labels = [label] + (extra_legend_labels if extra_legend_labels else [])
    unit = getattr(data_array, "units", None) or unit

    if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
        debug(locals())

    infinite_values = [
        # numpy.isinf(array)
        numpy.isinf(array.values) if array.dtype != "object" else False
        for array in y_series
    ]

    # Check for infinite values
    if any(numpy.any(infinites) for infinites in infinite_values):
        # y_series = [nan_to_num(array, nan=0.0, posinf=finfo(float32).max, neginf=-finfo(float32).max) for array in y_series]
        # stub_array = full(infinite_values.shape, -1, dtype=int)
        # index_array = arange(len(infinite_values))
        # infinite_values_indices = where(infinite_values, index_array, stub_array)

        error_message = f"Found infinite values in y_series :\n{y_series}"
        error_message += f"\nMaybe it is necessary to debug the upstream functions that generated this output ?"
        error_message_alternative = (
            f"Found infinite values in [code]y_series[/code] :\n{y_series}"
        )
        error_message_alternative += f"\n[bold yellow]Maybe it is necessary to debug the upstream functions that generated this output ?[/bold yellow]"
        logger.error(error_message, alt=error_message_alternative)

    print("[reverse]Uniplot[/reverse]")
    plot_kwargs = {
        "xs": timestamps_series,
        "ys": y_series,
        "legend_labels": legend_labels,
        "lines": lines,
        "title": title if title else supertitle,
        "y_unit": " " + str(unit),
    }
    if color is not None:
        plot_kwargs["color"] = color
    if y_min is not None:
        plot_kwargs["y_min"] = y_min
    if y_max is not None:
        plot_kwargs["y_max"] = y_max
    if y_gridlines is not None:
        plot_kwargs["y_gridlines"] = y_gridlines
    if y_gridlines_color is not None:
        plot_kwargs["y_gridlines_color"] = y_gridlines_color
    if x_gridlines is not None:
        plot_kwargs["x_gridlines"] = x_gridlines
    if x_gridlines_color is not None:
        plot_kwargs["x_gridlines_color"] = x_gridlines_color
    if legend_placement is not None:
        plot_kwargs["legend_placement"] = legend_placement
    if height is not None:
        plot_kwargs["height"] = height
    if character_set is not None:
        plot_kwargs["character_set"] = character_set
    if rounded_corners is not None:
        plot_kwargs["rounded_corners"] = rounded_corners
    try:
        plot(**plot_kwargs)
    except IOError as e:
        raise IOError(f"Could not _uniplot_ {data_array.value=}") from e


def _normalize_tracking_type(tracking_type: str | None) -> str | None:
    if tracking_type is None:
        return None
    value = getattr(tracking_type, "value", tracking_type)
    return str(value).lower().replace("_", "-")


def tracker_rotation_from_pose(
    tilt_radians: ndarray,
    orientation_radians: ndarray,
    tracking_type: str | None,
) -> ndarray | None:
    """Signed tracker rotation from surface tilt/orientation (pvlib-style).

    Convention matches pvlib / SAM for N–S single-axis: ``0`` = horizontal,
    negative = toward East, positive = toward West. For E–W axis: negative
    toward North, positive toward South. Night (tilt ≤ 0) is filled with ``0``.
    Returns ``None`` when the tracking type has no single rotation angle
    (two-axis, vertical).
    """
    kind = _normalize_tracking_type(tracking_type)
    # Compare against normalised tokens (lower + hyphen), not display values.
    single_axis = {
        "horizontal-ns",
        "horizontal-ew",
        "inclined",
    }
    if kind not in single_axis:
        return None

    tilt = numpy.asarray(tilt_radians, dtype=float).reshape(-1)
    orientation = numpy.asarray(orientation_radians, dtype=float).reshape(-1)
    if tilt.shape != orientation.shape:
        return None

    night = tilt <= 0.0
    if kind == "horizontal-ew":
        # Face south (≈π) → +tilt; face north (≈0) → −tilt.
        sign = numpy.where(
            (orientation > numpy.pi / 2) & (orientation < 3 * numpy.pi / 2),
            1.0,
            -1.0,
        )
    else:
        # N–S / inclined: face east (≈π/2) → −tilt; face west (≈3π/2) → +tilt.
        sign = numpy.where(
            (orientation > 0.0) & (orientation < numpy.pi),
            -1.0,
            1.0,
        )
    rotation = sign * tilt
    return numpy.where(night, 0.0, rotation)


def _pose_to_horizon_polar_xy(
    azimuth_degrees: float,
    tilt_degrees: float,
    *,
    center_col: float,
    center_row: float,
    radius_cols: float,
    radius_rows: float,
    tilt_full_scale: float = 90.0,
) -> tuple[float, float]:
    """Map pose to polar coords (0°=N clockwise; r∝tilt)."""
    theta = numpy.radians(azimuth_degrees)
    r = min(max(tilt_degrees, 0.0), tilt_full_scale) / tilt_full_scale
    col = center_col + r * radius_cols * numpy.sin(theta)
    row = center_row - r * radius_rows * numpy.cos(theta)
    return col, row


def _draw_ascii_line(
    grid: list[list[str]],
    col0: float,
    row0: float,
    col1: float,
    row1: float,
    glyph: str,
) -> None:
    rows = len(grid)
    cols = len(grid[0]) if rows else 0
    n = max(int(abs(col1 - col0)), int(abs(row1 - row0)), 1)
    for i in range(n + 1):
        t = i / n
        c = int(round(col0 + t * (col1 - col0)))
        r = int(round(row0 + t * (row1 - row0)))
        if 0 <= r < rows and 0 <= c < cols and grid[r][c] in {" ", "·", "*", "o", "x"}:
            grid[r][c] = glyph


def _daytime_pose_segments(
    daytime_indices: ndarray,
    timestamps: DatetimeIndex | None,
    series_length: int,
) -> list[ndarray]:
    """Split daytime sample indices into per-day contiguous runs.

    A new segment starts after a night gap, or when the calendar date changes.
    """
    if daytime_indices.size == 0:
        return []
    dates = None
    if timestamps is not None and len(timestamps) == series_length:
        dates = numpy.asarray(timestamps.date)

    segments: list[list[int]] = [[int(daytime_indices[0])]]
    for previous, current in zip(daytime_indices, daytime_indices[1:]):
        new_day = dates is not None and dates[current] != dates[previous]
        night_gap = int(current) - int(previous) > 1
        if new_day or night_gap:
            segments.append([int(current)])
        else:
            segments[-1].append(int(current))
    return [numpy.asarray(segment, dtype=int) for segment in segments]


def _night_mask_from_solar_altitude(
    solar_altitude_radians: ndarray | None,
    series_length: int,
) -> ndarray | None:
    """Boolean night mask from solar altitude (≤ 0). ``None`` if unavailable.

    Do not infer night from surface tilt: single-axis trackers are often flat
    (tilt = 0) at midday while the sun is up.
    """
    if solar_altitude_radians is None:
        return None
    altitude = numpy.asarray(solar_altitude_radians, dtype=float).reshape(-1)
    if altitude.shape[0] != series_length:
        return None
    return altitude <= 0.0


def _angle_y_gridlines(
    y_min: float,
    y_max: float,
    step_degrees: float,
    *,
    angle_unit: str,
) -> list[float]:
    """Even y ticks between ``y_min`` and ``y_max`` at a degree step (or rad)."""
    from pvgis.constants import DEGREES

    span = float(y_max) - float(y_min)
    if span <= 0.0 or step_degrees <= 0.0:
        return [float(y_min), float(y_max)]
    step = (
        float(step_degrees)
        if angle_unit == DEGREES
        else float(numpy.radians(step_degrees))
    )
    n_intervals = max(1, int(round(span / step)))
    return [float(v) for v in numpy.linspace(y_min, y_max, n_intervals + 1)]


def _pose_plot_height_for_label_step(
    y_min: float,
    y_max: float,
    step_degrees: float,
    *,
    angle_unit: str,
    unit_label: str,
    height_min: int = 17,
    height_max: int = 41,
) -> int:
    """Pick uniplot height so Talbot y labels are ~``step_degrees`` apart.

    Uniplot chooses axis labels from plot height independently of
    ``y_gridlines``; searching heights keeps labels readable without crowding.
    """
    from pvgis.constants import DEGREES

    try:
        from uniplot.axis_labels.extended_talbot_labels import extended_talbot_labels
    except ImportError:
        # Fallback: Talbot prefers ~height/5.6 vertical labels.
        span_deg = (
            float(y_max) - float(y_min)
            if angle_unit == DEGREES
            else float(numpy.degrees(y_max - y_min))
        )
        n_labels = max(2, int(round(span_deg / step_degrees)) + 1)
        return int(numpy.clip(round(n_labels * 5.6), height_min, height_max))

    y_unit = f" {unit_label}"
    best_height = height_min
    best_score = float("inf")
    for height in range(height_min, height_max + 1):
        label_set = extended_talbot_labels(
            x_min=float(y_min),
            x_max=float(y_max),
            available_space=height,
            vertical_direction=True,
            unit=y_unit,
        )
        if label_set is None:
            continue
        values: list[float] = []
        for rendered in label_set.render():
            text = rendered.strip()
            if not text:
                continue
            token = text.split()[0]
            try:
                values.append(float(token))
            except ValueError:
                continue
        if len(values) < 2:
            continue
        steps = numpy.diff(sorted(values))
        median_step = float(numpy.median(numpy.abs(steps)))
        if angle_unit != DEGREES:
            median_step = float(numpy.degrees(median_step))
        target_count = abs(float(y_max) - float(y_min)) / (
            step_degrees
            if angle_unit == DEGREES
            else float(numpy.radians(step_degrees))
        ) + 1.0
        score = abs(median_step - step_degrees) + 0.05 * abs(
            len(values) - target_count
        )
        if score < best_score:
            best_score = score
            best_height = height
    return best_height


def _format_pose_angle_for_legend(value_radians: float, angle_unit: str) -> str:
    """Format one pose angle for polar legend text using ``-aou`` units."""
    from pvgis.constants import DEGREES

    angle_unit = _normalize_angle_output_units(angle_unit)
    if angle_unit == DEGREES:
        return f"{numpy.degrees(value_radians):.0f} degrees"
    return f"{value_radians:.2f} radians"


def print_tracked_pose_horizon_polar(
    orientation_radians: ndarray,
    tilt_radians: ndarray,
    timestamps: DatetimeIndex | None = None,
    *,
    solar_altitude_radians: ndarray | None = None,
    angle_unit: str | None = None,
    title: str = "Tracked facing",
    size: int = 21,
    terminal_width_fraction: float = TERMINAL_WIDTH_FRACTION,
) -> None:
    """Polar plot of daytime tracked facing (orientation + tilt).

    Angle = surface orientation from North clockwise (N/E/S/W); radius =
    surface tilt from horizontal (rim = 90° / π/2 rad). Inputs are radians;
    legend text follows ``angle_unit`` (``-aou``). Night samples (solar
    altitude ≤ 0) are omitted when altitude is provided. Paths are drawn per
    daytime segment (no night/day wrap). Markers: ``o`` / ``x`` = each day's
    start / end, ``*`` = intermediate hours.
    """
    import shutil

    from pvgis.constants import DEGREES

    orientation_radians = numpy.asarray(orientation_radians, dtype=float).reshape(-1)
    tilt_radians = numpy.asarray(tilt_radians, dtype=float).reshape(-1)
    if orientation_radians.size == 0 or orientation_radians.shape != tilt_radians.shape:
        return

    angle_unit = _normalize_angle_output_units(angle_unit)
    # Geometry stays in degrees; legend uses AOU.
    orientation_degrees = numpy.degrees(orientation_radians)
    tilt_degrees = numpy.degrees(tilt_radians)

    night = _night_mask_from_solar_altitude(
        solar_altitude_radians, orientation_radians.size
    )
    daytime = ~night if night is not None else numpy.ones(
        orientation_radians.size, dtype=bool
    )
    if not numpy.any(daytime):
        return

    terminal_columns, _ = shutil.get_terminal_size()
    max_cols = max(24, int(terminal_columns * terminal_width_fraction))
    size = max(15, min(size, (max_cols - 8) // 2 * 2 + 1))
    if size % 2 == 0:
        size += 1
    width = size * 2 + 1
    height = size

    grid = [[" " for _ in range(width)] for _ in range(height)]
    center_col = (width - 1) / 2.0
    center_row = (height - 1) / 2.0
    radius_cols = (width - 1) / 2.0 - 2.0
    radius_rows = (height - 1) / 2.0 - 1.0

    for deg in range(0, 360, 2):
        c, r = _pose_to_horizon_polar_xy(
            deg,
            90.0,
            center_col=center_col,
            center_row=center_row,
            radius_cols=radius_cols,
            radius_rows=radius_rows,
        )
        ci, ri = int(round(c)), int(round(r))
        if 0 <= ri < height and 0 <= ci < width:
            grid[ri][ci] = "·"
    for deg in (0, 90, 180, 270):
        c1, r1 = _pose_to_horizon_polar_xy(
            deg,
            90.0,
            center_col=center_col,
            center_row=center_row,
            radius_cols=radius_cols,
            radius_rows=radius_rows,
        )
        _draw_ascii_line(grid, center_col, center_row, c1, r1, "·")
    for deg in range(0, 360, 4):
        c, r = _pose_to_horizon_polar_xy(
            deg,
            45.0,
            center_col=center_col,
            center_row=center_row,
            radius_cols=radius_cols,
            radius_rows=radius_rows,
        )
        ci, ri = int(round(c)), int(round(r))
        if 0 <= ri < height and 0 <= ci < width and grid[ri][ci] == " ":
            grid[ri][ci] = "·"

    day_idx = numpy.flatnonzero(daytime)
    segments = _daytime_pose_segments(
        day_idx, timestamps, orientation_radians.size
    )

    def _xy(index: int) -> tuple[float, float]:
        return _pose_to_horizon_polar_xy(
            float(orientation_degrees[index]),
            float(tilt_degrees[index]),
            center_col=center_col,
            center_row=center_row,
            radius_cols=radius_cols,
            radius_rows=radius_rows,
        )

    def _cell(index: int) -> tuple[int, int]:
        c, r = _xy(index)
        return int(round(c)), int(round(r))

    def _put_cell(ci: int, ri: int, glyph: str) -> None:
        if 0 <= ri < height and 0 <= ci < width:
            grid[ri][ci] = glyph

    def _put(index: int, glyph: str) -> None:
        ci, ri = _cell(index)
        _put_cell(ci, ri, glyph)

    for segment in segments:
        points = [_xy(int(i)) for i in segment]
        for (c0, r0), (c1, r1) in zip(points, points[1:]):
            _draw_ascii_line(grid, c0, r0, c1, r1, "*")
        # Endpoints last: horizontal-EW often stacks start/end on one south
        # cell (same orientation, similar tilt), so ``x`` used to wipe ``o``.
        if segment.size == 1:
            _put(int(segment[0]), "o")
            continue
        start_i = int(segment[0])
        end_i = int(segment[-1])
        start_cell = _cell(start_i)
        end_cell = _cell(end_i)
        for i in segment[1:-1]:
            _put(int(i), "*")
        if start_cell == end_cell:
            _put_cell(*start_cell, "@")
        else:
            _put(end_i, "x")
            _put(start_i, "o")

    for label, (c, r) in {
        "N": (int(round(center_col)), 0),
        "S": (int(round(center_col)), height - 1),
        "E": (width - 1, int(round(center_row))),
        "W": (0, int(round(center_row))),
    }.items():
        grid[r][c] = label
    grid[int(round(center_row))][int(round(center_col))] = "+"

    n_days = len(segments)
    first = int(segments[0][0])
    last = int(segments[-1][-1])
    span = (
        f"{_format_pose_angle_for_legend(orientation_radians[first], angle_unit)}/"
        f"{_format_pose_angle_for_legend(tilt_radians[first], angle_unit)} → "
        f"{_format_pose_angle_for_legend(orientation_radians[last], angle_unit)}/"
        f"{_format_pose_angle_for_legend(tilt_radians[last], angle_unit)}"
    )
    if angle_unit == DEGREES:
        rim_legend = "center=0 degrees, rim 90 degrees"
    else:
        rim_legend = "center=0 radians, rim 1.57 radians (π/2)"

    period = ""
    if timestamps is not None and len(timestamps) == orientation_radians.size:
        if n_days == 1:
            t0 = timestamps[first]
            t1 = timestamps[last]
            period = (
                f"{t0.strftime('%Y-%m-%d')} "
                f"{t0.strftime('%H:%M')}→ {t1.strftime('%H:%M')}"
            )
        else:
            d0 = timestamps[first].strftime("%Y-%m-%d")
            d1 = timestamps[last].strftime("%Y-%m-%d")
            period = f"{n_days} days {d0}→ {d1}"

    print("[reverse]Polar[/reverse]")
    print(f"              {title}")
    print("╭" + "─" * width + "╮")
    for row in grid:
        print("│" + "".join(row) + "│")
    print("╰" + "─" * width + "╯")
    print(
        "  Axes: North-based orientation (clockwise), "
        f"Coordinate r — Surface Tilt ({rim_legend})"
    )
    if n_days == 1:
        print(
            "  Marks: Morning starting point: o, Daytime positions *, "
            "Evening end x, Coincident start/end: @, Flat position +"
        )
    else:
        print(
            "  Marks: Morning starting point: o (each day), Daytime positions *, "
            "Evening end x (each day), Coincident start/end: @, Flat position +"
        )
    if period:
        print(f"  Range: {period}  facing {span}")
    else:
        print(f"  Range: facing {span}")


def _normalize_angle_output_units(angle_output_units: str | None) -> str:
    """Map ``-aou`` / angle unit tokens to ``degrees`` or ``radians`` (default)."""
    from pvgis.constants import DEGREES, RADIANS

    if angle_output_units is None:
        return RADIANS
    token = str(angle_output_units).strip().lower()
    if token in {DEGREES, "deg", "degree"}:
        return DEGREES
    if token in {RADIANS, "rad", "radian"}:
        return RADIANS
    return RADIANS


def uniplot_tracked_surface_pose_series(
    tilt_series: ndarray,
    timestamps: DatetimeIndex,
    *,
    orientation_series: ndarray | None = None,
    solar_altitude_series: ndarray | None = None,
    axis_tilt: float | None = None,
    tracking_type: str | None = None,
    angle_unit: str | None = None,
    terminal_width_fraction: float = TERMINAL_WIDTH_FRACTION,
    resample_large_series: bool = False,
    include_horizon_polar: bool = True,
) -> None:
    """Terminal pose plots: surface angles and/or tracker rotation, plus polar.

    * All tracking types: Cartesian **surface tilt** and **surface orientation**
      (face angles). When ``solar_altitude_series`` is given, night samples
      (altitude ≤ 0) are omitted on both — not inferred from tilt, since
      daytime flat poses are valid. Vertical / inclined also overlay fixed
      **axis tilt** (kept for the whole series).
    * ``horizontal-ns``, ``horizontal-ew``, ``inclined``: additionally signed
      **tracker rotation** (−90°…+90°, night 0) — pvlib ``tracker_theta``
      style for the single joint. Not used for vertical / two-axis.
    * When orientation is available: a polar of daytime (orientation, tilt).
    * ``angle_unit`` follows ``-aou`` (``radians`` default, or ``degrees``).
    """
    from pvgis.cli.formatting import format_mounting_or_tracking_label
    from pvgis.constants import DEGREES, RADIANS

    tilt = numpy.asarray(tilt_series, dtype=float).reshape(-1)
    if tilt.size == 0 or timestamps is None or len(timestamps) == 0:
        return

    kind = _normalize_tracking_type(tracking_type)
    type_label = (
        f" · {format_mounting_or_tracking_label(tracking_type)}"
        if tracking_type
        else ""
    )
    angle_unit = _normalize_angle_output_units(angle_unit)
    to_display = numpy.degrees if angle_unit == DEGREES else (lambda x: x)
    # Follow ``-aou`` for axis unit text and tick spacing.
    unit = DEGREES if angle_unit == DEGREES else RADIANS
    half_turn = 90.0 if angle_unit == DEGREES else numpy.pi / 2
    full_turn = 360.0 if angle_unit == DEGREES else 2 * numpy.pi
    # Target spacing in degrees; converted when AOU is radians.
    tilt_step_degrees = 45.0
    rotation_step_degrees = 45.0
    orientation_step_degrees = 90.0
    tilt_plot_height = _pose_plot_height_for_label_step(
        0.0,
        half_turn,
        tilt_step_degrees,
        angle_unit=angle_unit,
        unit_label=unit,
    )
    rotation_plot_height = _pose_plot_height_for_label_step(
        -half_turn,
        half_turn,
        rotation_step_degrees,
        angle_unit=angle_unit,
        unit_label=unit,
    )
    orientation_plot_height = _pose_plot_height_for_label_step(
        0.0,
        full_turn,
        orientation_step_degrees,
        angle_unit=angle_unit,
        unit_label=unit,
    )
    tilt_gridlines = _angle_y_gridlines(
        0.0, half_turn, tilt_step_degrees, angle_unit=angle_unit
    )
    rotation_gridlines = _angle_y_gridlines(
        -half_turn, half_turn, rotation_step_degrees, angle_unit=angle_unit
    )
    orientation_gridlines = _angle_y_gridlines(
        0.0, full_turn, orientation_step_degrees, angle_unit=angle_unit
    )
    night = _night_mask_from_solar_altitude(solar_altitude_series, tilt.size)

    orientation = None
    if orientation_series is not None:
        orientation = numpy.asarray(orientation_series, dtype=float).reshape(-1)
        if orientation.shape != tilt.shape:
            orientation = None

    if orientation is not None:
        rotation = tracker_rotation_from_pose(tilt, orientation, tracking_type)
        if rotation is not None:
            rotation_plot = to_display(rotation).astype(float).copy()
            if night is not None:
                rotation_plot[night] = numpy.nan
            uniplot_data_array_series(
                data_array=rotation_plot,
                timestamps=timestamps,
                resample_large_series=resample_large_series,
                lines=True,
                color=["yellow"],
                y_min=-half_turn,
                y_max=half_turn,
                y_gridlines=rotation_gridlines,
                y_gridlines_color=True,
                legend_placement="vertical",
                height=rotation_plot_height,
                character_set="braille",
                rounded_corners=True,
                title=f"Tracker rotation{type_label}",
                label="Tracker rotation",
                unit=unit,
                terminal_width_fraction=terminal_width_fraction,
            )

    # Face tilt + orientation for every tracking type.
    tilt_plot = to_display(tilt).astype(float).copy()
    if night is not None:
        tilt_plot[night] = numpy.nan
    show_axis = axis_tilt is not None and kind in {
        "vertical",
        "inclined",
    }
    if show_axis:
        axis_tilt_plot = numpy.full(
            tilt_plot.shape,
            float(to_display(float(axis_tilt))),
            dtype=float,
        )
        uniplot_data_array_series(
            data_array=axis_tilt_plot,
            list_extra_data_arrays=[tilt_plot],
            timestamps=timestamps,
            resample_large_series=resample_large_series,
            lines=True,
            color=["magenta", "yellow"],
            y_min=0.0,
            y_max=half_turn,
            y_gridlines=tilt_gridlines,
            y_gridlines_color=True,
            legend_placement="vertical",
            height=tilt_plot_height,
            character_set="braille",
            rounded_corners=True,
            title=f"Surface tilt{type_label}",
            label="Axis tilt",
            extra_legend_labels=["Surface tilt"],
            unit=unit,
            terminal_width_fraction=terminal_width_fraction,
        )
    else:
        uniplot_data_array_series(
            data_array=tilt_plot,
            timestamps=timestamps,
            resample_large_series=resample_large_series,
            lines=True,
            color=["yellow"],
            y_min=0.0,
            y_max=half_turn,
            y_gridlines=tilt_gridlines,
            y_gridlines_color=True,
            legend_placement="vertical",
            height=tilt_plot_height,
            character_set="braille",
            rounded_corners=True,
            title=f"Surface tilt{type_label}",
            label="Surface tilt",
            unit=unit,
            terminal_width_fraction=terminal_width_fraction,
        )

    if orientation is not None:
        orientation_plot = to_display(orientation).astype(float).copy()
        if night is not None:
            orientation_plot[night] = numpy.nan
        uniplot_data_array_series(
            data_array=orientation_plot,
            timestamps=timestamps,
            resample_large_series=resample_large_series,
            lines=True,
            color=["cyan"],
            y_min=0.0,
            y_max=full_turn,
            y_gridlines=orientation_gridlines,
            y_gridlines_color=True,
            legend_placement="vertical",
            height=orientation_plot_height,
            character_set="braille",
            rounded_corners=True,
            title=f"Surface orientation{type_label}",
            label="Surface orientation",
            unit=unit,
            terminal_width_fraction=terminal_width_fraction,
        )

    if include_horizon_polar and orientation is not None:
        print_tracked_pose_horizon_polar(
            orientation,
            tilt,
            timestamps,
            solar_altitude_radians=solar_altitude_series,
            angle_unit=angle_unit,
            title=f"Tracked facing{type_label}",
            terminal_width_fraction=terminal_width_fraction,
        )


# Backward-compatible alias used by earlier call sites / tests.
def uniplot_tracked_surface_tilt_series(*args, **kwargs) -> None:
    """Alias for :func:`uniplot_tracked_surface_pose_series` (tilt-focused)."""
    return uniplot_tracked_surface_pose_series(*args, **kwargs)


def uniplot_tracked_poses_from_components(
    components: dict,
    timestamps: DatetimeIndex,
    *,
    angle_output_units: str | None = None,
    terminal_width_fraction: float = TERMINAL_WIDTH_FRACTION,
    resample_large_series: bool = False,
) -> None:
    """Plot tracked tilt and orientation from photovoltaic ``components``.

    ``angle_output_units`` follows CLI ``-aou`` (default ``radians``). When
    omitted, falls back to ``components['unit']`` if present.
    """
    from pvgis.api.surface.mounting import MountingType
    from pvgis.constants import (
        AXIS_TILT_COLUMN_NAME,
        DEGREES,
        MOUNTING_COLUMN_NAME,
        UNITS_COLUMN_NAME,
        TRACKED_POSE_SOLAR_ALTITUDE_COLUMN_NAME,
        TRACKED_SURFACE_ORIENTATION_COLUMN_NAME,
        TRACKED_SURFACE_TILT_COLUMN_NAME,
        TRACKING_TYPE_COLUMN_NAME,
    )

    if components.get(MOUNTING_COLUMN_NAME) not in (
        MountingType.tracking.value,
        MountingType.tracking,
    ):
        return
    tilt_series = components.get(TRACKED_SURFACE_TILT_COLUMN_NAME)
    if tilt_series is None:
        return

    if angle_output_units is None:
        angle_output_units = components.get(UNITS_COLUMN_NAME)
    angle_unit = _normalize_angle_output_units(angle_output_units)

    axis_tilt = components.get(AXIS_TILT_COLUMN_NAME)
    # Axis tilt in components is already in angle_output_units; convert back to
    # radians for the pose helper which expects radians.
    axis_tilt_radians = None
    if axis_tilt is not None:
        axis_tilt = float(axis_tilt)
        if angle_unit == DEGREES:
            axis_tilt_radians = numpy.radians(axis_tilt)
        else:
            axis_tilt_radians = axis_tilt

    uniplot_tracked_surface_pose_series(
        tilt_series=tilt_series,
        timestamps=timestamps,
        orientation_series=components.get(TRACKED_SURFACE_ORIENTATION_COLUMN_NAME),
        solar_altitude_series=components.get(TRACKED_POSE_SOLAR_ALTITUDE_COLUMN_NAME),
        axis_tilt=axis_tilt_radians,
        tracking_type=components.get(TRACKING_TYPE_COLUMN_NAME),
        angle_unit=angle_unit,
        terminal_width_fraction=terminal_width_fraction,
        resample_large_series=resample_large_series,
    )


def uniplot_solar_position_series(
    solar_position_series: dict,
    position_parameters: [SolarPositionParameter] = SolarPositionParameter.all,
    timestamps: DatetimeIndex | None = None,
    timezone: ZoneInfo | None = None,
    # index: bool = False,
    surface_orientation=None,
    surface_tilt=None,
    longitude: float = None,
    latitude: float = None,
    # time_series_2: Path = None,
    convert_false_to_none: bool = True,
    resample_large_series: bool = False,
    lines: bool = True,
    supertitle: str = None,
    title: str = None,
    label: str = None,
    legend_labels: str = None,
    # unit: str = UNIT_NAME,
    caption: bool = True,
    terminal_width_fraction: float = TERMINAL_WIDTH_FRACTION,
    verbose: int = VERBOSE_LEVEL_DEFAULT,
):
    """ """
    individual_series = None
    individual_series_labels = None

    for model_name, model_result in solar_position_series.items():
        # First, _pop_ solar incidence series, if any and not a string !
        solar_incidence_series = (
            model_result.pop(SolarPositionParameter.incidence, numpy.array([]))
            if not isinstance(model_result.get(SolarPositionParameter.incidence), str)
            else None
        )

        # If this is the case : adjust the label for the incidence series
        if solar_incidence_series.size > 0:
            label = (
                f"{model_result.get(INCIDENCE_DEFINITION, NOT_AVAILABLE)} "
                + "Incidence "
                + f" ({model_result.get(INCIDENCE_ALGORITHM_NAME, NOT_AVAILABLE)})"
            )

        # However, and except for the series command, we expect _one_ angular metric time series
        if len(position_parameters) == 1:
            solar_position_metric_series = model_result.pop(position_parameters[0])

        else:  # pop the first item from the `model_result`
            solar_position_metric_series = (
                solar_incidence_series
                if solar_incidence_series is not None
                else model_result.pop(0)
            )
            # get the rest of metrics too -- Why not pop ? ReviewMe ----------
            individual_series = [
                model_result.get(parameter, numpy.array([]))
                for parameter in position_parameters
                if not isinstance(model_result.get(parameter), str)
                and parameter != SolarPositionParameter.incidence
            ]
            # ----------------------------------------------------------------
            individual_series_labels = []
            for parameter in position_parameters:
                # Note : pop-ing the parameter from position_parameters causes
                # missing labels in the final "uniplot" !
                # position_parameters.pop(position_parameters.index(parameter))
                if (
                    parameter.name
                    in SolarPositionParameterColumnName.__members__.keys()
                    and parameter.name
                    != SolarPositionParameterColumnName.incidence.name
                ):
                    metric_label = SOLAR_POSITION_PARAMETER_COLUMN_NAMES[parameter]
                    # Add the origin-of-azimuth in the label for solar azimuth series
                    if parameter == SolarPositionParameterColumnName.azimuth:
                        metric_label = (
                            [
                                f"{label} {model_result.get(AZIMUTH_ORIGIN_NAME, NOT_AVAILABLE)}"
                                for label in metric_label
                            ]
                            if isinstance(metric_label, list)
                            else f"{metric_label} {model_result.get(AZIMUTH_ORIGIN_NAME, NOT_AVAILABLE)}"
                        )
                    # extend or append to the list of labels
                    if isinstance(metric_label, list):
                        individual_series_labels.extend(metric_label)
                    else:
                        individual_series_labels.append(metric_label)

        if verbose > DEBUG_AFTER_THIS_VERBOSITY_LEVEL:
            debug(locals())

        # print(f'Metric to plot {solar_position_metric_series}')
        uniplot_data_array_series(
            data_array=solar_position_metric_series,
            list_extra_data_arrays=individual_series,
            longitude=longitude,
            latitude=latitude,
            timestamps=timestamps,
            convert_false_to_none=convert_false_to_none,
            resample_large_series=resample_large_series,
            lines=True,
            supertitle=f"{supertitle} {model_name}",
            title=title,
            label=label,
            extra_legend_labels=individual_series_labels,
            unit=model_result.get(UNIT_NAME, UNITLESS),
            terminal_width_fraction=terminal_width_fraction,
            verbose=verbose,
        )
        # if caption:
        #     # Positioning
        #     from pvgis.cli.print import (
        #         build_position_table,
        #         build_position_panel,
        #         build_time_table,
        #     )
        #     from pvgis.api.utilities.conversions import round_float_values
        #     position_table = build_position_table()
        #     positioning_rounding_places = 3
        #     latitude = round_float_values(
        #         latitude, positioning_rounding_places
        #     )  # rounding_places)
        #     # position_table.add_row(f"{LATITUDE_NAME}", f"[bold]{latitude}[/bold]")
        #     longitude = round_float_values(
        #         longitude, positioning_rounding_places
        #     )  # rounding_places)
        #     surface_orientation = round_float_values(
        #         surface_orientation, positioning_rounding_places
        #     )
        #     surface_tilt = round_float_values(surface_tilt, positioning_rounding_places)
        #     position_table.add_row(
        #         f"{latitude}",
        #         f"{longitude}",
        #         # f"{elevation}",
        #         f"{surface_orientation}",
        #         f"{surface_tilt}",
        #     )
        #     # position_table.add_row("Time :", f"{timestamp[0]}")
        #     # position_table.add_row("Time zone :", f"{timezone}")

        #     # longest_label_length = max(len(key) for key in dictionary.keys())
        #     longest_label_length = max(
        #         len(key)
        #         for key in [SURFACE_ORIENTATION_COLUMN_NAME, SURFACE_TILT_COLUMN_NAME]
        #     )
        #     surface_position_keys = {
        #         SURFACE_ORIENTATION_NAME,
        #         SURFACE_TILT_NAME,
        #         ANGLE_UNIT_NAME,
        #         # INCIDENCE_DEFINITION,
        #         # UNIT_NAME,
        #     }
        #     for key, value in dictionary.items():
        #         if key in surface_position_keys:
        #             padded_key = f"{key} :".ljust(longest_label_length + 3, " ")
        #             if key == INCIDENCE_DEFINITION:
        #                 value = f"[yellow]{value}[/yellow]"
        #             position_table.add_row(padded_key, str(value))

        #     position_panel = build_position_panel(position_table)

        #     time_table = build_time_table()
        #     time_table.add_row(
        #         str(timestamps.strftime("%Y-%m-%d %H:%M").values[0]),
        #         str(timestamps.freqstr),
        #         str(timestamps.strftime("%Y-%m-%d %H:%M").values[-1]),
        #     )
        #     time_panel = Panel(
        #         time_table,
        #         # title="Time",
        #         # subtitle="Time",
        #         # subtitle_align="right",
        #         safe_box=True,
        #         expand=False,
        #         padding=(0, 2),
        #     )
        #     caption_columns = Columns(
        #         [position_panel, time_panel],
        #         # expand=True,
        #         # equal=True,
        #         padding=3,
        #     )

        #     # fingerprint = dictionary.get(FINGERPRINT_COLUMN_NAME, None)
        #     # columns = build_version_and_fingerprint_columns(fingerprint)

        #     from rich.console import Group

        #     group = Group(
        #         caption_columns,
        #     )
        #     # panel_group = Group(
        #     #         Panel(
        #     #             performance_table,
        #     #             title='Analysis of Energy',
        #     #             expand=False,
        #     #             # style="on black",
        #     #             ),
        #     #         columns,
        #     #     # Panel(table),
        #     #     # Panel(position_panel),
        #     # #     Panel("World", style="on red"),
        #     #         fit=False
        #     # )

        #     # Console().print(panel_group)
        #     # Console().print(Panel(performance_table))
        #     Console().print(group)


from typing import Dict


def uniplot_spectral_factor_series(
    spectral_factor_dictionary: Dict,
    spectral_factor_model: List,
    photovoltaic_module_type: List,
    timestamps: DatetimeIndex,
    convert_false_to_none: bool = True,
    resample_large_series: bool = False,
    supertitle: str = "Spectral Factor Series",
    title: str = "Spectral Factor",
    terminal_width_fraction: float = 0.9,
    verbose: int = 0,
):
    """Plot spectral factor series for different module types in the terminal using the uniplot library.

    Parameters
    ----------
    - spectral_factor: Dictionary containing spectral factor data.
    - spectral_factor_model: List of spectral factor models.
    - photovoltaic_module_type: List of photovoltaic module types.
    - timestamps: DatetimeIndex of the time series.
    convert_false_to_none : bool
        Convert False to None for arrays of type bool. This is meaningful in
        the context of Uniplot in order to plot series of Boolean values along
        with numeric ones.  For example, plot series of _surface in-shade_,
        which is a series of True or False _states_, alongside other soloar
        position series, i.e. solar altitude.  Only True entries are then
        visualised which shows when the solar surface in question
        is directly sunlit.
    - resample_large_series: Whether to resample large series.
    - supertitle: Supertitle for the plot.
    - title: Title for the plot.
    - terminal_width_fraction: Width of the terminal for plotting.
    - verbose: Verbosity level.
    """
    data_arrays = []
    labels = []

    for spectral_factor_model, result in spectral_factor_dictionary.items():
        title += f" ({spectral_factor_model.value})"
        for module_type in result:
            spectral_factor_for_module = spectral_factor_dictionary[
                spectral_factor_model
            ][module_type]
            spectral_factor_series = spectral_factor_for_module.get(
                SPECTRAL_FACTOR_COLUMN_NAME
            )

            # if needed
            if isinstance(spectral_factor_series, memoryview):
                spectral_factor_data = numpy.array(spectral_factor_series)

            data_array = xarray.DataArray(
                spectral_factor_series, coords=[timestamps], dims=["time"]
            )
            data_arrays.append(data_array)

            label = f"{module_type.value}"
            if len([spectral_factor_model]) > 1:
                label += f" {spectral_factor_model.name}"
            labels.append(label)

        uniplot_data_array_series(
            data_array=data_arrays[0],
            list_extra_data_arrays=data_arrays[1:],
            timestamps=timestamps,
            convert_false_to_none=convert_false_to_none,
            resample_large_series=resample_large_series,
            lines=True,
            supertitle=supertitle,
            title=title,
            label=labels[0],
            extra_legend_labels=labels[1:],
            unit="",
            terminal_width_fraction=terminal_width_fraction,
            verbose=verbose,
        )
