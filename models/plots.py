"""Static charts for model results, rendered with matplotlib's object API (no pyplot or GUI)."""

from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.ticker import PercentFormatter

# Light-mode chart tokens: one series color plus text and grid inks.
SURFACE = "#ffffff"
SERIES = "#257de0"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e6e6e6"
BASELINE = "#b3b3b3"

DPI = 150
PX = 72 / DPI  # one pixel, in points
ROW_PX = 34  # height of each bar's row
BAR_PX = 20  # bar thickness; the rest of the row is air
RADIUS_PX = 4  # rounding on the bar's value end
WIDTH_IN = 7.5
MARGINS_IN = {"left": 2.1, "right": 0.6, "top": 0.95, "bottom": 0.55}


def _bar_path(width: float, center: float, height: float, rx: float, ry: float) -> MplPath:
    """A horizontal bar from x=0, square at the baseline and rounded at its value end."""
    y0, y1 = center - height / 2, center + height / 2
    rx = min(rx, width)
    verts = [
        (0, y0),
        (width - rx, y0),
        (width, y0),
        (width, y0 + ry),
        (width, y1 - ry),
        (width, y1),
        (width - rx, y1),
        (0, y1),
        (0, y0),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.LINETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.LINETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.LINETO,
        MplPath.CLOSEPOLY,
    ]
    return MplPath(verts, codes)


def plot_feature_importances(
    importances: pd.Series,
    path: Path,
    *,
    title: str = "Feature importance",
    subtitle: str | None = None,
    labels: dict[str, str] | None = None,
    top_n: int | None = None,
    label_top: int = 3,
    as_share: bool = True,
    xlabel: str | None = None,
) -> Path:
    """Save a horizontal bar chart of `importances` (feature name -> importance) as a PNG.

    Bars are sorted largest first. `labels` maps feature names to display names; `top_n` keeps
    only the largest; the `label_top` largest bars get their value printed at the tip, and the
    axis carries the rest. With `as_share` (importances summing to 1) values read as
    percentages; otherwise as plain numbers, e.g. a permutation importance's increase in error.
    Negative values (a feature that helped less than noise) are drawn as zero-length bars.
    """
    importances = importances.sort_values(ascending=False)
    if top_n is not None:
        importances = importances.head(top_n)
    names = [(labels or {}).get(name, name) for name in importances.index]
    n = len(importances)
    value_text = "{:.1%}".format if as_share else "{:.4f}".format

    plot_h_in = n * ROW_PX / DPI
    bottom_in = MARGINS_IN["bottom"] + (0.25 if xlabel else 0)
    fig_h_in = plot_h_in + MARGINS_IN["top"] + bottom_in
    fig = Figure(figsize=(WIDTH_IN, fig_h_in), dpi=DPI, facecolor=SURFACE)
    ax = fig.add_axes(
        (
            MARGINS_IN["left"] / WIDTH_IN,
            bottom_in / fig_h_in,
            (WIDTH_IN - MARGINS_IN["left"] - MARGINS_IN["right"]) / WIDTH_IN,
            plot_h_in / fig_h_in,
        )
    )
    ax.set_facecolor(SURFACE)

    x_max = max(float(importances.max()), 1e-9) * 1.12  # headroom for the tip labels
    ax.set_xlim(0, x_max)
    ax.set_ylim(n - 0.5, -0.5)  # largest on top

    # Pixel sizes in data units, from the fixed axes size.
    plot_w_px = (WIDTH_IN - MARGINS_IN["left"] - MARGINS_IN["right"]) * DPI
    x_per_px = x_max / plot_w_px
    y_per_px = 1 / ROW_PX
    for i, value in enumerate(importances):
        width = max(value, 0.0)
        bar = _bar_path(width, i, BAR_PX * y_per_px, RADIUS_PX * x_per_px, RADIUS_PX * y_per_px)
        ax.add_patch(PathPatch(bar, facecolor=SERIES, edgecolor="none", zorder=2))
        if i < label_top and value > 0:
            ax.annotate(
                value_text(value),
                (value, i),
                xytext=(6, 0),
                textcoords="offset points",
                va="center",
                fontsize=9,
                color=TEXT_PRIMARY,
            )

    ax.set_yticks(range(n), names, fontsize=9.5, color=TEXT_PRIMARY)
    if as_share:
        ax.xaxis.set_major_formatter(PercentFormatter(xmax=1, decimals=0))
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=8.5, color=TEXT_SECONDARY, labelpad=8)
    ax.tick_params(axis="x", labelsize=8.5, colors=TEXT_SECONDARY, length=0, pad=6)
    ax.tick_params(axis="y", length=0, pad=8)
    ax.grid(axis="x", color=GRID, linewidth=PX, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color(BASELINE)
    ax.spines["left"].set_linewidth(PX)
    ax.spines["left"].set_zorder(3)

    left = 0.25 / WIDTH_IN
    fig.text(left, 1 - 0.3 / fig_h_in, title, fontsize=13, weight="bold", color=TEXT_PRIMARY)
    if subtitle:
        fig.text(left, 1 - 0.58 / fig_h_in, subtitle, fontsize=9, color=TEXT_SECONDARY)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor=SURFACE)
    return path
