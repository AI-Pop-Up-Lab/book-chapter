"""Use the typefaces and colours of Figure 6 in the chapter."""

import os
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

INK = "#191919"
TEAL = "#205563"
SLATE = "#55676a"
GRID = "#e1e7e7"
RULE = "#94a7a9"


def latin_modern(name, size):
    # TeX Live and the Debian fonts-lmodern package supply these OpenType files.
    roots = [Path("/usr/share/texmf/fonts/opentype/public/lm"),
             Path("/usr/share/texlive/texmf-dist/fonts/opentype/public/lm")]
    if os.getenv("LM_FONT_DIR"):
        roots.insert(0, Path(os.environ["LM_FONT_DIR"]))
    for root in roots:
        if (root / name).is_file():
            return FontProperties(fname=str(root / name), size=size)
    raise FileNotFoundError(f"Set LM_FONT_DIR to the Latin Modern folder containing {name}.")


SANS = latin_modern("lmsans9-regular.otf", 9)
TICK = latin_modern("lmroman9-regular.otf", 8)
SMALL = latin_modern("lmsans8-regular.otf", 8)
BOLD = latin_modern("lmsans10-bold.otf", 9)


def axes(xlabel, ylabel, height):
    # Text width in the supplied letter-size manuscript is 468 PDF points.
    fig, ax = plt.subplots(figsize=(468 / 72, height / 72))
    ax.set_xlabel(xlabel, fontproperties=SANS, color=INK)
    ax.set_ylabel(ylabel, fontproperties=SANS, color=INK)
    ax.set_axisbelow(True)
    ax.grid(color=GRID, linewidth=.4)
    for side in ("left", "bottom"):
        ax.spines[side].set(color=RULE, linewidth=.62)
    for side in ("right", "top"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0, pad=4, colors=SLATE)
    return fig, ax


def export(fig, ax, destination):
    for tick in ax.get_xticklabels() + ax.get_yticklabels():
        tick.set_fontproperties(TICK)
    for fmt in ("pdf", "png"):
        fig.savefig(destination.with_suffix("." + fmt), dpi=300, facecolor="white")
    plt.show()
    plt.close(fig)


def pca_legend(fig, entries, *, rect=None):
    """Align the two bounds under a shared 95% CI heading."""
    height = fig.get_figheight() * 72
    table_height = 15 * (len(entries) + 2)
    bottom = (height - table_height) / 2 + 12
    legend = fig.add_axes(rect or [249 / 468, bottom / height, 215 / 468, table_height / height])
    legend.set_axis_off()
    legend.set_xlim(0, 215)
    legend.set_ylim(len(entries) + .5, -1.5)

    legend.text(182, -1, "95% CI", ha="center", va="center", fontproperties=BOLD, color=TEAL)
    legend.plot([150, 214], [-.5, -.5], color=RULE, linewidth=.45)
    legend.text(21, 0, "Model", va="center", fontproperties=BOLD, color=TEAL)
    columns = [(102, "n"), (133, "MNAD"), (166, "Lower"), (199, "Upper")]
    for x, label in columns:
        legend.text(x, 0, label, ha="center", va="center", fontproperties=BOLD, color=TEAL)
    legend.axhline(.5, color=RULE, linewidth=.6)

    for y, (name, count, estimate, style) in enumerate(entries, 1):
        colour, marker, line = style
        legend.plot([1, 9, 17], [y] * 3, marker=marker, markevery=[1], markersize=5,
                    color=colour, linestyle=line, linewidth=1.15)
        legend.text(21, y, name, va="center", fontproperties=SMALL, color=INK)
        values = [str(count)]
        for field in ("mnad", "ci_low", "ci_high"):
            value = "" if estimate is None else estimate[field]
            values.append("—" if value == "" else f"{float(value):.4f}")
        for (x, _), value in zip(columns, values):
            legend.text(x, y, value, ha="center", va="center", fontproperties=TICK, color=INK)


def language_table(fig, rect, colour, entries):
    """Display the human count and ranked model estimates for one language."""
    table = fig.add_axes(rect)
    table.set_axis_off()
    table.set_xlim(0, 224)
    table.set_ylim(len(entries) + .6, -2.6)
    table.axhline(-2.45, color=colour, lw=1.5)
    table.plot([1, 8, 15], [-1.55] * 3, color=INK, lw=1.45, marker="o",
               markevery=[1], markersize=5.5)
    table.text(19, -1.55, entries[0][0], color=INK, fontproperties=BOLD, va="center")
    table.text(222, -1.55, f"{entries[0][1]} interviews", color=colour,
               fontproperties=SMALL, ha="right", va="center")
    for x, name, align in [(17, "Model", "left"), (107, "n", "right"),
                           (147, "MNAD", "right"), (222, "95% CI", "right")]:
        table.text(x, -.15, name, ha=align, va="center", color=SLATE, fontproperties=SMALL)
    table.axhline(.5, color=RULE, lw=.5)
    for i, (name, count, estimate, style) in enumerate(entries[1:], 1):
        if i % 2:
            table.axhspan(i - .5, i + .5, color=colour, alpha=.05, lw=0)
        table.plot([1, 8, 15], [i] * 3, color=colour, lw=.7, linestyle=style[2],
                   marker=style[1], markevery=[1], markersize=4)
        table.text(17, i, name, fontproperties=SMALL, color=INK, va="center")
        low, high = estimate["ci_low"], estimate["ci_high"]
        interval = f"{low:.4f} – {high:.4f}" if low != "" and high != "" else "—"
        for x, value in [(107, str(count)), (147, f"{estimate['mnad']:.4f}"), (222, interval)]:
            table.text(x, i, value, ha="right", va="center", fontproperties=TICK,
                       color=INK if x == 147 else SLATE)
