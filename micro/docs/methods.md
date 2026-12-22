# Replication methods and checks

[Back to the replication guide](../README.md) · [Matching](#matching-and-extraction) · [Simulation](#what-the-model-sees) · [Scoring](#estimates-and-uncertainty) · [Files](#results-index)

## Running and restarting

[The runner](../run.py) opens a fresh Python kernel for each numbered notebook. It leaves notebook outputs on disk only where the code explicitly saves them. The bounds `--start` and `--end` are inclusive.

| Situation | Action |
|---|---|
| Clean replication | Use a fresh working directory with the original inputs. Archive any previous processed files and outputs together before starting. The two `old_*` notebooks can overwrite current files. |
| Smaller trial | Set `limit = 30` in 02–04 and `limit=30` in the `analysis_paths` calls in 05–08. Leave `n_interviews = None` in 04. Preview inputs and human vectors use the suffix `_first_30`. Restore all limits to `None` for the full sample. |
| Choose deployments | In Bash, prefix the runner with `MICRO_MODELS=gpt-oss-120b,grok-4.6` for a subset or `MICRO_MODELS=all` for the [full list](../scripts/07_auxiliary/model_sizes.csv). Unset it for the three defaults shown in the [compatibility check](../README.md#3-check-access-before-spending-money). |
| 02 stopped | Rerun `python micro/run.py --start 2 --end 2`. [The request cache](../scripts/02_auxiliary/interview_api.py) reuses matching successful JSON responses in `processed_data/checkpoints/`. Changing text, prompts, schema or deployment can trigger new charges. |
| 03 or 05 stopped | Rerunning the notebook makes fresh embedding requests. Confirm the selected run and matching human metadata first. |
| 04 stopped | Keep the partial directory. Rerunning the simulation cell starts a new UTC-stamped run and can repeat all paid calls. It does not resume incomplete participants. |
| Plots look incomplete | Check `run_id`, preview limits and the number of status rows per model. The latest directory can be an interrupted run. For the full study expect 214 rows per model, including failures. |

The [fictional check](../scripts/04_auxiliary/check_models.py) exits nonzero if any deployment fails. It uses the same [survey and interview sequence](../scripts/04_auxiliary/respondent.py) as 04. It does not test the embedding endpoint. In 04, the longest **guides** start first. Workers run different participants concurrently and preserve turn order within each interview.

## Matching and extraction

### From the original files to 214 unique links

| Step in 01 | Decision | Audit trail |
|---|---|---|
| Survey | Remove four administrative entries from 276 rows and apply nine codebook corrections. | `survey_data_clean.csv` retains original row and audio identifiers. |
| Ambiguous recordings | Five codes each match two responses. Exclude all ten responses and five recordings as possible joint interviews. | `possible_joint_interview` in `transcript_match_review.csv` |
| Remaining 262 rows | 213 unique links, 47 without candidates and two sharing one code. Age and interview language resolve the last link. Voting answers play no role. | The review log records the inference. |
| Working archive | Include 214 matched files. One other recording has no survey response after cleaning. | `matched_transcripts.zip` leaves the original ZIP intact. |

### Which words count as an explanation?

Notebook 02 uses `gpt-oss-120b` at temperature zero with strict structured output. It sees numbered transcript lines without survey fields. It looks for turnout, party choice, uncertainty, alternatives, abstention and reasons. A voter saying that polls do **not** affect their decision supplies evidence. Merely watching polls does not.

| Pass | Procedure | Fields to inspect |
|---|---|---|
| Select | Scan the transcript, then revisit omitted lines with adjacent context. Copy selected passages verbatim in source order. | `vote_passages` uses one-based inclusive ranges. `vote_found` includes volunteered answers. Initial confidence and question flags describe pass one. `vote_review` and its reason cover both passes. |
| [Build a guide](../scripts/02_auxiliary/interview_guide.py) | Preserve reusable questions. Rewrite fragments and remove clues to the human choice. A second call can edit or omit questions while preserving order. | `source_line` through `source_end`, `wording`, `guide_review`, `exchange_review`. Verbatim matching ignores speaker tags and whitespace. All rewrites get flagged. |
| [Identify speakers](../scripts/02_auxiliary/speaker_roles.py) | Classify lines with context, revisit likely questions and disagreements, then adjudicate outstanding conflicts. | `respondent_lines`, `interviewer_lines` and `uncertain_lines` partition the exchange. Check `rechecked_lines`, `disputed_lines`, `role_changes` and `mixed_lines`. |

For disputed lines the final pass hides tags and earlier predictions, shows up to four neighbouring lines on either side and labels sentence fragments. A whole line enters the answer only if every fragment belongs to the respondent. Mixed and unresolved lines stay in `vote_exchange` only. `vote_question` and `vote_answer` separate known speakers. `speaker_review` flags unresolved lines or empty answers. Clear replies still count. The reference run used no manual relabelling.

Inspect the guide against its source. For example, “Why D66 rather than Volt?” can reveal the original choice. A reusable alternative is “What makes you prefer that party over the others you considered?” Wording can still influence replies. Volunteered reasons may have no corresponding question.

Malformed extraction ranges and invalid guide spans allow up to two corrections. Check `vote_intention_progress.csv` during processing. Finish the speaker cell before using the merged extract.

## What the model sees

The [interview prompt](../scripts/04_auxiliary/simulate_interview.py) places the respondent in a face-to-face interview with University of Amsterdam students. The profile contains `age`, `gender`, `municipality`, `education` and `past_vote`. The final eight digits of the corrected audio code supply the interview date (DDMMYYYY). “Today” means that date. Past vote refers to 29 October 2025.

| Role | Information and settings |
|---|---|
| Respondent | Receives one question at a time and its own spoken history. The interview starts afresh after the first survey. Human answers, identifiers, review notes and future turns stay out. Temperature is 0.7 except for Astra and Sol, which use provider defaults recorded as blank. |
| Interviewer | GPT-OSS-120B at zero starts with the scheduled opening. For follow-ups it sees the spoken exchange and next question. It keeps, skips or adapts the question. A separate wording call preserves topic, timing, language and scale. |
| Language checker | GPT-OSS-120B infers Dutch or English from human reply text alone. It checks each spoken turn. Identical texts can reuse a verdict. A fresh review checks mismatches without seeing the first verdict. Neutral answers such as party names can pass. |
| [Survey](../scripts/04_auxiliary/vote_survey.py) | Both rounds use the original survey language. Turnout runs from 1 to 10 with a refusal option. The party item sees that answer and allows abstention, blank, write-in, uncertainty or refusal alongside the listed parties. Only the second round sees the spoken interview. |

Each survey round uses two JSON requests. Mistral Small 2503 uses JSON object mode with local validation and up to three attempts for malformed responses. Other listed deployments use a strict schema. Spoken replies are plain text. The model receives no human survey outcome. The code joins those answers locally after both rounds.

### Audit one simulated interview

Use `model` and `transcript_file` as the key. Include `turn` for individual exchanges.

| File | What to check |
|---|---|
| `run_status.csv` | One outcome per planned pair. Missing text, guide or language can affect every model. A failed simulation remains missing. |
| `interviews.csv` | Compare `human_`, `pre_` and `post_` survey fields. `human_party_raw` preserves the export label. Compare both full exchanges with the respondent-only answer columns. |
| `turns.csv` | Compare planned and spoken wording, action and attempt counts. Skips have empty speech fields. Up to four question attempts and six reply attempts. A confirmed language mismatch permits at most three further tries within those limits. |
| `language_checks.csv` | Inspect verdicts by role, turn and attempt. Human checks use turn zero and an empty model field. Rejected drafts remain in this private log and stay out of memory. |

## Estimates and uncertainty

### Interview similarity

[Text preparation](../scripts/shared_auxiliary/exchange_text.py) verifies the human lines against the ZIP. Notebook 05 reconstructs simulated replies from accepted turns and verifies both answer columns. Speaker labels, surrounding whitespace and empty lines are removed. Original language, hesitations, repetitions, transcription errors and model-generated stage directions remain.

[The embedding helper](../scripts/shared_auxiliary/embed_answers.py) sends up to 32 separate texts per request to `embed-v-4-0`. One human vector is reused across models. Each completed simulation has its own vector. `embedding_row` indexes the corresponding float32 array. Interviewer questions and survey responses stay out.

For each matched pair, normalise both vectors to unit length. Compute the distance as `arccos(clip(dot(human, model), -1, 1)) / π`. Identical directions score 0, perpendicular directions 0.5 and opposite directions 1. Average the individual distances to get MNAD.

The PCA centres the pooled unit vectors, counting each represented human once. Each language uses the same projection. Black contours show humans and coloured contours show models. Each encloses 80% of estimated probability under a Gaussian kernel density estimate with Scott’s bandwidth. Lines connect projected means. Use the full-dimensional MNAD table for matched comparisons.

### Survey agreement

Krippendorff’s α equals one minus observed disagreement divided by expected disagreement. Expected disagreement uses pooled responses sampled without replacement.

| Item | Disagreement | Past-vote prediction |
|---|---|---|
| Turnout | Squared difference on the original 1–10 scale. Expected disagreement is twice the pooled sample variance. | Assign 10 to voters and 1 to nonvoters. Exclude ineligible and unknown cases. A missing party alone does not exclude a voter. |
| Party | Nominal mismatch. Map languages by option position and normalise case and spaces in write-ins. Preserve blank ballots and abstention as distinct choices. | Repeat the previous party, blank ballot or abstention when known. |

Exclude empty, unknown and refused answers per item. For each model and item, keep respondents with usable human, past-vote, pre-interview and post-interview answers. Estimate all three α values and their differences on those same respondents using the same bootstrap draws. Samples can vary across models, so each model has its own past-vote benchmark. Rankings can reflect differences in sample composition.

### What the intervals cover

Both analyses use 10,000 bootstrap samples with replacement and seed `20261220`. Resample respondents within each model and, for language estimates, within each language. Paired comparisons reuse the same draws on both sides. The 2.5th and 97.5th percentiles give pointwise 95% intervals. MNAD needs at least two pairs for an interval. Zero expected disagreement makes α undefined. `valid_bootstraps` counts usable draws.

These intervals describe sampling variation conditional on the saved generations. They omit variation from repeating model calls. Adjacent ranks alone do not establish a difference.

## Results index

All CSVs below live in `output_data/simulations/<run_id>/`. Each figure stem corresponds to a PDF and PNG in `output_plots/<run_id>/`.

| Estimate files | Figure stems | Reading the figure |
|---|---|---|
| `angular_distances.csv`, `mean_angular_distances.csv` | `reasoning_pca_pooled`, `distance_by_model_size` | One distance per completed pair, then means by model |
| `mean_angular_distances_by_language.csv` | `reasoning_pca`, `reasoning_pca_dutch`, `reasoning_pca_english`, `distance_by_model_size_by_language` | Rank by unrounded MNAD within interview language |
| `survey_alpha.csv`, `survey_alpha_past_vote.csv` | `survey_alpha`, `survey_alpha_by_size`, `survey_alpha_by_cutoff` | Post-interview party α determines row order. The size panels use a log scale. |
| `survey_alpha_changes.csv` | `survey_alpha_changes` | Same order. Positive values mean improved agreement on paired observations. Each outcome uses its own horizontal scale. |
| `survey_alpha_vs_past_vote.csv` | `survey_alpha_vs_past_vote`, `survey_alpha_delta_by_cutoff` | Each panel ranks models by post-interview gain over past vote for that outcome. The cutoff plot adds a descriptive natural cubic spline. |

[Parameter counts and sources](../scripts/07_auxiliary/model_sizes.csv) distinguish published sizes from estimates (open symbols). Grok 4.1 Fast uses 500B with an alternative 400B estimate. Astra uses a low-confidence family proxy. Family lines connect observations by size. Tied sizes are offset slightly. These points alone cannot establish a scaling law.
