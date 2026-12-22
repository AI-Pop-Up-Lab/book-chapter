"""Run from the repository root after notebook 08. No model calls are made."""

import json
from pathlib import Path
import re
import numpy as np
import pandas as pd

# Reuse the scoring functions and run selection from notebook 08.
notebook = next(Path("micro/scripts").glob("08*ipynb"))
for cell in json.loads(notebook.read_text())["cells"]:
    if cell["id"] in ["section-2", "section-4", "section-6", "section-8", "code-past"]:
        exec("".join(cell["source"]))

guides = read_csv(micro / "processed_data/interview_guides.csv")
turns = read_csv(run / "turns.csv")
joined = turns.merge(
    guides[["transcript_file", "turn", "question"]],
    on=["transcript_file", "turn"],
    how="left",
    validate="many_to_one",
    suffixes=("", "_guide"),
)
assert joined.scheduled_question.eq(joined.question_guide).all()
spoken = joined[joined.action != "skip"]
print(
    "Guide questions, scheduled turns, spoken turns",
    len(guides),
    len(joined),
    len(spoken),
)

# An adapted question can name a party volunteered by the synthetic respondent.
# Screen for names absent from the preceding synthetic answers, including aliases.
names = re.compile(
    r"\b(?:PVV|VVD|D[ -]?66|PvdA|GL|Groen[ -]?Links|Green[ -]?Left|SP|CDA|NSC|BBB|CU|Christen[ -]?Unie|SGP|FvD|Forum|JA[ -]?21|Volt|PvdD|Partij voor de Dieren|Wilders|Jetten|Timmermans|Yes[ -]?21|Labou?r Party|Green Party|Animal Party|Christian Union|bij1|50plus|(?-i:DENK))\b",
    re.I,
)


def parties(text):
    # Lowercase Dutch "denk" often means "think".
    found = {re.sub(r"[^a-z0-9]", "", w.lower()) for w in names.findall(text)}
    return {"pvdd" if w == "partijvoordedieren" else w for w in found}


print(
    "Guide questions with recognised names",
    guides.question.map(parties).astype(bool).sum(),
)
named = novel = 0
for _, dialogue in spoken.groupby(["model", "transcript_file"]):
    prior = set()
    for turn in dialogue.sort_values("turn").itertuples():
        mentioned = parties(turn.question)
        named += bool(mentioned)
        novel += bool(mentioned - prior)
        prior.update(parties(turn.answer))
print("Spoken questions with names, with new names", named, novel)

# Drop whole profiles, including models that skipped or adapted a flagged question.
direct = r"\b(?:blank|blanco|50)\b"
broad = (
    direct + r"|\b(?:[2-9]|[1-9]\d+|tien|acht|zeven|twee|ten|eight|seven|two)\b"
    r"|would not vote|wouldn.t want to vote|niet zou stemmen|niet te stemmen|lose faith"
    r"|doesn.t concern|different party|changed your mind|switched|andere partij dan"
    r"|overstap|you said|je zei|u zei|you mentioned|you.re not sure|undecided"
    r"|you.re unsure|geen vertrouwen|nog steeds te stemmen|huidige debatten|actuele debatten"
)
groups = {"full": set()}
for name, pat in [
    ("blank", r"\b(?:blank|blanco)\b"),
    ("numeric_turnout", r"\b50\b"),
    ("both", direct),
    ("broad", broad),
]:
    groups[name] = set(
        guides.loc[guides.question.str.contains(pat, case=False), "transcript_file"]
    )
    print(name, len(groups[name]))
cutoffs = (
    read_csv(micro / "scripts/08_auxiliary/model_cutoffs.csv").set_index("model").cutoff
)
saved = read_csv(run / "survey_alpha_changes.csv").set_index(["model", "item"])
out = []
for item, scale in baseline_items:
    for model, group in survey.groupby("model"):
        a = item_responses(group, item)
        a["past"] = group.past_vote.map(predictors[item]).to_numpy()
        a.index = group.transcript_file
        a = a.dropna()
        for name, drop in groups.items():
            b = a.loc[~a.index.isin(drop), ["human", "past", "pre", "post"]]
            v = b.to_numpy()
            if scale == "nominal":
                v = np.unique(v.ravel(), return_inverse=True)[1].reshape(v.shape)
            past, pre, post = [
                alpha(v[:, 0][None, :], v[:, k][None, :], scale == "interval")[0]
                for k in (1, 2, 3)
            ]
            if name == "full":
                assert np.isclose(
                    post - pre, saved.loc[(model, item), "post_minus_pre"]
                )
            out.append(
                dict(
                    item=item,
                    model=model,
                    cutoff=cutoffs[model],
                    screen=name,
                    n=len(b),
                    alpha_pre=pre,
                    alpha_post=post,
                    post_minus_pre=post - pre,
                    post_minus_past=post - past,
                )
            )
df = pd.DataFrame(out)
df.to_csv(run / "question_sensitivity.csv", index=False)
df["year"] = df.cutoff.str[:4].astype(int).clip(lower=2024)
print(df.groupby(["item", "screen", "year"]).post_minus_pre.mean().unstack().round(5))
print(
    df.groupby(["item", "screen"])[["post_minus_pre", "post_minus_past"]]
    .mean()
    .round(5)
)
print(
    df.query("item=='vote_today_party'")
    .pivot(index="model", columns="screen", values="post_minus_pre")
    .round(5)
)
