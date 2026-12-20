"""Paired dot and interval plots for the two survey items in section 2.1.1."""

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
import numpy as np

from chapter_style import TEAL, SLATE, INK, RULE, GRID, BOLD, SANS, SMALL, TICK


def agreement_plot(data, labels, destination, *, baseline=None, change=False):
    """Use a common horizontal scale for both panels, with a row per model."""
    items = [("vote_likelihood", "Turnout likelihood", "interval"),
             ("vote_today_party", "Party choice", "nominal")]
    models = data.model.unique()
    if not change:
        models = ["Past vote", *models]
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
    row_height = 30 if change else 39
    height = len(models) * row_height + 73
    fig = plt.figure(figsize=(468 / 72, height / 72))
    for panel, (item, question, scale) in enumerate(items):
        ax = fig.add_axes([(85 + 192 * panel) / 468, 36 / height,
                           137 / 468, (height - 73) / height])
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
        symbol = r"$\Delta\alpha$" if change else r"$\alpha$"
        ax.set_xlabel(f"{question} ({scale} {symbol})", fontproperties=SANS, color=INK)
        # Position the numeric columns outside the plot, aligned with the dots.
        trans = ax.get_yaxis_transform()
        for x, header in [(1.13, symbol), (1.275, "n")]:
            ax.text(x, -.5, header, transform=trans, va="bottom", ha="center",
                    fontproperties=BOLD, color=TEAL)
        for i, model in enumerate(models):
            if panel == 0:
                ax.text(-.06, i, labels.get(model, model), transform=trans, ha="right",
                        va="center", fontproperties=SMALL, color=INK)
            if i:
                ax.axhline(i - .5, xmax=1.33, color=GRID, lw=.5, clip_on=False)
            rows = data[(data.model == model) & (data.item == item)]
            is_reference = model == "Past vote"
            markers = [(None, "Past vote", 0, INK, "D", INK)] if is_reference else series
            for stage, _, offset, colour, marker, fill in markers:
                if is_reference:
                    row = baseline.loc[baseline.item == item].iloc[0]
                    value = row.alpha
                else:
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
                for x, text in [(1.13, number), (1.275, str(row.n_pairs))]:
                    ax.text(x, y, text, transform=trans, ha="center", va="center",
                            fontproperties=TICK, color=colour)

    handles = [Line2D([], [], marker=marker, color=colour, markerfacecolor=fill,
                      markersize=4.5, linewidth=1, label=label)
               for _, label, _, colour, marker, fill in series]
    if not change:
        handles.insert(0, Line2D([], [], marker="D", color=INK, markersize=4.5,
                                 linewidth=1, label="Past vote (2025)"))
    handles.append(ax.errorbar([], [], xerr=[], fmt="none", ecolor=INK, capsize=2,
                               label="95% paired bootstrap CI" if change else "95% bootstrap CI"))
    fig.legend(handles=handles, loc="upper center", ncol=len(handles), prop=SMALL,
               frameon=False, bbox_to_anchor=(.5, 1 - 4 / height))
    for fmt in ("pdf", "png"):
        fig.savefig(destination.with_suffix("." + fmt), dpi=300, facecolor="white")
    plt.show()
    plt.close(fig)


def agreement_by_size(results, baseline, sizes, destination):
    """Plot round-specific alpha against total parameters on a shared log scale."""
    from matplotlib.transforms import ScaledTranslation
    from matplotlib.ticker import NullLocator
    from matplotlib.patches import Patch

    data = results.merge(sizes[["model", "label", "total_b", "status"]],
                         on="model", how="left", validate="many_to_one")
    if data.total_b.isna().any() or (data.total_b <= 0).any():
        raise ValueError("Check parameter counts in model_sizes.csv.")
    models = data.drop_duplicates("model").sort_values("total_b")
    panels = [("vote_likelihood", r"Turnout likelihood (interval $\alpha$)"),
              ("vote_today_party", r"Party choice (nominal $\alpha$)")]
    rounds = [("pre", "Pre-interview", -4, SLATE, "o", "white"),
              ("post", "Post-interview", 4, TEAL, "s", TEAL)]

    fig, axes = plt.subplots(1, 2, figsize=(468 / 72, 238 / 72), sharey=True)
    fig.subplots_adjust(left=.09, right=.985, bottom=.225, top=.855, wspace=.23)
    # Centre the two symbols on the actual model size. The offset is in print
    # points so that the whiskers remain distinct at every parameter count.
    log_sizes = np.log10(models.total_b)
    padding = max(.16, .21 * np.ptp(log_sizes.to_numpy()))
    ticks = [f"{r.label}\n{r.total_b:g}B{' (est.)' if r.status == 'estimated' else ''}"
             for r in models.itertuples()]
    for ax, (item, ylabel) in zip(axes, panels):
        ax.set_xscale("log")
        ax.set_xlim(10 ** (log_sizes.min() - padding), 10 ** (log_sizes.max() + padding))
        ax.set_xticks(models.total_b, ticks, fontproperties=SMALL)
        ax.xaxis.set_minor_locator(NullLocator())
        ax.set_ylabel(ylabel, fontproperties=SANS, color=INK)
        ax.tick_params(length=0, pad=5, colors=SLATE)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=GRID, linewidth=.4)
        ax.axhline(0, color=RULE, linewidth=.65)
        for side in ("left", "bottom"):
            ax.spines[side].set(color=RULE, linewidth=.62)
        for side in ("right", "top"):
            ax.spines[side].set_visible(False)

        past = baseline.loc[baseline.item == item].iloc[0]
        if np.isfinite(past.ci_low) and np.isfinite(past.ci_high):
            ax.axhspan(past.ci_low, past.ci_high, color=RULE, alpha=.12, lw=0, zorder=0)
        ax.axhline(past.alpha, color=INK, linewidth=.85, linestyle=(0, (4, 3)))

        for stage, _, dx, colour, marker, fill in rounds:
            rows = data[(data.item == item) & (data.stage == stage)]
            position = ax.transData + ScaledTranslation(dx / 72, 0, fig.dpi_scale_trans)
            ax.vlines(rows.total_b, rows.ci_low, rows.ci_high, color=colour,
                      linewidth=1, transform=position)
            for values in (rows.ci_low, rows.ci_high):
                ax.plot(rows.total_b, values, linestyle="none", marker="_", color=colour,
                        markersize=5, transform=position)
            ax.plot(rows.total_b, rows.alpha, linestyle="none", marker=marker,
                    color=colour, markerfacecolor=fill, markersize=5,
                    markeredgewidth=1.1, transform=position, zorder=4)
    # Include the whiskers in the shared limits even with offset markers.
    bounds = np.vstack([table[["alpha", "ci_low", "ci_high"]].to_numpy(dtype=float)
                        for table in (results, baseline)])
    low, high = min(0, np.nanmin(bounds)), max(0, np.nanmax(bounds))
    margin = max(.04, .06 * (high - low))
    axes[0].set_ylim(low - margin, high + margin)
    axes[0].yaxis.set_major_locator(MaxNLocator(7, steps=[1, 2, 2.5, 5, 10]))
    for tick in axes[0].get_yticklabels():
        tick.set_fontproperties(TICK)
    fig.text(.535, .032, "Total parameters (billions, log scale)", ha="center",
             fontproperties=SANS, color=INK)
    handles = [Line2D([], [], marker=marker, linestyle="none", color=colour,
                      markerfacecolor=fill, markersize=5, label=label)
               for _, label, _, colour, marker, fill in rounds]
    handles.extend([
        axes[0].errorbar([], [], yerr=[], fmt="none", ecolor=SLATE, capsize=2,
                         label="95% bootstrap CI"),
        Line2D([], [], color=INK, linewidth=.85, linestyle=(0, (4, 3)), label="Past vote"),
        Patch(facecolor=RULE, alpha=.2, label="Past vote 95% CI"),
    ])
    fig.legend(handles=handles, loc="upper center", ncol=5, frameon=False, prop=SMALL,
               columnspacing=1.25, handlelength=1.8, handletextpad=.5, bbox_to_anchor=(.5, .99))
    for fmt in ("pdf", "png"):
        fig.savefig(destination.with_suffix("." + fmt), dpi=300, facecolor="white")
    plt.show()
    plt.close(fig)
