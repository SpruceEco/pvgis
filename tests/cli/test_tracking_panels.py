"""Tracking-aware Solar Surface panel / Position caption."""

import re
from io import StringIO

from rich.console import Console

from pvgis.api.surface.mounting import MountingType, TrackingType
from pvgis.cli.print.irradiance import print_irradiance_table_2
from pvgis.cli.print.performance import (
    build_position_table,
    print_change_percentages_panel,
)
from pvgis.constants import (
    AXIS_TILT_COLUMN_NAME,
    MOUNTING_COLUMN_NAME,
    PHOTOVOLTAIC_POWER_COLUMN_NAME,
    SURFACE_ORIENTATION_COLUMN_NAME,
    SURFACE_TILT_COLUMN_NAME,
    TRACKING_TYPE_COLUMN_NAME,
)
from pandas import DatetimeIndex, Timestamp
import numpy as np


def _plain(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def test_fixed_position_table_has_orientation_and_tilt():
    table = build_position_table(tracking=False)
    headers = [column.header for column in table.columns]
    assert any("orientation" in str(h).lower() for h in headers)
    assert any("tilt" in str(h).lower() for h in headers)
    assert not any("mounting" in str(h).lower() for h in headers)


def test_tracking_position_table_has_mounting_and_type_not_orientation():
    table = build_position_table(tracking=True, include_axis_tilt=False)
    headers = [column.header for column in table.columns]
    joined = " ".join(str(h).lower() for h in headers)
    assert "mounting" in joined
    assert "tracking" in joined
    assert "orientation" not in joined


def test_tracking_vertical_position_table_includes_axis_tilt():
    table = build_position_table(tracking=True, include_axis_tilt=True)
    headers = [column.header for column in table.columns]
    joined = " ".join(str(h).lower() for h in headers)
    assert "axis" in joined and "tilt" in joined


def test_energy_panel_tracking_omits_fake_fixed_pose():
    timestamps = DatetimeIndex([Timestamp("2014-01-01 12:00", tz="UTC")])
    dictionary = {
        PHOTOVOLTAIC_POWER_COLUMN_NAME: np.array([100.0]),
        MOUNTING_COLUMN_NAME: MountingType.tracking.value,
        TRACKING_TYPE_COLUMN_NAME: TrackingType.two_axis.value,
        # Placeholders that must not appear as the surface pose.
        SURFACE_ORIENTATION_COLUMN_NAME: 180.0,
        SURFACE_TILT_COLUMN_NAME: 0.0,
    }
    buffer = StringIO()
    console = Console(file=buffer, force_terminal=False, width=120, color_system=None)
    # Patch the module console used by the printer if it constructs its own;
    # call through with a monkeypatched Console via rich's default is hard —
    # instead assert via build_position_table path by capturing print output
    # from print_change_percentages_panel after injecting Console.
    import pvgis.cli.print.performance as performance_print

    original_console = getattr(performance_print, "Console", Console)

    class RecordingConsole(Console):
        def __init__(self, *args, **kwargs):
            kwargs.setdefault("file", buffer)
            kwargs.setdefault("force_terminal", False)
            kwargs.setdefault("width", 120)
            kwargs.setdefault("color_system", None)
            super().__init__(*args, **kwargs)

    performance_print.Console = RecordingConsole
    try:
        print_change_percentages_panel(
            longitude=8.628,
            latitude=45.812,
            elevation=214,
            timestamps=timestamps,
            dictionary=dictionary,
            include_analysis_table=False,
            verbose=0,
        )
    finally:
        performance_print.Console = original_console

    rendered = _plain(buffer.getvalue())
    plain = rendered.lower()
    assert "Tracking" in rendered or "Two-Axis" in rendered
    assert "mounting" in plain
    # Must not present placeholder orientation/tilt as the panel pose.
    assert "180" not in plain
    assert not re.search(r"surface orientation", plain)


def test_power_caption_tracking_shows_mounting_not_orientation():
    timestamps = DatetimeIndex([Timestamp("2014-01-01 12:00", tz="UTC")])
    dictionary = {
        PHOTOVOLTAIC_POWER_COLUMN_NAME: np.array([100.0]),
        MOUNTING_COLUMN_NAME: MountingType.tracking.value,
        TRACKING_TYPE_COLUMN_NAME: TrackingType.two_axis.value,
        SURFACE_ORIENTATION_COLUMN_NAME: 180.0,
        SURFACE_TILT_COLUMN_NAME: 0.0,
    }
    buffer = StringIO()
    import pvgis.cli.print.irradiance as irradiance_print

    original_console = irradiance_print.Console

    class RecordingConsole(Console):
        def __init__(self, *args, **kwargs):
            kwargs.setdefault("file", buffer)
            kwargs.setdefault("force_terminal", False)
            kwargs.setdefault("width", 120)
            kwargs.setdefault("color_system", None)
            super().__init__(*args, **kwargs)

    irradiance_print.Console = RecordingConsole
    try:
        print_irradiance_table_2(
            longitude=8.628,
            latitude=45.812,
            elevation=214,
            timestamps=timestamps,
            dictionary=dictionary,
            verbose=1,
            surface_orientation=True,
            surface_tilt=True,
        )
    finally:
        irradiance_print.Console = original_console

    rendered = _plain(buffer.getvalue())
    plain = rendered.lower()
    assert "mounting" in plain
    assert "Two-Axis" in rendered or "Tracking" in rendered
    # Caption Position block should not advertise fixed orientation/tilt.
    assert "surface orientation: 180" not in plain
    assert "surface tilt: 0" not in plain


def test_format_mounting_or_tracking_label():
    from pvgis.cli.formatting import format_mounting_or_tracking_label

    assert format_mounting_or_tracking_label("tracking") == "Tracking"
    assert format_mounting_or_tracking_label("two-axis") == "Two-Axis"
    assert format_mounting_or_tracking_label("horizontal-ns") == "Horizontal-NS"
    assert format_mounting_or_tracking_label("Two-Axis") == "Two-Axis"
    assert format_mounting_or_tracking_label(TrackingType.vertical) == "Vertical"
    assert format_mounting_or_tracking_label(TrackingType.two_axis) == "Two-Axis"
    assert format_mounting_or_tracking_label(MountingType.tracking) == "Tracking"


def test_uniplot_tracked_pose_helper_two_axis_tilt_and_orientation():
    from contextlib import redirect_stdout
    from math import pi
    from unittest.mock import patch

    from pvgis.api.plot import uniplot_tracked_surface_pose_series
    from pvgis.constants import DEGREES

    timestamps = DatetimeIndex(
        [Timestamp(f"2014-01-01 {h:02d}:00", tz="UTC") for h in range(6)]
    )
    # Daytime can be flat (tilt 0); night is solar altitude ≤ 0.
    tilt = np.array([0.0, 0.0, pi / 6, 0.0, pi / 6, 0.0])
    orientation = np.array([0.0, 0.0, pi / 2, pi, 3 * pi / 2, 0.0])
    solar_altitude = np.array([-0.1, -0.05, 0.3, 0.5, 0.2, -0.1])
    captured: list[np.ndarray] = []

    def _capture_series(*, data_array, **kwargs):
        captured.append(np.asarray(data_array, dtype=float).copy())

    buffer = StringIO()
    with (
        redirect_stdout(buffer),
        patch("pvgis.api.plot.uniplot_data_array_series", side_effect=_capture_series),
    ):
        uniplot_tracked_surface_pose_series(
            tilt,
            timestamps,
            orientation_series=orientation,
            solar_altitude_series=solar_altitude,
            tracking_type=TrackingType.two_axis.value,
            angle_unit=DEGREES,
            terminal_width_fraction=0.5,
        )
    # Surface tilt then orientation; night from altitude, daytime flat kept.
    assert len(captured) == 2
    tilt_plot, orientation_plot = captured
    assert np.isnan(tilt_plot[0]) and np.isnan(tilt_plot[1]) and np.isnan(tilt_plot[-1])
    assert np.isfinite(tilt_plot[2]) and tilt_plot[3] == 0.0 and np.isfinite(tilt_plot[4])
    assert np.isnan(orientation_plot[0]) and np.isnan(orientation_plot[-1])
    assert np.isfinite(orientation_plot[2:5]).all()
    plain = buffer.getvalue().lower()
    assert "azimuth" not in plain
    assert "polar" in plain


def test_daytime_pose_segments_split_multi_day():
    from pvgis.api.plot import _daytime_pose_segments

    timestamps = DatetimeIndex(
        [Timestamp(f"2014-01-0{d} {h:02d}:00", tz="UTC") for d in (1, 2) for h in range(24)]
    )
    # Daytime hours 8–15 on each day (indices within each 24-h block).
    daytime = np.array(
        [8, 9, 10, 11, 12, 13, 14, 15, 24 + 8, 24 + 9, 24 + 10, 24 + 11],
        dtype=int,
    )
    segments = _daytime_pose_segments(daytime, timestamps, len(timestamps))
    assert len(segments) == 2
    assert list(segments[0]) == [8, 9, 10, 11, 12, 13, 14, 15]
    assert list(segments[1]) == [24 + 8, 24 + 9, 24 + 10, 24 + 11]


def test_uniplot_tracked_pose_helper_single_axis_rotation():
    from contextlib import redirect_stdout
    from math import pi

    from pvgis.api.plot import (
        tracker_rotation_from_pose,
        uniplot_tracked_surface_pose_series,
    )
    from pvgis.constants import DEGREES

    timestamps = DatetimeIndex(
        [Timestamp(f"2014-01-01 {h:02d}:00", tz="UTC") for h in range(6)]
    )
    # Morning east (−), noon flat, afternoon west (+).
    tilt = np.array([0.0, pi / 3, pi / 6, 0.0, pi / 6, pi / 3])
    orientation = np.array([pi / 2, pi / 2, pi / 2, pi / 2, 1.5 * pi, 1.5 * pi])
    rotation = tracker_rotation_from_pose(
        tilt, orientation, TrackingType.horizontal_ns.value
    )
    assert rotation is not None
    assert rotation[1] < 0
    assert rotation[4] > 0
    # Legacy lowercase tokens still resolve through normalisation.
    assert tracker_rotation_from_pose(tilt, orientation, "horizontal-ns") is not None

    buffer = StringIO()
    with redirect_stdout(buffer):
        uniplot_tracked_surface_pose_series(
            tilt,
            timestamps,
            orientation_series=orientation,
            tracking_type=TrackingType.horizontal_ns.value,
            angle_unit=DEGREES,
            terminal_width_fraction=0.5,
        )
    plain = buffer.getvalue().lower()
    assert "tracker rotation" in plain
    assert "surface tilt" in plain
    assert "surface orientation" in plain
    assert "polar" in plain


def test_uniplot_tracked_pose_helper_inclined_shows_tilt_and_orientation():
    from contextlib import redirect_stdout
    from math import pi

    from pvgis.api.plot import uniplot_tracked_surface_pose_series
    from pvgis.constants import DEGREES

    timestamps = DatetimeIndex(
        [Timestamp(f"2014-01-01 {h:02d}:00", tz="UTC") for h in range(6)]
    )
    tilt = np.array([0.0, 0.3, 0.5, 0.6, 0.4, 0.0])
    orientation = np.array([0.0, 2.0, 2.5, 3.2, 4.0, 0.0])
    buffer = StringIO()
    with redirect_stdout(buffer):
        uniplot_tracked_surface_pose_series(
            tilt,
            timestamps,
            orientation_series=orientation,
            axis_tilt=0.7,
            tracking_type=TrackingType.inclined.value,
            angle_unit=DEGREES,
            terminal_width_fraction=0.5,
        )
    plain = buffer.getvalue().lower()
    assert "tracker rotation" in plain
    assert "surface tilt" in plain
    assert "surface orientation" in plain
    assert "axis tilt" in plain
    assert "polar" in plain


def test_uniplot_from_components_skips_fixed():
    from pvgis.api.plot import uniplot_tracked_poses_from_components

    timestamps = DatetimeIndex([Timestamp("2014-01-01 12:00", tz="UTC")])
    uniplot_tracked_poses_from_components(
        {MOUNTING_COLUMN_NAME: MountingType.fixed.value},
        timestamps,
    )


def test_uniplot_from_components_respects_angle_output_units():
    from contextlib import redirect_stdout
    from math import pi
    from unittest.mock import patch

    from pvgis.api.plot import uniplot_tracked_poses_from_components
    from pvgis.constants import (
        DEGREES,
        RADIANS,
        TRACKED_POSE_SOLAR_ALTITUDE_COLUMN_NAME,
        TRACKED_SURFACE_ORIENTATION_COLUMN_NAME,
        TRACKED_SURFACE_TILT_COLUMN_NAME,
    )

    timestamps = DatetimeIndex(
        [Timestamp(f"2014-01-01 {h:02d}:00", tz="UTC") for h in range(4)]
    )
    components = {
        MOUNTING_COLUMN_NAME: MountingType.tracking.value,
        TRACKING_TYPE_COLUMN_NAME: TrackingType.two_axis.value,
        TRACKED_SURFACE_TILT_COLUMN_NAME: np.array([0.0, pi / 6, pi / 4, 0.0]),
        TRACKED_SURFACE_ORIENTATION_COLUMN_NAME: np.array(
            [0.0, pi / 2, pi, 0.0]
        ),
        TRACKED_POSE_SOLAR_ALTITUDE_COLUMN_NAME: np.array([-0.1, 0.3, 0.5, -0.1]),
    }
    captured: list[tuple] = []

    def _capture(*, data_array, unit=None, **kwargs):
        captured.append((np.asarray(data_array, dtype=float).copy(), unit))

    with (
        redirect_stdout(StringIO()),
        patch("pvgis.api.plot.uniplot_data_array_series", side_effect=_capture),
    ):
        uniplot_tracked_poses_from_components(
            components,
            timestamps,
            angle_output_units=RADIANS,
        )
    # Radians AOU: leave values in radians; labels use "radians".
    tilt_values, tilt_unit = captured[0]
    assert tilt_unit == RADIANS
    assert np.isclose(tilt_values[1], pi / 6)

    captured.clear()
    with (
        redirect_stdout(StringIO()),
        patch("pvgis.api.plot.uniplot_data_array_series", side_effect=_capture),
    ):
        uniplot_tracked_poses_from_components(
            components,
            timestamps,
            angle_output_units=DEGREES,
        )
    tilt_values, tilt_unit = captured[0]
    assert tilt_unit == DEGREES
    assert np.isclose(tilt_values[1], 30.0)


def test_power_caption_vertical_includes_axis_tilt():
    timestamps = DatetimeIndex([Timestamp("2014-01-01 12:00", tz="UTC")])
    dictionary = {
        PHOTOVOLTAIC_POWER_COLUMN_NAME: np.array([100.0]),
        MOUNTING_COLUMN_NAME: MountingType.tracking.value,
        TRACKING_TYPE_COLUMN_NAME: TrackingType.vertical.value,
        AXIS_TILT_COLUMN_NAME: 30.0,
    }
    buffer = StringIO()
    import pvgis.cli.print.irradiance as irradiance_print

    original_console = irradiance_print.Console

    class RecordingConsole(Console):
        def __init__(self, *args, **kwargs):
            kwargs.setdefault("file", buffer)
            kwargs.setdefault("force_terminal", False)
            kwargs.setdefault("width", 120)
            kwargs.setdefault("color_system", None)
            super().__init__(*args, **kwargs)

    irradiance_print.Console = RecordingConsole
    try:
        print_irradiance_table_2(
            longitude=8.628,
            latitude=45.812,
            elevation=214,
            timestamps=timestamps,
            dictionary=dictionary,
            verbose=1,
        )
    finally:
        irradiance_print.Console = original_console

    plain = _plain(buffer.getvalue()).lower()
    assert "vertical" in plain
    assert "axis tilt" in plain
    assert "30" in plain



def test_polar_coincident_start_end_mark():
    """Horizontal-EW can map morning/evening to one cell; use @ not only x."""
    from contextlib import redirect_stdout
    from math import pi

    from pvgis.api.plot import print_tracked_pose_horizon_polar
    from pvgis.constants import DEGREES, RADIANS

    # Same orientation, nearly same tilt → identical rounded polar cell.
    orientation = np.full(6, pi)
    tilt = np.radians([0.0, 80.0, 79.5, 79.0, 80.5, 0.0])
    # Ends are night; keep a daytime flat sample so tilt=0 is not treated as night.
    solar_altitude = np.array([-0.1, 0.4, 0.5, 0.45, 0.3, -0.1])
    timestamps = DatetimeIndex(
        [Timestamp(f"2014-01-01 {h:02d}:00", tz="UTC") for h in range(6)]
    )
    buffer = StringIO()
    with redirect_stdout(buffer):
        print_tracked_pose_horizon_polar(
            orientation,
            tilt,
            timestamps,
            solar_altitude_radians=solar_altitude,
            angle_unit=DEGREES,
        )
    plain = _plain(buffer.getvalue())
    assert "@" in plain
    assert "Coincident start/end" in plain
    assert "degrees" in plain
    assert "rim 90 degrees" in plain

    buffer = StringIO()
    with redirect_stdout(buffer):
        print_tracked_pose_horizon_polar(
            orientation,
            tilt,
            timestamps,
            solar_altitude_radians=solar_altitude,
            angle_unit=RADIANS,
        )
    plain = _plain(buffer.getvalue()).lower()
    assert "radians" in plain
    assert "rim 1.57 radians" in plain
