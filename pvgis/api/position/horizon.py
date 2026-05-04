import matplotlib
from xarray import DataArray

matplotlib.use("Agg", force=True)
from matplotlib import pyplot as plt
from numpy import argsort, concatenate, degrees, nan, pi, radians, where

from pvgis.api.position.models import SolarPositionParameter
from pvgis.cli.print.getters import get_value_or_default
from pvgis.constants import DEGREES, RADIANS


def plot_horizon_profile(
    horizon_profile: DataArray,
    angle_output_units: str,
    solar_position_series: dict | None = None,
    save_path: str | None = None,
):
    """
    Plot the horizon profile on a polar axis.

    - Expects azimuth (theta) in radians in the `horizon_profile.azimuth` coordinate.
    - Expects horizon elevations (radial values) in radians in `horizon_profile`.
    - `angle_output_units` controls the radial axis units (degrees or radians).
    """
    # Matplotlib polar plots require theta in radians.
    theta = horizon_profile.azimuth
    # Convert radial values based on requested output units
    radial_values = (
        degrees(horizon_profile) if angle_output_units == DEGREES else horizon_profile
    )

    fig = plt.figure(figsize=(10, 6))
    ax = fig.add_subplot(111, polar=True)

    # Use azimuth conventions: 0° at North, increasing clockwise
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)

    # Show compass labels instead of degree numbers
    ax.set_thetagrids(
        range(0, 360, 45),
        labels=[
            "°N",
            "°NE",
            "°E",
            "°SE",
            "°S",
            "°SW",
            "°W",
            "°NW",
        ],
    )
    # Fix radial axis from 0 to 90 (degrees) or 0 to pi/2 (radians)
    r_max = radians(90) if angle_output_units == RADIANS else 90

    # Invert radial direction: 0 at outer ring, 90 at center
    ax.set_rlim(r_max, 0)
    # Reduce radial tick annotations
    r_ticks = (
        [0.0, radians(30), radians(60), radians(90)]
        if angle_output_units == RADIANS
        else [0, 30, 60, 90]
    )
    ax.set_rticks(r_ticks)
    # Custom radial tick labels: add unit only on the 0 tick
    if angle_output_units == RADIANS:
        r_ticklabels = ["0 radians", "π/6", "π/3", "π/2"]
    else:
        r_ticklabels = ["0°", "30", "60", "90"]
    ax.set_yticklabels(r_ticklabels)

    # Normalize azimuths to [0, 2π), reorder to start at North (0) and increase clockwise
    theta_values = theta.values
    r_values = radial_values.values
    theta_mod = (theta_values + 2 * pi) % (2 * pi)
    order = argsort(theta_mod)
    theta_sorted = theta_mod[order]
    r_sorted = r_values[order]

    # Close the path within [0, 2π]: append the first point again
    theta_closed = concatenate([theta_sorted, [theta_sorted[0]]])
    r_closed = concatenate([r_sorted, [r_sorted[0]]])
    # Improve visibility and ensure grid stays below the line
    ax.set_axisbelow(True)

    ax.set_facecolor((210 / 255, 180 / 255, 140 / 255, 0.10))

    # Lightly shade the area under the horizon line for readability
    ax.fill(
        theta_closed,
        r_closed,
        color="#5ba4e6",
        alpha=0.15,
        zorder=2,
        label="_nolegend_",
    )

    ax.plot(
        theta_closed,
        r_closed,
        color="#5ba4e6",
        linewidth=2.0,
        zorder=3,
        label="Horizon",
    )

    # Overlay sun positions (azimuth vs altitude) from provided series
    if solar_position_series is not None:
        plotted_sun_label = False
        for _, model_result in solar_position_series.items():
            solar_altitude_r = get_value_or_default(
                model_result, SolarPositionParameter.altitude
            )
            # mask negative altitudes
            solar_altitude_r = where(solar_altitude_r >= 0, solar_altitude_r, nan)
            solar_azimuth_r = get_value_or_default(
                model_result, SolarPositionParameter.azimuth
            )
            solar_azimuth_r = (
                radians(solar_azimuth_r)
                if angle_output_units == DEGREES
                else solar_azimuth_r
            )
            theta_sun = (solar_azimuth_r + 2 * pi) % (2 * pi)
            # Match radial units to angle_output_units:
            # - if DEGREES: altitude is provided in degrees (no conversion)
            # - if RADIANS: altitude is provided in radians (no conversion)
            r_sun = solar_altitude_r
            ax.scatter(
                theta_sun,
                r_sun,
                s=16,
                c="#FFB000",
                marker="*",
                edgecolors="none",
                zorder=4,
                label=("Sun" if not plotted_sun_label else "_nolegend_"),
            )
            plotted_sun_label = True
    legend = ax.legend(loc="lower right", frameon=False, scatterpoints=1, markerscale=4)
    # Remove extra whitespace around the figure
    fig.tight_layout(pad=0)
    if save_path is not None:
        plt.savefig(
            save_path,
            bbox_inches="tight",
            bbox_extra_artists=(legend,),
            pad_inches=0,
        )
    return fig
