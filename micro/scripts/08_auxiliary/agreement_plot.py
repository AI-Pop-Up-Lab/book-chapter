"""Paired dot and interval plots for the two survey items in section 2.1.1."""

import matplotlib.pyplot as plt
from matplotlib.dates import date2num
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd

from chapter_style import TEAL, SLATE, INK, RULE, GRID, BOLD, SANS, SMALL, TICK


# Orange from the interval plots in Figure 7 of the manuscript.
ORANGE = "#b35620"
FAMILIES = {"Mistral": TEAL, "GPT": ORANGE, "Grok": "#50658a", "Kimi": "#81506a"}


def agreement_plot(data, labels, destination, *, model_order, baseline=None, change=False):
    """Share the scale for α levels and scale each outcome separately for changes."""
    items = [("vote_likelihood", "Turnout likelihood", "interval"),
             ("vote_today_party", "Party choice", "nominal")]
    models = list(model_order)
    if len(models) != data.model.nunique() or set(models) != set(data.model):
        raise ValueError("Expected one rank for every model.")
    column = "post_minus_pre" if change else "alpha"
    # Both survey rounds use the same order within every model row.
    if change:
        series = [(None, "Post-interview − pre-interview", 0, TEAL, "D", TEAL)]
    else:
        series = [("pre", "Pre-interview", -.18, SLATE, "o", "white"),
                  ("post", "Post-interview", .18, TEAL, "s", TEAL)]
        past = baseline.set_index(["model", "item"], verify_integrity=True)
        benchmark = ORANGE
    # Work in PDF points so adding models increases the height, not the width.
    row_height = 30 if change else 26
    margins = 73
    height = len(models) * row_height + margins
    fig = plt.figure(figsize=(468 / 72, height / 72))
    for panel, (item, question, scale) in enumerate(items):
        ax = fig.add_axes([(85 + 192 * panel) / 468, 36 / height,
                           137 / 468, (height - margins) / height])
        # Include zero and the full interval even when a lower bound is negative.
        panel_data = data[data.item == item] if change else data
        limits = panel_data[[column, "ci_low", "ci_high"]].to_numpy(dtype=float)
        if not change:
            limits = np.vstack([limits, past[["alpha", "ci_low", "ci_high"]].to_numpy(dtype=float)])
        finite = limits[np.isfinite(limits)]
        if not finite.size:
            raise ValueError("No defined agreement estimates to plot.")
        lo, hi = min(0, finite.min()), max(0, finite.max())
        pad = max(.01, (hi - lo) * .06)
        ticks = MaxNLocator(5 if change else 6, steps=[1, 2, 2.5, 5, 10]).tick_values(lo - pad, hi + pad)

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
            if not change:
                ref = past.loc[(model, item)]
                if not rows.n_pairs.eq(ref.n_pairs).all():
                    raise ValueError(f"Unmatched past vote for {model}, {item}")
                if np.isfinite([ref.ci_low, ref.ci_high]).all():
                    ax.fill_betweenx([i - .43, i + .43], ref.ci_low, ref.ci_high,
                                     color=benchmark, alpha=.16, lw=0, zorder=0)
                if np.isfinite(ref.alpha):
                    ax.vlines(ref.alpha, i - .43, i + .43, color=benchmark, lw=1.1, zorder=1)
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
    handles.append(ax.errorbar([], [], xerr=[], fmt="none", ecolor=INK, capsize=2,
                               label="95% paired bootstrap CI" if change else "95% bootstrap CI"))
    if not change:
        handles.extend([Line2D([], [], marker="|", ms=9, mew=1.1, color=benchmark,
                               ls="none", label="Past vote (2025)"),
                        Patch(facecolor=benchmark, alpha=.16, label="Past vote 95% CI")])
    if change:
        handles.append(Line2D([], [], color=RULE, ls="--", label="No change"))
    fig.legend(handles=handles, loc="upper center", ncol=len(handles), prop=SMALL,
               frameon=False, columnspacing=1.1, handletextpad=.45, bbox_to_anchor=(.5, 1 - 4 / height))
    for fmt in ("pdf", "png"):
        fig.savefig(destination.with_suffix("." + fmt), dpi=300, facecolor="white")
    plt.show()
    plt.close(fig)


def _with_past(results, baseline):
    keys = ["model", "item", "n_pairs"]
    data = results.merge(baseline[keys + ["alpha"]].rename(columns={"alpha": "alpha_past"}),
                         on=keys, how="left", validate="many_to_one", indicator=True)
    if not data["_merge"].eq("both").all():
        raise ValueError("Missing matched past-vote benchmark.")
    return data.drop(columns="_merge")


def _past_marker():
    return Line2D([], [], color=INK, marker="_", ms=7, mew=1.3, ls="none",
                  label="Matched past vote")


def agreement_by_size(results, baseline, sizes, destination):
    """Separate rounds so each line connects only one family and survey stage."""
    from size_plot import model_key, draw_families

    fig, axes = plt.subplots(2, 2, figsize=(468 / 72, 462 / 72), sharey="row")
    fig.subplots_adjust(left=.095, right=.97, bottom=.28, top=.88, wspace=.12, hspace=.23)
    models = model_key(fig, sizes[sizes.model.isin(results.model)], .155, colours=FAMILIES)
    data = _with_past(results, baseline).merge(models, on="model", how="left", validate="many_to_one")
    if data.total_b.isna().any() or (data.total_b <= 0).any():
        raise ValueError("Check parameter counts in model_sizes.csv.")
    panels = [("vote_likelihood", r"Turnout likelihood (interval $\alpha$)"),
              ("vote_today_party", r"Party choice (nominal $\alpha$)")]
    for i, (item, ylabel) in enumerate(panels):
        axes[i, 0].set_ylabel(ylabel, fontproperties=SANS, color=INK)
        item_rows = data[data.item == item]
        low = min(item_rows.ci_low.min(), item_rows.alpha_past.min())
        high = max(item_rows.ci_high.max(), item_rows.alpha_past.max())
        padding = max(.01, .07 * (high - low))
        axes[i, 0].set_ylim(low - padding, high + padding)
        axes[i, 0].yaxis.set_major_locator(MaxNLocator(6, steps=[1, 2, 2.5, 5, 10]))
        for j, stage in enumerate(["pre", "post"]):
            ax = axes[i, j]
            if i == 0:
                ax.set_title(stage.capitalize() + "-interview", fontproperties=BOLD, color=TEAL)
            rows = data[(data.item == item) & (data.stage == stage)]
            draw_families(ax, rows, "alpha", log=True, colours=FAMILIES)
    fig.text(.53, .205, "Total parameters (billions, log scale)", ha="center",
             fontproperties=SANS, color=INK)
    handles = [
        axes[0, 0].errorbar([], [], yerr=[], fmt="none", ecolor=SLATE, capsize=2,
                            label="95% bootstrap CI"),
        _past_marker(),
        Line2D([], [], marker="o", color=INK, markerfacecolor="white", linestyle="none",
               label="Estimated size"),
    ]
    fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False, prop=SMALL)
    for fmt in ("pdf", "png"):
        fig.savefig(destination.with_suffix("." + fmt), dpi=300, facecolor="white")
    plt.show()
    plt.close(fig)


def _delta_spline(rows):
    """Least-squares natural cubic spline with one interior knot at the median."""

    dates = rows.date + pd.to_timedelta(rows.cutoff.str.len().eq(7).astype(int) * 14, unit="D")
    start, end = dates.min(), dates.max()
    if dates.nunique() < 3:
        return None
    x = ((dates - start) / (end - start)).to_numpy()
    knot = np.median(x)
    if not 0 < knot < 1:
        knot = np.median(np.unique(x))

    def basis(t):
        # On [0, 1] this cubic has zero second derivative at both ends.
        curve = t**3 - np.maximum(t - knot, 0)**3 / (1 - knot)
        return np.column_stack((np.ones_like(t), t, curve))

    coef = np.linalg.lstsq(basis(x), rows.model_minus_past, rcond=None)[0]
    grid = np.linspace(0, 1, 501)
    return pd.date_range(start, end, periods=len(grid)), basis(grid) @ coef


def _density(draws):
    """Gaussian KDE with Scott bandwidth, scaled to a common peak per distribution."""
    values = draws[np.isfinite(draws)]
    if len(values) < 2 or np.ptp(values) == 0:
        return np.array([]), np.array([])
    bandwidth = values.std(ddof=1) * len(values) ** (-.2)
    grid = np.linspace(values.min(), values.max(), 160)
    density = np.array([np.exp(-.5 * ((values - x) / bandwidth)**2).mean() for x in grid])
    return grid, density / density.max()


def agreement_by_cutoff(results, baseline, labels, cutoffs, filenames, destination, *, delta=False, draws=None):
    """Expand 2026 for levels and retain a continuous calendar axis for differences."""
    from pathlib import Path

    # Notebook 01 uses the May spelling to locate the file for the April survey code.
    codes = {Path(name).stem for name in filenames}
    dates = pd.to_datetime([code[-8:] for code in codes - {"SR002POL29052026"}],
                           format="%d%m%Y")
    if "SR002POL29052026" in codes:
        dates = dates.append(pd.DatetimeIndex(["2026-04-29"]))
    counts = dates.value_counts().sort_index()
    print("Human interviews by corrected filename date", counts)
    known = results[["model"]].drop_duplicates().merge(
        labels[["model", "label"]], how="left", validate="one_to_one").merge(
        cutoffs, how="left", on="model", validate="one_to_one")
    if (known[["label", "cutoff", "source"]].fillna("").eq("").any().any()
            or not known.basis.isin(["provider", "prompt", "secondary", "proxy"]).all()):
        raise ValueError("Supply a label, cutoff, basis and source for each simulated model.")
    known = known.sort_values(["cutoff", "label"])
    known["code"] = [chr(ord("A") + i) for i in range(len(known))]
    known["date"] = known.cutoff.map(pd.Timestamp)
    known["family"] = known.label.str.split(r"[ -]").str[0]
    known["colour"] = known.family.map(FAMILIES)
    known["estimated"] = known.basis.isin(["secondary", "proxy"])
    if not delta:
        results = _with_past(results, baseline)
    data = results.merge(known, on="model", validate="many_to_one")
    windows = [(pd.Timestamp("2023-06-01"), pd.Timestamp("2026-01-01")),
               (pd.Timestamp("2026-01-01"), pd.Timestamp("2026-06-15"))]
    for date in [*counts.index, *known.date]:
        if not any(a <= date < b for a, b in windows):
            raise ValueError(f"Extend cutoff plot windows to include {date}")

    height = 5.95 if draws is not None else 7.2
    if delta:
        windows = [(windows[0][0], pd.Timestamp("2026-07-01"))]
        fig, axes = plt.subplots(2, 2, figsize=(468 / 72, height), sharey="row")
        fig.subplots_adjust(left=.105, right=.98, bottom=.335, top=.87, wspace=.12, hspace=.31)
    else:
        fig, axes = plt.subplots(2, 4, figsize=(468 / 72, height), sharey="row",
                                 gridspec_kw={"width_ratios": [1.4, 1, 1.4, 1]})
        fig.subplots_adjust(left=.1, right=.98, bottom=.335, top=.87, wspace=.21, hspace=.31)
    if draws is not None:
        fig.subplots_adjust(top=.865 if delta else .9, hspace=.23)
    shade = "#e7bc9f"
    for i, (item, title) in enumerate([("vote_likelihood", "Turnout likelihood (interval)"),
                                      ("vote_today_party", "Party choice (nominal)")]):
        axes[i, 0].set_ylabel(title + (r" $\Delta\alpha$" if delta else r" $\alpha$"), fontproperties=SANS, color=INK)
        axes[i, 0].yaxis.set_major_locator(MaxNLocator(5))
        for j, stage in enumerate(["pre", "post"]):
            rows = data[(data.item == item) & (data.stage == stage)]
            fit = _delta_spline(rows) if delta else None
            for k, (left, right) in enumerate(windows):
                ax = axes[i, len(windows)*j+k]
                ax.set_xlim(left, right)
                for day in counts.index:
                    if left <= day < right:
                        ax.axvspan(day, day + pd.Timedelta(days=1), color=shade, lw=0, zorder=-2)
                if delta:
                    ax.axhline(0, color=SLATE, lw=.85, ls="--")
                    if fit is not None:
                        ax.plot(*fit, color=INK, lw=1.05, zorder=3)
                ax.grid(axis="y", color=GRID, lw=.4)
                ax.spines[["right", "top"]].set_visible(False)
                ax.spines["left"].set_visible(k == 0)
                ax.spines[["bottom", "left"]].set_color(RULE)
                ax.tick_params(length=0, colors=SLATE)
                if delta:
                    ticks = pd.date_range("2023-10-01", right, freq="8MS")
                    ax.set_xticks(ticks, ticks.strftime("%b ’%y"))
                else:
                    ticks = (["2026-02", "2026-04", "2026-06"] if k else
                             ["2023-10", "2024-08", "2025-06"])
                    ax.set_xticks([pd.Timestamp(t) for t in ticks],
                                  ["Feb", "Apr", "Jun"] if k else ["Oct ’23", "Aug ’24", "Jun ’25"])
                    if i == 1:
                        ax.set_xlabel("2026" if k else "2023–25", fontproperties=SMALL, color=SLATE)
                # Keep same-day models in label order and separate nearby whiskers in print.
                group = rows[(rows.date >= left) & (rows.date < right)].sort_values(["date", "label"])
                days_per_pt = (right - left).days / (ax.get_position().width * fig.get_figwidth() * 72)
                positions = np.array([(r.date - left).days + (14 if len(r.cutoff) == 7 else 0)
                                      for r in group.itertuples()], dtype=float)
                gap = (10 if draws is not None else 7) * days_per_pt
                for _ in range(30):
                    for n in range(1, len(positions)):
                        shift = max(0, gap - positions[n] + positions[n-1]) / 2
                        positions[n-1] -= shift
                        positions[n] += shift
                # Keep the last crowded markers inside the panel at manuscript width.
                for n in range(len(positions)-1, -1, -1):
                    margin = (6 if draws is not None else 4) * days_per_pt
                    edge = (right-left).days - margin if n == len(positions)-1 else positions[n+1]-gap
                    positions[n] = min(positions[n], edge)
                for row, pos in zip(group.itertuples(), positions):
                    x = left + pd.Timedelta(days=pos)
                    if not delta:
                        ax.plot(x, row.alpha_past, "_", color=INK, ms=7, mew=1.3, zorder=5)
                    y = row.model_minus_past if delta else row.alpha
                    if draws is None:
                        errors = [[y-row.ci_low], [row.ci_high-y]]
                        top = row.ci_high
                    else:
                        grid, density = _density(draws[item, stage, row.model])
                        if grid.size:
                            center = date2num(x)
                            width = density * 3.9 * days_per_pt
                            ax.fill_betweenx(grid, center-width, center+width, color=row.colour,
                                             alpha=.55, lw=.5, zorder=2)
                        errors = None
                        top = grid[-1] if grid.size else y
                    ax.errorbar(x, y, yerr=errors,
                                fmt="D" if row.basis == "proxy" else "o", ms=4.2,
                                markerfacecolor="white" if row.estimated else row.colour,
                                capsize=2, color=row.colour, lw=.9, zorder=4)
                    if not delta and top < row.alpha_past < top + .08:
                        top = row.alpha_past
                    ax.annotate(row.code, (x, top), xytext=(0, 3), textcoords="offset points",
                                ha="center", va="bottom", fontproperties=SMALL, color=row.colour,
                                bbox=dict(facecolor="white", edgecolor="none", pad=.25, alpha=.9),
                                zorder=6)
                for tick in ax.get_xticklabels() + ax.get_yticklabels():
                    tick.set_fontproperties(TICK)
        lo, hi = axes[i, 0].get_ylim()
        axes[i, 0].set_ylim(lo, hi + .085 * (hi - lo))
    if delta:
        fig.text(.54, .935 if draws is not None else .943, r"Model $\alpha$ minus past-vote $\alpha$ on matched respondents",
                 ha="center", fontproperties=SANS, color=INK)
    for x, stage in zip([.312, .774] if delta else [.305, .77], ["Pre-interview", "Post-interview"]):
        fig.text(x, .93 if draws is not None and not delta else .9, stage, ha="center", fontproperties=BOLD, color=TEAL)
    reference = ([Line2D([], [], color=SLATE, ls="--", label="No difference"),
                  Line2D([], [], color=INK, lw=1.05, label="Natural cubic spline")] if delta else
                 [_past_marker()])
    uncertainty = (Patch(color=TEAL, alpha=.55, label="Bootstrap density") if draws is not None
                   else axes[0, 0].errorbar([], [], yerr=[], fmt="none", ecolor=SLATE,
                                            capsize=2, label="95% bootstrap CI"))
    fig.legend(handles=[Patch(color=shade, label="Human interviews"), uncertainty, *reference],
               loc="upper center", ncol=4, frameon=False, prop=SMALL)
    fig.text(.53 if delta else .54, .274 if delta else .259, "Knowledge cutoff" if delta else "Knowledge cutoff   (expanded scale for 2026)", ha="center",
             fontproperties=SANS)
    # Read down each column in the same order as the points from left to right.
    per_column = (len(known) + 2) // 3
    for n, row in enumerate(known.itertuples()):
        col, line = divmod(n, per_column)
        x, y = .045 + .312*col, .213 - .026*line
        date = row.date.strftime("%b %Y" if len(row.cutoff) == 7 else "%d %b %Y")
        fig.text(x, y, row.code, color=row.colour, fontproperties=BOLD)
        fig.text(x+.022, y, row.label, color=row.colour, fontproperties=SMALL)
        fig.text(x+.292, y, date, ha="right", color=SLATE, fontproperties=SMALL)
    bounds = None
    if delta:
        bounds = fig.bbox_inches.frozen()
        bounds.y0 = (.213 - .026 * (per_column - 1) - .019) * bounds.height
    else:
        notes = ["Filled circles show provider or system prompt dates. Open circles show third-party estimates.",
                 "Open diamonds show proxies. Kimi K3.1 Pro’s cutoff could fall on either side of the interviews.",
                 "Nearby points are offset in date order. Shading marks the " + str(len(counts)) + " interview days from transcript filenames."]
        for i, note in enumerate(notes):
            fig.text(.045, .074 - .023*i, note, fontproperties=SMALL, color=SLATE)
    for fmt in ("pdf", "png"):
        fig.savefig(destination.with_suffix("." + fmt), dpi=300, bbox_inches=bounds, facecolor="white")
    plt.show()
    plt.close(fig)


def paired_advantage(data, labels, destination, *, draws=None):
    """Show the within-draw contrasts for both outcomes at chapter width."""
    rows = data.set_index(["item", "stage", "model"], verify_integrity=True)
    y = np.arange(data.model.nunique())
    row_height = 20 if draws is not None else 27
    fig = plt.figure(figsize=(468 / 72, (row_height * len(y) + 116) / 72))
    # Each half has its own model labels, interval chart and numeric column.
    axes = [fig.add_axes([(origin + 73) / 468, .131, 112 / 468, .749])
            for origin in (0, 242)]
    rounds = [("pre", "Pre-interview", -.175, SLATE, "o", "white"),
              ("post", "Post-interview", .175, TEAL, "s", TEAL)]
    panels = [("vote_likelihood", "Turnout likelihood", .2),
              ("vote_today_party", "Party choice", .04)]
    for ax, (item, title, step) in zip(axes, panels):
        post = data.loc[(data.item == item) & (data.stage == "post")]
        model_order = post.sort_values(["model_minus_past", "model"],
                                       ascending=[False, True]).model.tolist()
        ax.text(40/112, 1.05 if draws is not None else 1.064, title, transform=ax.transAxes, ha="center",
                va="bottom", fontproperties=BOLD, color=TEAL)
        for x, label, align in [(-71, "Model", "left"), (152, r"Post $\Delta\alpha$", "right")]:
            ax.text(x/112, 1.012, label, transform=ax.transAxes, ha=align,
                    va="bottom", fontproperties=BOLD, color=TEAL)
        ax.set_ylim(len(y)-.5, -.5)
        ax.set_yticks([])
        ax.spines[:].set_visible(False)
        values = data.loc[data.item == item]
        lo = min(-3.5*step, values.ci_low.min() - .1*step)
        hi = max(1.5*step, values.ci_high.max() + .1*step)
        if draws is not None:
            samples = np.concatenate([draws[item, stage, model] for stage, *_ in rounds
                                      for model in model_order])
            lo = min(lo, np.nanmin(samples) - .05*step)
            hi = max(hi, np.nanmax(samples) + .05*step)
            if item == "vote_today_party":
                step *= 2
        ticks = np.arange(np.ceil(lo/step), np.floor(hi/step)+1)*step
        ax.set_xlim(lo, hi)
        ax.set_xticks(ticks, [f"{v:+.2f}".replace("-", "−") if v else "0" for v in ticks],
                      fontproperties=TICK, color=SLATE)
        ax.tick_params(length=0, pad=4)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color=GRID, lw=.45)
        ax.axvline(0, color=SLATE, lw=.85, linestyle=(0, (2, 2)), zorder=1)
        for x, label in [(0, "Past vote better"), (1, "Model better")]:
            ax.text(x, 1.012, label, transform=ax.transAxes, ha="left" if x == 0 else "right",
                    va="bottom", fontproperties=SMALL, color=SLATE)
        for i, model in enumerate(model_order):
            ax.text(-71/112, i, labels[model], transform=ax.get_yaxis_transform(),
                    va="center", ha="left", fontproperties=SMALL, color=INK)
            value = rows.loc[(item, "post", model), "model_minus_past"]
            ax.text(152/112, i, f"{value:+.4f}".replace("-", "−"),
                    transform=ax.get_yaxis_transform(), va="center", ha="right",
                    fontproperties=TICK, color=TEAL)
            ax.axhline(i-.5, xmin=-72/112, xmax=153/112, color=GRID if i else RULE,
                       lw=.45, clip_on=False, zorder=0)
        for stage, label, offset, colour, marker, fill in rounds:
            estimates = rows.loc[[(item, stage, m) for m in model_order]]
            if draws is None:
                ax.hlines(y+offset, estimates.ci_low, estimates.ci_high, color=colour, lw=1.1)
                for bound in (estimates.ci_low, estimates.ci_high):
                    ax.vlines(bound, y+offset-.06, y+offset+.06, color=colour, lw=.8)
            else:
                for i, model in enumerate(model_order):
                    grid, density = _density(draws[item, stage, model])
                    base = i + offset + .13
                    ax.fill_between(grid, base, base - .32*density, color=colour, alpha=.38, lw=0)
                    ax.plot(grid, base - .32*density, color=colour, lw=.65)
            ax.plot(estimates.model_minus_past, y+offset, ls="none", marker=marker,
                    ms=4, color=colour, mfc=fill, zorder=3)
    handles = [Line2D([], [], color=c, marker=m, mfc=f, ms=4, lw=1.1, label=label)
               for _, label, _, c, m, f in rounds]
    if draws is None:
        handles.append(axes[0].errorbar([], [], xerr=[], fmt="none", ecolor=SLATE,
                                       capsize=2, label="95% paired bootstrap CI"))
    else:
        handles.append(Patch(color=TEAL, alpha=.38, label="Paired bootstrap density"))
    fig.legend(handles=handles, loc="upper center", ncol=3, prop=SANS, frameon=False)
    fig.text(.5, .066, r"Difference in agreement (model $\alpha$ minus past-vote $\alpha$)",
             ha="center", fontproperties=SANS, color=INK)
    # Keep a small margin below the axis label without resizing the panels.
    bounds = fig.bbox_inches.frozen()
    bounds.y0 = .048 * bounds.height
    for fmt in ("pdf", "png"):
        fig.savefig(destination.with_suffix("." + fmt), dpi=300, bbox_inches=bounds, facecolor="white")
    plt.show()
    plt.close(fig)
