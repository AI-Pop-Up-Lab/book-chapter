"""Shared family colours, model key and parameter-count axes."""

import numpy as np
from matplotlib.ticker import NullLocator

from chapter_style import INK, TEAL, GRID, RULE, SLATE, SMALL, BOLD, TICK

COLOURS = {"Mistral": TEAL, "GPT": "#a34520", "Grok": "#4854a1", "Kimi": "#8a3976"}


def model_key(fig, sizes, top, *, colours=COLOURS):
    """List each family in plotting order. Separate tied points in print space."""
    models = sizes.drop_duplicates("model").copy()
    models["family"] = models.label.str.split(r"[ -]").str[0]
    models = models.sort_values(["total_b", "label"])
    ties = models.groupby("total_b")
    models["offset"] = (ties.cumcount() - (ties.model.transform("size") - 1) / 2) * 10
    for i, (name, colour) in enumerate(colours.items()):
        group = models[models.family == name]
        if group.empty:
            continue
        x = .085 + .237 * i
        fig.text(x, top, name, color=colour, fontproperties=BOLD)
        for j, row in enumerate(group.itertuples(), 1):
            label = row.label[len(name):].lstrip(" -")
            estimate = "*" if row.status == "estimated" else ""
            fig.text(x, top - j * 11 / (72 * fig.get_figheight()),
                     f"{label}   {row.total_b:g}B{estimate}", color=colour, fontproperties=SMALL)
    note = "* Estimated parameter count"
    if models.offset.any():
        note += "     ·     Equal sizes are offset slightly in the order listed."
    fig.text(.085, .018, note, color=SLATE, fontproperties=SMALL)
    return models


def draw_families(ax, rows, value, *, log=False, colours=COLOURS):
    """Connect observations within each family, keeping the original estimates."""
    if log:
        ax.set_xscale("log")
        ax.set_xlim(16, 4400)
        ticks = [25, 100, 500, 1000, 3000]
        ax.set_xticks(ticks, [str(t) for t in ticks])
        ax.xaxis.set_minor_locator(NullLocator())
    else:
        ax.set_xlim(-50, 3250)
        ax.set_xticks(range(0, 3200, 500))
    ax.set_axisbelow(True)
    ax.grid(color=GRID, linewidth=.4)
    for side in ("left", "bottom"):
        ax.spines[side].set(color=RULE, linewidth=.62)
    for side in ("right", "top"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0, pad=4, colors=SLATE)
    # Convert the visual offsets back through the log or linear x transform.
    for family, group in rows.sort_values(["total_b", "label"]).groupby("family"):
        colour = colours[family]
        xy = ax.transData.transform(np.column_stack([group.total_b, np.zeros(len(group))]))
        xy[:, 0] += group.offset * ax.figure.dpi / 72
        x = ax.transData.inverted().transform(xy)[:, 0]
        if "alpha_past" in group:
            ax.plot(x, group.alpha_past, "_", color=INK, ms=7, mew=1.3, zorder=4)
        y = group[value].to_numpy()
        ax.plot(x, y, color=colour, lw=1.35, zorder=2)
        ax.errorbar(x, y, yerr=[y - group.ci_low, group.ci_high - y], fmt="none",
                    color=colour, elinewidth=.85, capsize=2, alpha=.8, zorder=1)
        ax.scatter(x, y, s=24, edgecolors=colour, linewidths=1.25, zorder=3,
                   facecolors=np.where(group.status == "estimated", "white", colour))
    for tick in ax.get_xticklabels() + ax.get_yticklabels():
        tick.set_fontproperties(TICK)
