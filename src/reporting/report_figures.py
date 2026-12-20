"""Static figures embedded in the HTML report and the README."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.core.eustx_config import PlotThemeConfig
from src.core.eustx_contracts import ReportTables

FIGURE_FILES: tuple[str, ...] = ("eustx_eu_recompute.png", "eustx_sa_tc_gap.png", "eustx_latest_rates.png")


def _finish(axis, title: str, theme: PlotThemeConfig) -> None:
    """Shared styling."""
    axis.set_title(title, loc="left", fontweight="bold", color=theme.navy, fontsize=10)
    axis.set_facecolor(theme.surface_bg)
    axis.grid(axis="y", color="#E2E8F0", linewidth=0.8)
    axis.set_axisbelow(True)
    axis.spines[["top", "right"]].set_visible(False)


def plot_eu_recompute(tables: ReportTables, theme: PlotThemeConfig) -> plt.Figure:
    """Rebuilt minus published EU27 rate, seasonally adjusted, month by month."""
    sa = tables.eu_df[tables.eu_df["adjustment"] == "SA"]
    fig, axis = plt.subplots(figsize=(10, 3.8), facecolor=theme.page_bg)
    colors = [theme.rose if n < 27 else theme.teal for n in sa["members_reporting"]]
    axis.bar(sa["period"], sa["rate_gap_pp"], width=25, color=colors)
    for limit in (-0.05, 0.05):
        axis.axhline(limit, color=theme.slate, linestyle=":", linewidth=0.8)
    axis.text(sa["period"].iloc[3], 0.062, "half of the last published decimal", fontsize=8, color=theme.slate)
    axis.set_ylabel("Rebuilt minus published (pp)")
    _finish(axis, "EU27 rate rebuilt from 27 member states (red: a member missing)", theme)
    fig.tight_layout()
    return fig


def plot_sa_tc_gap(tables: ReportTables, theme: PlotThemeConfig) -> plt.Figure:
    """Mean absolute gap between seasonally adjusted and trend-cycle rates per country."""
    gap = tables.gap_df.sort_values("mean_abs_gap_pp")
    fig, axis = plt.subplots(figsize=(7.5, 8), facecolor=theme.page_bg)
    colors = [theme.amber if v == 0 else theme.teal for v in gap["max_abs_gap_pp"]]
    axis.barh(gap["geo"], gap["mean_abs_gap_pp"], color=colors, height=0.65)
    for y, (v, mx) in enumerate(zip(gap["mean_abs_gap_pp"], gap["max_abs_gap_pp"])):
        axis.text(v + 0.004, y, "identical" if mx == 0 else f"max {mx:.1f}", va="center", fontsize=7, color=theme.slate)
    axis.set_xlabel("Mean |SA - trend| (percentage points)")
    axis.tick_params(axis="y", labelsize=8)
    axis.grid(axis="x", color="#E2E8F0", linewidth=0.8)
    _finish(axis, "Seasonally adjusted versus trend-cycle rate", theme)
    fig.tight_layout()
    return fig


def plot_latest_rates(tables: ReportTables, theme: PlotThemeConfig) -> plt.Figure:
    """Latest seasonally adjusted rate per country, with the rate a year earlier."""
    latest = tables.latest_df[tables.latest_df["latest_period"] >= tables.latest_df["latest_period"].max() - pd.DateOffset(months=3)]
    latest = latest.sort_values("latest_rate")
    fig, axis = plt.subplots(figsize=(7.5, 8), facecolor=theme.page_bg)
    for y, (_, row) in enumerate(latest.iterrows()):
        axis.plot([row["rate_year_before"], row["latest_rate"]], [y, y], color="#CBD5E1", linewidth=2)
        axis.scatter(row["latest_rate"], y, color=theme.navy if row["geo"] != "EU27_2020" else theme.rose, s=22, zorder=3)
        axis.scatter(row["rate_year_before"], y, color=theme.slate, s=10, zorder=3)
    axis.set_yticks(range(len(latest)), [f"{g} ({p:%Y-%m})" for g, p in zip(latest["geo"], latest["latest_period"])], fontsize=7)
    axis.set_xlabel("Unemployment rate, seasonally adjusted (%); grey dot = one year earlier")
    axis.grid(axis="x", color="#E2E8F0", linewidth=0.8)
    _finish(axis, "Latest month per country", theme)
    fig.tight_layout()
    return fig


def render_report_figures(tables: ReportTables, out: tuple[Path, PlotThemeConfig]) -> list[Path]:
    """Write the three figures and return their paths."""
    images_dir, theme = out
    images_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for fig, name in zip((plot_eu_recompute(tables, theme), plot_sa_tc_gap(tables, theme), plot_latest_rates(tables, theme)), FIGURE_FILES):
        fig.savefig(images_dir / name, dpi=theme.dpi, bbox_inches="tight")
        plt.close(fig)
        paths.append(images_dir / name)
    return paths
