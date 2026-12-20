"""Render the selected reference-run excerpt locally. Contains no respondent text."""

from pathlib import Path
import os
import re

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.textpath import TextToPath
import pandas as pd

from chapter_style import latin_modern
from size_plot import COLOURS

ROOT = Path(__file__).resolve().parents[2]
RUN = "20261220T161313405735Z"
PROFILE = 96
DARK = "#182937"
MUTED = "#536472"
THEMES = {
    "Human": (DARK, "#e9edf0"),
    "Mistral": (COLOURS["Mistral"], "#e7f2ef"),
    "GPT": (COLOURS["GPT"], "#fbefe7"),
    "Grok": (COLOURS["Grok"], "#eef0fb"),
    "Kimi": (COLOURS["Kimi"], "#f6eaf2"),
}
FONTS = {
    "body": "lmroman9-regular.otf", "italic": "lmroman9-italic.otf",
    "sans": "lmsans9-regular.otf", "bold": "lmsans10-bold.otf",
    "title": "lmroman10-bold.otf",
}


def get_panels():
    folder = ROOT / "output_data" / "simulations" / RUN

    def read(name):
        return pd.read_csv(folder / (name + ".csv"), keep_default_na=False)

    status = read("run_status")
    chosen = status[status.profile_number == PROFILE]
    filename, = chosen.transcript_file.unique()
    pairs = read("interviews")
    pairs = pairs[pairs.transcript_file == filename]
    turns = read("turns")
    turns = turns[(turns.transcript_file == filename) & (turns.turn <= 2)].sort_values("turn")
    sizes = pd.read_csv(Path(__file__).with_name("model_sizes.csv")).sort_values(["total_b", "label"])
    # Place the closest match in this case beside the voter, then sort by size.
    sizes = sizes.loc[sizes.model.eq("Kimi-K2.6").sort_values(ascending=False, kind="stable").index]
    assert chosen.status.eq("complete").all() and set(pairs.model) == set(sizes.model)
    assert pairs.interview_language.eq("English").all() and len(pairs) == 13
    # Speaker tags in the source are imperfect. Check the first two answers
    # against the adjudicated respondent-only text before assigning roles.
    exchange, = pairs.human_exchange.unique()
    human, = pairs.human_answer.unique()
    lines = [re.sub(r"^\[SPEAKER_\d+\]:\s*", "", s) for s in exchange.splitlines() if s.strip()]
    opening, first, follow, second = lines[:4]
    assert [first, second] == human.splitlines()[:2]
    cards = [("Human voter", "Human", "Reference", first, follow, second, None)]
    distances = read("angular_distances")
    scores = distances[distances.transcript_file == filename].set_index("model").normalised_angular_distance
    for m in sizes.itertuples():
        a, b = turns[turns.model == m.model].itertuples()
        assert a.question == opening and a.turn == 1 and b.turn == 2 and a.answer and b.answer
        size = f"{m.total_b:,}B" + ("*" if m.status == "estimated" else "")
        family = re.split("[ -]", m.label)[0]
        cards.append((m.label, family, size, a.answer, b.question, b.answer, scores[m.model]))
    return opening, cards


def render():
    os.umask(0o077)
    opening, cards = get_panels()
    mpl.rcParams.update({"pdf.fonttype": 42, "text.parse_math": False})
    width, margin, gap = 1224, 22, 8
    cell = (width - 2 * margin - 6 * gap) / 7
    metrics = TextToPath()
    fonts = {}

    def font(face, size):
        if (face, size) not in fonts:
            fonts[face, size] = latin_modern(FONTS[face], size)
        return fonts[face, size]

    def measure(s, face, size):
        return metrics.get_text_width_height_descent(s, font(face, size), False)[0]

    def wrap(s, face, size, limit):
        result = []
        for word in s.split():
            if not result or measure(result[-1] + " " + word, face, size) > limit:
                result.append(word)
            else:
                result[-1] += " " + word
        assert all(measure(line, face, size) <= limit for line in result)
        return result

    # Both responses are verbatim. Keep literal asterisks around stage directions.
    def body(card):
        runs = []
        y = 0
        for j, phrase in enumerate(card[3:6]):
            face, size = ("italic", 9.4) if j == 1 else ("body", 9.5)
            if j:
                y += 8
            for k, line in enumerate(wrap(phrase, face, size, cell - 30)):
                runs.append((y, j, k, line, face, size))
                y += 11.1
        return runs, y

    blocks = [body(card) for card in cards]
    heights = [max(h for _, h in blocks[i:i + 7]) + 69 for i in [0, 7]]
    height = 88 + sum(heights) + gap + 49
    fig = plt.figure(figsize=(width / 72, height / 72))
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, width), ylim=(height, 0))
    ax.set_axis_off()

    def box(x, y, w, h, color):
        ax.add_patch(Rectangle((x, y), w, h, fc=color, ec="none"))

    def write(x, y, s, face="sans", size=9, color=DARK, align="left"):
        ax.text(x, y, s, fontproperties=font(face, size), color=color, va="baseline", ha=align)

    write(margin, 31, "One voter, thirteen simulations", "title", 22)
    write(margin, 48, "First two turns in English   ·   The profile records ineligibility at the 2025 election.", "sans", 11, MUTED)
    for i, (name, (color, tint)) in enumerate(THEMES.items()):
        x = width - margin - 341 + 70 * i
        box(x, 23, 10, 10, color)
        write(x + 15, 31, name, "bold", 10, color)
    write(width - margin, 48, "Human first, then Kimi K2.6, followed by the remaining models in size order.", "sans", 10, MUTED, "right")
    box(margin, 58, width - margin * 2, 23, DARK)
    write(margin + 9, 73, "OPENING QUESTION", "bold", 9, "white")
    write(margin + 112, 74, opening, "italic", 12, "white")
    for i, (card, (runs, _)) in enumerate(zip(cards, blocks)):
        name, family, size, _, _, _, distance = card
        row, col = divmod(i, 7)
        x = margin + col * (cell + gap)
        y = 88 + row * (heights[0] + gap)
        h = heights[row]
        color, tint = THEMES[family]
        box(x, y, cell, h, tint)
        box(x, y, cell, 2.4, color)
        assert measure(name, "bold", 10.4) + measure(size, "sans", 9) < cell - 17
        write(x + 7, y + 17, name, "bold", 10.4, color)
        write(x + cell - 7, y + 17, size, "sans", 9, color, "right")
        box(x + 7, y + 24, cell - 14, .55, "white")
        for offset, j, k, line, face, pts in runs:
            baseline = y + 38 + offset
            if k == 0:
                write(x + 7, baseline, "Q" if j == 1 else "A", "bold", 8.3, color)
            write(x + 20, baseline, line, face, pts, color if j == 1 else DARK)
        box(x + 7, y + h - 24, cell - 14, .7, "white")
        if distance is None:
            write(x + 7, y + h - 9, "Human reference", "bold", 9, color)
        else:
            write(x + 7, y + h - 9, "Full interview distance", "sans", 8.5, color)
            write(x + cell - 7, y + h - 9, f"{distance:.3f}", "bold", 9.5, color, "right")
    write(margin, height - 31, "Q   Interviewer     A   Respondent", "bold", 9)
    write(margin + 155, height - 31, "Each panel starts with the reply to the shared question above. Follow-ups reflect the conversation. Asterisks mark actions written by the model.", "sans", 9, MUTED)
    write(margin, height - 15, "Distance compares each model’s full set of replies with this voter’s replies. Lower values indicate closer semantic agreement. The ranking can differ across voters.", "sans", 9, MUTED)
    write(width - margin, height - 15, "B = billion parameters     * Estimated size", "sans", 9, MUTED, "right")
    out = ROOT / "output_plots" / RUN
    out.mkdir(parents=True, exist_ok=True)
    for ext in ["pdf", "png"]:
        fig.savefig(out / ("interview_panel." + ext), dpi=300, facecolor="white")
    plt.close(fig)
    print("Panel dimensions in points", width, height, heights)


if __name__ == "__main__":
    render()
