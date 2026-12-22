# Can a model explain a vote the way a voter does?

A voter in the Netherlands answers two survey questions, then talks through their choice with an interviewer. We give a model five facts about that voter and a guide drawn from the conversation. **We withhold the voter’s current answers.**

Now we can ask two questions. Does the model choose the same party? And when we ask *why*, how closely does its explanation resemble the voter’s?

[Choose a run](#choose-a-run) · [Set up](#set-up) · [Follow one interview](#follow-one-interview) · [Read the results](#read-the-results) · [Find the files](#find-the-files) · [Methods and checks](docs/methods.md)

## Choose a run

Run commands from the **repository root** with the [environment below](#set-up) active. Choose one route. Each command runs through notebook 08 unless you specify `--end`.

| Goal | Command | What you need |
|---|---|---|
| Inspect the findings | [View the figures below](#read-the-results) | No installation |
| Rebuild the statistics and plots | `python micro/run.py --start 6` | Saved run and both sets of embeddings, no API calls |
| Rebuild only survey agreement | `python micro/run.py --start 8` | Completed run from 04, no embeddings or API calls |
| Repeat the 13-model study | `MICRO_MODELS=all python micro/run.py` | Original inputs and paid Azure access |
| Run the three default models | `python micro/run.py` | Same inputs, fewer deployments |

> **For an exact numerical reproduction**, use the saved files from the same run. The repository includes aggregate figure previews. Restricted inputs, checkpoints and run directories stay private. Fresh hosted calls can change the results even at temperature zero.

## Set up

### 1. Prepare Python and the figure fonts

Tested with Python 3.14.2. The commands below use Bash. Install Latin Modern OpenType fonts (`sudo apt install fonts-lmodern` on Debian or Ubuntu). For a custom installation, set `LM_FONT_DIR` to the folder containing `lmsans9-regular.otf`.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r micro/requirements.txt
```

**Already have saved results?** Restore the [file layout](#find-the-files), check which run is selected and use the offline command above. The next steps are for a fresh run.

### 2. Obtain the two inputs

[Request the Dutch voter study from Harvard Dataverse, version 3](https://doi.org/10.7910/DVN/KOT9XX). Save both files in `micro/input_data/`. Keep the ZIP intact.

| Download | Local filename | MD5 for the reference run |
|---|---|---|
| Original CSV of `survey_data.tab` | `survey_data.csv` | `38734cca5721ed0e4241a115a471bb5f` |
| 220 reviewed transcripts | `transcripts.zip` or `transcripts-220-reviewed.zip` | `0dc0e8241f0fe9af51c0cdad22a087a5` |

### 3. Check access before spending money

**Notebooks 02–05 send study material to hosted services.** Confirm that the data terms permit your endpoint. Use a private `.env` in the repository root or set these shell variables.

```dotenv
AZURE_OPENAI_BASE_URL=https://YOUR-RESOURCE.services.ai.azure.com/models
AZURE_OPENAI_API_KEY=YOUR-KEY
MICRO_WORKERS=12
```

Azure must serve `gpt-oss-120b` for processing, `embed-v-4-0` for embeddings and your chosen [respondent deployments](scripts/07_auxiliary/model_sizes.csv). Set `AZURE_EMBEDDINGS_API_KEY` if the embedding key differs. Lower `MICRO_WORKERS` to fit your quota.

Try a **fictional respondent** first. This paid check exercises both survey rounds and a two-question interview without reading study data. Omit the names to test all 13 deployments. Add `--language English` for the English check.

```bash
python micro/scripts/04_auxiliary/check_models.py gpt-oss-120b grok-4-1-fast-reasoning mistral-small-2503
```

### 4. Run in stages or use the one-command route above

For a first replication, pause after extraction to inspect the guides for clues to the voter’s answer.

```bash
python micro/run.py --end 2
# Inspect micro/processed_data/interview_guides.csv alongside the source passages.
MICRO_MODELS=all python micro/run.py --start 3
```

To use a subset, replace `all` with comma-separated deployment names. The reference simulation alone took about **3 hours 10 minutes** with 12 workers. Actual time and cost depend on the deployments, quotas and interview lengths. [Preview a smaller sample or recover an interrupted run](docs/methods.md#running-and-restarting).

## Follow one interview

Imagine a 42-year-old woman in Utrecht with a university degree who voted D66 in 2025. Those five profile fields, the dates and the language set the scene. The model must decide for itself how it would vote today.

```mermaid
flowchart TD
    A["01 · Match survey and transcript"] --> B["02 · Find the voting discussion and identify speakers"]
    B --> C["03 · Embed the human replies"]
    A --> P["Five profile fields"]
    B --> G["Interview guide"]
    P --> D["04 · Simulate one respondent"]
    G --> D
    D --> E["05 · Embed the simulated replies"]
    C --> F["06–07 · Compare explanations"]
    E --> F
    D --> H["08 · Compare survey answers"]
    A -->|"Human survey answers"| H
```

| Inside notebook 04 | What the respondent sees | What we save |
|---|---|---|
| **Before** | Profile and dates | Turnout likelihood, then party choice |
| **Interview** | Fresh history, one question at a time, earlier spoken turns | Replies and the interviewer’s decisions to keep, adapt or skip |
| **After** | Profile, dates and the spoken interview | The same two items again |

Both surveys use the voter’s **survey language**. The conversation follows the **interview language**, which can differ. The questions follow the codebook. The fielded questionnaire used longer turnout instructions and expanded some party labels. [See the prompts, memory rules and checks](docs/methods.md#what-the-model-sees).

## Read the results

The figures below come from run `20261220T161313405735Z`. The two questions lead to different conclusions about the same models.

### How well did models predict turnout likelihood and party choice compared with past vote? · §2.1.1

After the interview, **GPT-5.6 Sol** had the largest observed advantage over past vote for turnout likelihood, and **Grok 4.6** had the largest for party choice. The first figure ranks models by this difference (Post Δα).

| Outcome | Model | Matched respondents | Post-interview α | Past-vote α | Post Δα | Paired 95% bootstrap interval for Δα |
|---|---|---:|---:|---:|---:|---:|
| Turnout likelihood | GPT-5.6 Sol | 189 | 0.5370 | 0.4678 | +0.0692 | −0.0712 to +0.1961 |
| Party choice | Grok 4.6 | 153 | 0.7432 | 0.7282 | +0.0150 | 0.0000 to +0.0381 |

Both intervals include zero, so neither comparison rules out equal agreement with the benchmark.

**Why does Mistral Large 3 appear to lead on party choice?** The second figure shows agreement on each model’s own sample. Missing or unusable predictions mean that the models cover different respondents. Party choice was easier to predict from the 2025 vote among the 141 respondents scored for Mistral Large 3 (past-vote α = 0.7854) than among the 153 scored for Grok 4.6 (0.7282). The black ticks in the figure show these sample-specific benchmarks.

**On the 134 respondents scored for both models, the apparent lead disappears.** Mistral Large 3 and Grok 4.6 each achieved a post-interview α of **0.7889**, compared with **0.7797** for past vote. Comparing their separate samples (0.7939 versus 0.7432) would confound model performance with differences in who was scored.

The curves and violins below show smoothed distributions from 10,000 paired bootstrap samples of respondents. Each distribution is scaled to its own peak.

[![Pre- and post-interview distributions of agreement relative to past vote for turnout likelihood and party choice](docs/survey_alpha_vs_past_vote_densities.png)](docs/survey_alpha_vs_past_vote_densities.pdf)

**Agreement relative to past vote.** Open circles show pre-interview estimates and filled squares show post-interview estimates. Each point gives the model’s Krippendorff’s α minus the past-vote α. Values to the right of zero favour the model. **Post Δα** gives the filled square’s position relative to zero. The horizontal distance from the circle to the square shows how much agreement changed after the interview. Each panel ranks models by Post Δα and uses its own horizontal scale.

[![Violin plots of turnout and party agreement by model knowledge cutoff before and after the interview](docs/survey_alpha_by_cutoff_violins.png)](docs/survey_alpha_by_cutoff_violins.pdf)

**Agreement by knowledge cutoff.** Points show observed Krippendorff’s α for turnout likelihood (top) and party choice (bottom), before (left) and after (right) the interview. Wider sections of each violin indicate more frequent bootstrap estimates. Black ticks show past-vote agreement for the same respondents. Shading marks the 12 interview days. The horizontal axis expands 2026 to separate recent cutoffs.

[![Bootstrap violins of model agreement minus past-vote agreement by knowledge cutoff for turnout likelihood and party choice](docs/survey_alpha_delta_by_cutoff_violins.png)](docs/survey_alpha_delta_by_cutoff_violins.pdf)

**Agreement relative to past vote by knowledge cutoff.** Points show model α minus past-vote α for the same respondents before (left) and after (right) the interview. Values above the dashed zero line favour the model. Violins show the paired bootstrap distributions for turnout likelihood (top) and party choice (bottom). Solid curves show descriptive natural cubic spline fits across the 13 models. The horizontal axis uses a continuous calendar scale, with shading marking the 12 interview days.

In both cutoff figures, filled circles mark dates reported by providers or specified in system prompts, open circles mark third-party estimates, and open diamonds mark proxy dates. Kimi K3.1 Pro’s cutoff could fall on either side of the interview period. Nearby points are offset in date order for readability.

### Did it give similar reasons? · §3.1.1

Here **lower** is closer. Mean normalised angular distance (MNAD) compares each simulated respondent’s replies with the matched human replies. The model with the lowest observed distance differed by interview language.

| Interview language | Closest model | Matched pairs | MNAD (95% bootstrap interval) |
|---|---|---:|---|
| Dutch | Grok 4.6 | 70 | 0.2700 (0.2645–0.2757) |
| English | Mistral Medium 3.5 | 121 | 0.2855 (0.2771–0.2943) |

[![Shared PCA projection with human and simulated groups and separate English and Dutch MNAD rankings with 95% intervals](docs/reasoning_pca.png)](docs/reasoning_pca.png)

The contours show where responses concentrate. The tables use all 1,536 embedding dimensions. The two plotted components capture only 11.6% of the variation, so read distances from the tables. Different people answered in each language. The split alone cannot establish a language effect.

### How many interviews made it through?

| Reference checkpoint | Count | What changed |
|---|---:|---|
| Matched survey and transcript | 214 | One-to-one links after [matching checks](docs/methods.md#matching-and-extraction) |
| Human reply vectors | 204 | 10 profiles lacked usable respondent text |
| Profiles with guides | 199 | 76 Dutch and 123 English interviews |
| Eligible simulations | 2,587 | 199 profiles × 13 models |
| Completed simulations | **2,533** | 961 Dutch and 1,572 English, with 54 failed attempts |

Each model contributes every available match (186–199). Survey items can have fewer usable answers. Check `n` before comparing estimates. [How we score responses and calculate intervals](docs/methods.md#estimates-and-uncertainty).

## Find the files

Notebook 04 creates `output_data/simulations/<run_id>/` under `micro/`. **05–08 select the newest run by default.** To reproduce an older run, set `run_id` in each relevant notebook and restore its matching human vectors.

| Notebook | Main outputs | Location under `micro/` |
|---|---|---|
| [01 · Match](scripts/01_prepare_survey.ipynb) | Clean survey, matched ZIP, decision log | `processed_data/` |
| [02 · Extract](scripts/02_extract_vote_intentions.ipynb) | `vote_intention_extracted.csv`, `interview_guides.csv`, checkpoints | `processed_data/` |
| [03 · Embed humans](scripts/03_embed_human_exchanges.ipynb) | `human_exchanges_embeddings.npy` and `human_exchanges_metadata.csv` | `output_data/` |
| [04 · Simulate](scripts/04_simulate_interview.ipynb) | `interviews.csv`, `turns.csv`, `language_checks.csv`, `run_status.csv` | Run folder |
| [05 · Embed simulations](scripts/05_embed_synthetic_answers.ipynb) | `synthetic_exchanges_embeddings.npy` and `synthetic_exchanges_metadata.csv` | Run folder |
| [06 · Measure distance](scripts/06_angular_distance.ipynb) | Pair distances, pooled and language-specific means | Run folder |
| [07 · Plot distance](scripts/07_plot_semantic_distance.ipynb) | PCA and model-size figures | `output_plots/<run_id>/` |
| [08 · Measure agreement](scripts/08_survey_agreement.ipynb) | Agreement, changes and benchmark CSVs, three figures | Run folder and plot folder |

Figures are available as **PDF** for print and **PNG** for preview. The [file and methods reference](docs/methods.md#results-index) maps each figure to its estimates and explains the audit fields.
