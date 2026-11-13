from pandas import Timestamp
# import seaborn as sns
import calendar
from typing import Callable, Dict

import matplotlib.pyplot as plt
from xarray import Dataset, DataArray
import numpy as np
import pandas as pd

from pvgis.algorithms.tmy.models import (
    EmpiricalCumulativeDistributionFunction,
    FinkelsteinSchaferStatisticModel,
    TMYStatisticModel,
)
from pvgis.core.hashing import generate_hash

MONTH_LABEL_FONTSIZE = 7

def plot_data_distribution(distribution, variable):
    plt.figure(figsize=(10, 6))
    plt.hist(distribution, bins=100, alpha=0.75)
    plt.title(f'Distribution of {variable}')
    plt.xlabel('Value')
    plt.ylabel('Frequency')
    plt.show()


def plot_yearly_monthly_ecdfs(
    yearly_monthly_cdfs,
    plot_path="yearly_monthly_ecdfs.png",
    *,
    title: str = "",
):
    """Plot and save ECDFs for each month in a 3x4 grid."""
    fig, axes = plt.subplots(
        nrows=3,
        ncols=4,
        figsize=(20, 15),
        layout="constrained",
    )
    axes = axes.flatten()
    mappable = None
    month_count = len(yearly_monthly_cdfs.month.values)

    for idx, month in enumerate(yearly_monthly_cdfs.month.values):
        ax = axes[idx]
        # One shared colorbar — per-panel colorbars overlap neighbours.
        artist = yearly_monthly_cdfs.sel(month=month).plot(
            ax=ax, add_colorbar=False, add_labels=False
        )
        if mappable is None:
            mappable = artist
        ax.set_title(f"Month {int(month)}", fontsize=10)
        row, col = divmod(idx, 4)
        ax.set_xlabel("Value" if row == 2 else "")
        ax.set_ylabel("Year" if col == 0 else "")
        if col != 0:
            ax.tick_params(axis="y", labelleft=False)
        ax.tick_params(axis="both", labelsize=8)

    for idx in range(month_count, len(axes)):
        axes[idx].set_visible(False)

    if mappable is not None:
        fig.colorbar(mappable, ax=list(axes[:month_count]), shrink=0.85, label="ECDF")
    if title:
        fig.suptitle(title)
    plt.savefig(plot_path, bbox_inches="tight")
    plt.close(fig)


# def plot_yearly_monthly_ecdfs_with_seaborn(
#     yearly_monthly_cdfs, plot_path="yearly_monthly_ecdfs.png"
# ):
#     """Plot and save ECDFs for each month using Seaborn's FacetGrid."""
#     # Convert Xarray DataArray to a Pandas DataFrame
#     df = yearly_monthly_cdfs.to_dataframe(name="ECDF").reset_index()
#     g = sns.FacetGrid(
#         df, col="month", col_wrap=4, sharex=True, sharey=True, height=3, aspect=1.5
#     )
#     g.map_dataframe(sns.lineplot, x="data", y="ECDF")
#     g.set_titles("Month {col_name}")
#     g.set_axis_labels("Value", "ECDF")
#     g.add_legend()
#     g.fig.tight_layout(w_pad=1)
#     plt.savefig(plot_path)
#     plt.close(g.fig)


def plot_long_term_monthly_ecdfs(
    long_term_ecdf,
    plot_path="long_term_monthly_ecdfs.png",
    *,
    title: str = "",
):
    """Plot and save ECDFs for each month."""
    fig, ax = plt.subplots(figsize=(10, 6))
    long_term_ecdf.plot(ax=ax)
    ax.set_title(title or "Long-term Monthly Empirical Cumulative Distribution Function")
    ax.set_xlabel("Value")
    ax.set_ylabel("Month")
    fig.tight_layout()
    plt.savefig(plot_path)
    plt.close(fig)


def plot_daily_statistics(
    daily_statistics: Dataset | DataArray,
    plot_path: str = "daily_statistics.png",
    *,
    title: str = "",
    y_label: str = "",
    x_label: str = "",
) -> None:
    """Plot daily mean values, with min/max bands when available."""
    if isinstance(daily_statistics, DataArray):
        dataset = daily_statistics.to_dataset(name="mean")
    else:
        dataset = daily_statistics

    if "mean" not in dataset:
        raise ValueError("Daily statistics dataset must include a 'mean' variable.")

    x_coord = "time" if "time" in dataset.coords else "day"
    x_values = dataset.coords[x_coord].values
    mean_values = dataset["mean"].values
    resolved_x_label = x_label or ("Date" if x_coord == "time" else "Day")
    resolved_y_label = y_label or "Daily mean"
    resolved_title = title or "Daily statistics"

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(x_values, mean_values, label="mean", color="tab:blue", linewidth=0.8)

    if "min" in dataset and "max" in dataset:
        ax.fill_between(
            x_values,
            dataset["min"].values,
            dataset["max"].values,
            alpha=0.2,
            color="tab:blue",
            label="min–max",
        )

    ax.set_title(resolved_title)
    ax.set_xlabel(resolved_x_label)
    ax.set_ylabel(resolved_y_label)
    if "min" in dataset and "max" in dataset:
        ax.legend(frameon=False)
    if x_coord == "time":
        fig.autofmt_xdate()
    fig.tight_layout()
    plt.savefig(plot_path, bbox_inches="tight")
    plt.close(fig)


def _format_fs_year_labels(years) -> list[str]:
    return [str(int(round(float(year)))) for year in years]


def _format_fs_month_labels(months) -> list[str]:
    return [
        pd.to_datetime(f"{int(round(float(month)))}", format="%m").strftime("%b")
        for month in months
    ]


def _configure_fs_heatmap_axes(ax, statistic: DataArray) -> None:
    years = statistic.year.values
    months = statistic.month.values
    ax.set_xticks(np.arange(len(months)))
    ax.set_yticks(np.arange(len(years)))
    ax.set_xticklabels(_format_fs_month_labels(months))
    ax.set_yticklabels(_format_fs_year_labels(years))
    ax.set_xlabel("Month")
    ax.set_ylabel("Year")


def plot_finkelstein_schafer_statistic(
    finkelstein_schafer_statistic,
    plot_path="finkelstein_schafer_statistic.png",
    *,
    title: str = "",
    colorbar_label: str = "Finkelstein-Schafer statistic",
):
    """Plot and save the Finkelstein-Schafer statistic heatmap."""
    fig, ax = plt.subplots(figsize=(10, 6))
    if finkelstein_schafer_statistic.ndim >= 2:
        values = np.asarray(finkelstein_schafer_statistic.values, dtype=float)
        mappable = ax.imshow(values, aspect="auto", origin="lower")
        _configure_fs_heatmap_axes(ax, finkelstein_schafer_statistic)
        colorbar = fig.colorbar(mappable, ax=ax, orientation="vertical")
        colorbar.set_label(colorbar_label)
    else:
        finkelstein_schafer_statistic.plot(ax=ax)
    ax.set_title(title or "Finkelstein-Schafer statistic")
    fig.tight_layout()
    plt.savefig(plot_path)
    plt.close(fig)


def plot_ranked_finkelstein_schafer_statistic(
    ranked_finkelstein_schafer_statistic,
    weighting_scheme: str,
    plot_path="ranked_finkelstein_schafer_statistic.png",
    to_file=True,
    *,
    title: str = "",
    colorbar_label: str = "Rank",
):
    fig, ax = plt.subplots(figsize=(12, 8))

    # Create heatmap (month names stay on the x-axis only — tile text cluttered.)
    c = ax.imshow(ranked_finkelstein_schafer_statistic, aspect='auto', origin='lower')

    _configure_fs_heatmap_axes(ax, ranked_finkelstein_schafer_statistic)

    resolved_title = title or f"Monthly ranking of FS scores ({weighting_scheme})"
    ax.set_title(resolved_title)
    colorbar = fig.colorbar(c, ax=ax, orientation='vertical')
    colorbar.set_label(colorbar_label)

    if to_file:
        plt.savefig(plot_path)
        plt.close(fig)
        return None  # Explicitly return None when saving to a file
    else:
        return fig  # Return the figure object when saving is not required



def _source_year_for_month(
    month: int,
    typical_months: DataArray,
    finkelstein_schafer_statistic: DataArray,
) -> int:
    year_index = int(typical_months.sel(month=month).values)
    return int(finkelstein_schafer_statistic.isel(year=year_index).year.values)


def _tmy_month_annotation_text(month: int, source_year: int) -> str:
    """Full month name and source year, e.g. ``January\\n2015``."""
    return f"{calendar.month_name[int(month)]}\n{int(source_year)}"


def _typical_month_at_source_time(
    *,
    month: int,
    source_year: int,
    tmy_data: DataArray,
    input_series: DataArray | None,
    uses_reference_year: bool,
) -> DataArray:
    if uses_reference_year:
        tmy_month = tmy_data.where(tmy_data.tmy_month == month, drop=True)
        if input_series is None:
            return tmy_month
        source_month = input_series.sel(time=f"{source_year}-{month:02d}")
        if source_month.sizes.get("time", 0) == tmy_month.sizes.get("time", 0):
            return tmy_month.assign_coords(time=source_month.time)
        return source_month
    return tmy_data.dropna(dim="time", how="all").sel(year=source_year, month=month)


def plot_tmy(
    tmy_series: Dataset | DataArray,
    variable: str,
    finkelstein_schafer_statistic: DataArray,
    typical_months: DataArray,
    input_series: DataArray | None,
    input_series_label: str = "Input time series",
    weighting_scheme: str = "",
    limit_x_axis_to_tmy_extent: bool = False,
    show_input_series: bool = True,
    show_legend: bool = False,
    title: str = "",
    y_label: str = "",
    data_source: str = '',
    fingerprint: bool = False,
    width: int = 16,
    height: int = 7,
    plot_path="typical_meteorological_year.png",
    to_file=True,
):
    """
    Plot the input time series in grey with typical months highlighted in colour.

    Typical months are drawn at their source calendar dates on the input series
    (e.g. May 2014, January 2015). The assembled TMY series uses those same
    source years on its time coordinate, ordered January–December.
    """
    fig, ax = plt.subplots(figsize=(width, height))
    if isinstance(tmy_series, DataArray):
        tmy_data = tmy_series
    else:
        tmy_data = tmy_series[variable]

    uses_reference_year = "tmy_month" in tmy_data.coords

    if input_series is not None and input_series.name:
        input_series_label = getattr(input_series, "name", input_series_label)

    if show_input_series and input_series is not None:
        comparison_series = input_series
        if limit_x_axis_to_tmy_extent and not uses_reference_year:
            start_time_in_tmy = Timestamp(tmy_data.time.min().values)
            end_time_in_tmy = Timestamp(tmy_data.time.max().values)
            comparison_series = input_series.sel(
                time=slice(start_time_in_tmy, end_time_in_tmy)
            )
            input_series_label += (
                f" (actual extent : {start_time_in_tmy} - {end_time_in_tmy})"
            )

        comparison_series.plot(  # type: ignore
            color="lightgray",
            linewidth=1,
            ax=ax,
            label=input_series_label if show_legend else None,
            zorder=1,
        )

    month_colors = [
        "#74C2E1",  # January - Icy blue for winter
        "#85A6D9",  # February - Frosty blue hinting at winter's end
        "#9AE4B0",  # March - Fresh green for early spring
        "#A9E4A2",  # April - Light green for blooming spring
        "#F4E956",  # May - Bright yellow for late spring
        "#F2BE4A",  # June - Warm orange for early summer
        "#F58A4E",  # July - Hot red-orange for midsummer heat
        "#F5A65A",  # August - Deep orange for the height of summer
        "#D48443",  # September - Earthy brown-orange for early autumn
        "#B86F32",  # October - Deep brown hinting at autumn leaves
        "#92672C",  # November - Dark brown for late autumn
        "#7894B1",  # December - Cool blue for winter
    ]

    months_to_plot = (
        sorted(int(month) for month in np.unique(tmy_data.tmy_month.values))
        if uses_reference_year
        else list(getattr(tmy_data, "month", tmy_data.coords.get("month", [])).values)
    )

    for month in months_to_plot:
        color = month_colors[month - 1]
        source_year = _source_year_for_month(
            month, typical_months, finkelstein_schafer_statistic
        )
        tmy_month = _typical_month_at_source_time(
            month=month,
            source_year=source_year,
            tmy_data=tmy_data,
            input_series=input_series,
            uses_reference_year=uses_reference_year,
        )

        tmy_month.plot.line(
            ax=ax,
            marker="o",
            markersize=2,
            linewidth=1.5,
            color=color,
            label=(
                f"{calendar.month_name[month]} ({source_year})"
                if show_legend
                else None
            ),
            zorder=2,
        )

        midpoint_time = tmy_month.isel(time=tmy_month.time.size // 2).time.values
        average = float(tmy_month.mean().values.item())
        ax.annotate(
            _tmy_month_annotation_text(month, source_year),
            xy=(midpoint_time, average),
            xytext=(midpoint_time, average + 1),
            ha="center",
            fontsize=MONTH_LABEL_FONTSIZE,
            color="0.2",
            zorder=3,
        )

    if limit_x_axis_to_tmy_extent:
        selected_months = [
            _typical_month_at_source_time(
                month=month,
                source_year=_source_year_for_month(
                    month, typical_months, finkelstein_schafer_statistic
                ),
                tmy_data=tmy_data,
                input_series=input_series,
                uses_reference_year=uses_reference_year,
            )
            for month in months_to_plot
        ]
        axis_start = min(month.time.min().values for month in selected_months)
        axis_end = max(month.time.max().values for month in selected_months)
        ax.set_xlim(pd.Timestamp(axis_start), pd.Timestamp(axis_end))
    ax.grid(True, which="both", linestyle="--", linewidth=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("")
    ax.set_ylabel(y_label)
    if show_legend:
        ax.legend(frameon=False)

    main_title = title if title else "Typical Meteorological Year"
    plt.suptitle(main_title, fontsize=14, color="darkgray", ha="center")
    if weighting_scheme:
        plt.title(f"{weighting_scheme}", fontsize=12, color="gray")

    # Identity
    plt.subplots_adjust(bottom=0.18)
    identity_text = f"© PVGIS" f"  ·  Joint Research Centre, European Commission"
    if data_source:
        identity_text += f"  ·  Data source : {data_source}"
    if fingerprint:
        data_array_hash = generate_hash(tmy_data)
        identity_text += f"  ·  Fingerprint : {data_array_hash}"
    fig.text(
        0.5,
        0.02,
        identity_text,
        fontsize=12,
        color="gray",
        ha="center",
        alpha=0.5,
    )

    if to_file:
        plt.savefig(plot_path, bbox_inches="tight")
        plt.close(fig)
    else:
        return fig


PLOT_FUNCTIONS: Dict[TMYStatisticModel, Callable] = {
    TMYStatisticModel.tmy: plot_tmy,
    FinkelsteinSchaferStatisticModel.ranked: plot_ranked_finkelstein_schafer_statistic,
    FinkelsteinSchaferStatisticModel.weighted: plot_finkelstein_schafer_statistic,
    FinkelsteinSchaferStatisticModel.finkelsteinschafer: plot_finkelstein_schafer_statistic,
    FinkelsteinSchaferStatisticModel.daily_statistics: plot_daily_statistics,
    EmpiricalCumulativeDistributionFunction.long_term_ecdf: plot_long_term_monthly_ecdfs,
    EmpiricalCumulativeDistributionFunction.yearly_ecdf: plot_yearly_monthly_ecdfs,
}

TMY_PLOT_DEFAULT_FILENAMES: Dict[TMYStatisticModel, str] = {
    TMYStatisticModel.tmy: "typical_meteorological_year.png",
    FinkelsteinSchaferStatisticModel.ranked: "ranked_finkelstein_schafer_statistic.png",
    FinkelsteinSchaferStatisticModel.weighted: "finkelstein_schafer_statistic_weighted.png",
    FinkelsteinSchaferStatisticModel.finkelsteinschafer: "finkelstein_schafer_statistic.png",
    FinkelsteinSchaferStatisticModel.daily_statistics: "daily_statistics.png",
    EmpiricalCumulativeDistributionFunction.long_term_ecdf: "long_term_monthly_ecdfs.png",
    EmpiricalCumulativeDistributionFunction.yearly_ecdf: "yearly_monthly_ecdfs.png",
}


def resolve_tmy_plot_function(statistic: TMYStatisticModel) -> Callable:
    """Look up a plot function for a combined TMYStatisticModel member."""
    plot_function = PLOT_FUNCTIONS.get(statistic)
    if plot_function is None:
        plot_function = PLOT_FUNCTIONS.get(statistic.value)
    if plot_function is None:
        raise ValueError(f"Plot function for statistic {statistic} not found.")
    return plot_function


def resolve_tmy_plot_default_filename(statistic: TMYStatisticModel) -> str:
    filename = TMY_PLOT_DEFAULT_FILENAMES.get(statistic)
    if filename is None:
        filename = TMY_PLOT_DEFAULT_FILENAMES.get(statistic.value)
    if filename is None:
        raise ValueError(f"Default plot filename for statistic {statistic} not found.")
    return filename
