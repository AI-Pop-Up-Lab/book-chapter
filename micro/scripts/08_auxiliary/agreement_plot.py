"""Paired dot and interval plots for the two survey items in section 2.1.1."""

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import numpy as np

from chapter_style import TEAL, SLATE, INK, RULE, GRID, BOLD, SANS, SMALL, TICK


def agreement_plot(data, labels, destination, *, model_order, baseline=None, change=False):
    """Use a common horizontal scale for both panels, with a row per model."""
    items = [("vote_likelihood", "Turnout likelihood", "interval"),
             ("vote_today_party", "Party choice", "nominal")]
    models = list(model_order)
    if len(models) != data.model.nunique() or set(models) != set(data.model):
        raise ValueError("Expected one rank for every model.")
    column = "post_minus_pre" if change else "alpha"
    # Both survey rounds use the same order within every model row.
    series = [("pre", "Pre-interview", -.16, SLATE, "o", "white"),
              ("post", "Post-interview", .16, TEAL, "s", TEAL)]
    if change:
        series = [(None, "Post-interview − pre-interview", 0, TEAL, "D", TEAL)]

    # Include zero and the full interval even when a lower bound is negative.
    limits = data[[column, "ci_low", "ci_high"]].to_numpy(dtype=float)
    if not change:
        extra = baseline[["alpha", "ci_low", "ci_high"]].to_numpy(dtype=float)
        limits = np.vstack([limits, extra])
    finite = limits[np.isfinite(limits)]
    if not finite.size:
        raise ValueError("No defined agreement estimates to plot.")
    lo, hi = min(0, finite.min()), max(0, finite.max())
    pad = max(.05, (hi - lo) * .06)
    ticks = MaxNLocator(6, steps=[1, 2, 2.5, 5, 10]).tick_values(lo - pad, hi + pad)

    # Work in PDF points so adding models increases the height, not the width.
    row_height = 30 if change else 26
    margins = 73 if change else 91
    height = len(models) * row_height + margins
    fig = plt.figure(figsize=(468 / 72, height / 72))
    for panel, (item, question, scale) in enumerate(items):
        ax = fig.add_axes([(85 + 192 * panel) / 468, 36 / height,
                           137 / 468, (height - margins) / height])
        ax.set_xticks(ticks)
        ax.set_xlim(lo - pad, hi + pad)
        ax.set_ylim(len(models) - .5, -.5)
        ax.set_yticks([])
        ax.tick_params(length=0, pad=4, colors=SLATE)
        for label in ax.get_xticklabels():
            label.set_fontproperties(TICK)
        for side in ("left", "right", "top"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set(color=RULE, linewidth=.6)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRID, linewidth=.4)
        ax.axvline(0, color=RULE, lw=.9, linestyle=(0, (3, 2)))
        if not change:
            past = baseline.loc[baseline.item == item].iloc[0]
            if np.isfinite(past.ci_low) and np.isfinite(past.ci_high):
                ax.axvspan(past.ci_low, past.ci_high, color=RULE, alpha=.24, lw=0, zorder=0)
            if np.isfinite(past.alpha):
                ax.axvline(past.alpha, color=INK, lw=1.15, linestyle=":", zorder=1.6)
                # Keep the annotation inside the panel even for extreme benchmarks.
                frac = (past.alpha - (lo - pad)) / (hi - lo + 2 * pad)
                x = np.clip(frac, .20, .84)
                ax.annotate(f"Past vote  {past.alpha:.3f}", (x, 1), xycoords="axes fraction",
                            xytext=(0, 15), textcoords="offset points", ha="center",
                            fontproperties=BOLD, color=INK)
                if np.isfinite(past.ci_low) and np.isfinite(past.ci_high):
                    ax.annotate(f"[{past.ci_low:.3f}, {past.ci_high:.3f}]", (x, 1),
                                xycoords="axes fraction", xytext=(0, 4),
                                textcoords="offset points", ha="center",
                                fontproperties=TICK, color=SLATE)
        symbol = r"$\Delta\alpha$" if change else r"$\alpha$"
        ax.set_xlabel(f"{question} ({scale} {symbol})", fontproperties=SANS, color=INK)
        # Position the numeric columns outside the plot, aligned with the dots.
        trans = ax.get_yaxis_transform()
        for x, header in [(1.115, symbol), (1.30, "n")]:
            ax.text(x, -.5, header, transform=trans, va="bottom", ha="center",
                    fontproperties=BOLD, color=TEAL)
        for i, model in enumerate(models):
            if panel == 0:
                ax.text(-.06, i, labels.get(model, model), transform=trans, ha="right",
                        va="center", fontproperties=SMALL, color=INK)
            if i:
                ax.axhline(i - .5, xmax=1.33, color=GRID, lw=.5, clip_on=False)
            rows = data[(data.model == model) & (data.item == item)]
            for stage, _, offset, colour, marker, fill in series:
                row = rows.iloc[0] if change else rows.loc[rows.stage == stage].iloc[0]
                value = row[column]
                y = i + offset
                if np.isfinite(row.ci_low) and np.isfinite(row.ci_high):
                    ax.hlines(y, row.ci_low, row.ci_high, color=colour, linewidth=1)
                    ax.vlines([row.ci_low, row.ci_high], y - .055, y + .055,
                              color=colour, linewidth=.8)
                if np.isfinite(value):
                    ax.plot(value, y, marker=marker, markersize=4.5, color=colour,
                            markerfacecolor=fill, markeredgewidth=1)
                number = f"{value:.3f}".replace("-", "−") if np.isfinite(value) else "—"
                for x, text in [(1.115, number), (1.30, str(row.n_pairs))]:
                    ax.text(x, y, text, transform=trans, ha="center", va="center",
                            fontproperties=TICK, color=colour)

    handles = [Line2D([], [], marker=marker, color=colour, markerfacecolor=fill,
                      markersize=4.5, linewidth=1, label=label)
               for _, label, _, colour, marker, fill in series]
    if not change:
        handles.extend([
            Line2D([], [], color=INK, lw=1.15, linestyle=":", label="Past vote (2025)"),
            Patch(facecolor=RULE, alpha=.24, label="Past vote 95% CI"),
        ])
    handles.append(ax.errorbar([], [], xerr=[], fmt="none", ecolor=INK, capsize=2,
                               label="95% paired bootstrap CI" if change else "95% bootstrap CI"))
    fig.legend(handles=handles, loc="upper center", ncol=len(handles), prop=SMALL,
               frameon=False, columnspacing=1.1, handletextpad=.45, bbox_to_anchor=(.5, 1 - 4 / height))
    for fmt in ("pdf", "png"):
        fig.savefig(destination.with_suffix("." + fmt), dpi=300, facecolor="white")
    plt.show()
    plt.close(fig)


def agreement_by_size(results, baseline, sizes, destination):
    """Separate rounds so each line connects only one family and survey stage."""
    from size_plot import model_key, draw_families

    fig, axes = plt.subplots(2, 2, figsize=(468 / 72, 462 / 72), sharey="row")
    fig.subplots_adjust(left=.095, right=.97, bottom=.28, top=.88, wspace=.12, hspace=.23)
    models = model_key(fig, sizes[sizes.model.isin(results.model)], .155)
    data = results.merge(models, on="model", how="left", validate="many_to_one")
    if data.total_b.isna().any() or (data.total_b <= 0).any():
        raise ValueError("Check parameter counts in model_sizes.csv.")
    panels = [("vote_likelihood", r"Turnout likelihood (interval $\alpha$)"),
              ("vote_today_party", r"Party choice (nominal $\alpha$)")]
    for i, (item, ylabel) in enumerate(panels):
        axes[i, 0].set_ylabel(ylabel, fontproperties=SANS, color=INK)
        past = baseline.loc[baseline.item == item].iloc[0]
        item_rows = data[data.item == item]
        low = min(item_rows.ci_low.min(), past.ci_low)
        high = max(item_rows.ci_high.max(), past.ci_high)
        padding = max(.01, .07 * (high - low))
        axes[i, 0].set_ylim(low - padding, high + padding)
        axes[i, 0].yaxis.set_major_locator(MaxNLocator(6, steps=[1, 2, 2.5, 5, 10]))
        for j, stage in enumerate(["pre", "post"]):
            ax = axes[i, j]
            if i == 0:
                ax.set_title(stage.capitalize() + "-interview", fontproperties=BOLD)
            ax.axhspan(past.ci_low, past.ci_high, color=RULE, alpha=.18, lw=0, zorder=0)
            ax.axhline(past.alpha, color=INK, linewidth=.85, linestyle=(0, (4, 3)))
            rows = data[(data.item == item) & (data.stage == stage)]
            draw_families(ax, rows, "alpha", log=True)
    fig.text(.53, .205, "Total parameters (billions, log scale)", ha="center",
             fontproperties=SANS, color=INK)
    handles = [
        axes[0, 0].errorbar([], [], yerr=[], fmt="none", ecolor=SLATE, capsize=2,
                            label="95% bootstrap CI"),
        Line2D([], [], color=INK, linewidth=.85, linestyle="--", label="Past vote"),
        Patch(facecolor=RULE, alpha=.18, label="Past vote 95% CI"),
        Line2D([], [], marker="o", color=INK, markerfacecolor="white", linestyle="none",
               label="Estimated size"),
    ]
    fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False, prop=SMALL)
    for fmt in ("pdf", "png"):
        fig.savefig(destination.with_suffix("." + fmt), dpi=300, facecolor="white")
    plt.show()
    plt.close(fig)
