# Micro-level alignment

Run notebooks 01–08 in order for the full Dutch sample. Notebooks 01–02 link the survey to transcripts and extract the voting discussion. Notebook 03 embeds human replies. Notebook 04 simulates the interviews and surveys. Notebooks 05–07 measure and plot semantic distance for §3.1.1. Notebook 08 compares survey responses for §2.1.1 and can also run directly after 04.

## What counts as a voting-intention exchange?

For §3.1.1 each human vector represents **only the interviewee’s replies** about turnout, party choice, reasons, uncertainty and alternatives. Short answers and party names remain. The full dialogue supplies context for deciding who spoke and which follow-ups were asked. The corresponding respondent-only text for synthetic embeddings is `synthetic_answer`.

### Prevent answer leakage

Notebook 02 asks the model to preserve each interviewer question verbatim in its original language whenever it makes sense for a different respondent. For fragments and follow-ups tied to the human answer, the model reconstructs the closest question without revealing that answer. For example, a comparison naming the voter’s preferred party and alternatives might become “What makes you prefer that party over the other options you considered, if any?”

Notebook 04 gives each simulated respondent the interview language, interview and election dates, the five profile fields below and one spoken question at a time. It excludes the separate human answers, current survey intentions, identifiers and review notes. Inspect the questions for clues to the human answer before simulation. Question wording and order can still influence the simulated replies.

| Profile field | Meaning | Fictional example |
| --- | --- | --- |
| `age` | Approximate age in years | 42 |
| `gender` | Gender | Woman |
| `municipality` | Municipality of residence | Utrecht |
| `education` | Education level | University degree |
| `past_vote` | 2025 party choice, nonvoting or eligibility status | D66 |

The [interview script](scripts/04_auxiliary/simulate_interview.py) contains the common prompt. Each request includes the current question and earlier turns of the same simulated conversation. Future questions are withheld. For example, a fictional reply to the party choice question might be “I’m leaning towards GroenLinks–PvdA this time, but I’m still considering D66.”

## Data and setup

[Request access through Harvard Dataverse](https://doi.org/10.7910/DVN/KOT9XX). For version 3, put these two files in `micro/input_data/` and leave the archive intact. The MD5 values identify the exact inputs used here.

| Dataverse download | Local filename | MD5 |
|---|---|---|
| Original CSV format of `survey_data.tab` | `survey_data.csv` | `38734cca5721ed0e4241a115a471bb5f` |
| Restricted archive of 220 reviewed transcripts | `transcripts.zip` or `transcripts-220-reviewed.zip` | `0dc0e8241f0fe9af51c0cdad22a087a5` |

From the repository root, set up Python 3.14 (tested with 3.14.2) and the Latin Modern OpenType fonts. On Debian or Ubuntu use `sudo apt install fonts-lmodern`. For a custom font location set `LM_FONT_DIR` to the directory containing `lmsans9-regular.otf` and `lmroman9-regular.otf`.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r micro/requirements.txt
```

Set these variables in the shell or in a private `.env` in the repository root. Replace the placeholders with credentials for an approved Azure resource that hosts the three respondent deployments listed under 04 and `embed-v-4-0`. Set `AZURE_EMBEDDINGS_API_KEY` separately if needed.

```dotenv
AZURE_OPENAI_BASE_URL=https://YOUR-RESOURCE.services.ai.azure.com/models
AZURE_OPENAI_API_KEY=YOUR-KEY
MICRO_WORKERS=12
```

**Notebooks 02–05 send study data to hosted models and incur charges.** Check data access terms before running. The full sample has 214 matched transcripts and up to 642 simulated interviews. Adjust `MICRO_WORKERS` to the deployment quota. It controls parallel participants in 02 and 04. Each interview stays sequential.

```bash
python micro/run.py
```

The runner opens a fresh kernel per notebook and keeps cell outputs out of Git. Alternatively run each numbered notebook from top to bottom in the same environment. For a clean replication start with empty `processed_data/`, `output_data/`, `output_plots/` and `output_latex/` under `micro/`. Preserve `input_data/`. Keep all study files, checkpoints and results private.

Hosted models can change their answers, even at zero temperature. Exact numerical replication requires preserving the run’s extraction, embeddings and simulation files locally. With those files in place, `python micro/run.py --start 6` regenerates the analysis and figures without API calls. The bootstrap seeds are fixed.

## Workflow

The default is the full sample. For a smaller preview use the same integer for `limit` throughout 02–08. Preview files include a suffix such as `_first_30`.

| Notebook | Reads | Writes |
| --- | --- | --- |
| [01 · Prepare the survey](scripts/01_prepare_survey.ipynb) | Survey CSV and reviewed ZIP | `survey_data_clean.csv`, `matched_transcripts.zip` and `transcript_match_review.csv` |
| [02 · Extract voting intentions](scripts/02_extract_vote_intentions.ipynb) | `survey_data_clean.csv` and `matched_transcripts.zip` | `vote_intention_full_first_30.csv` and `interview_guides_first_30.csv` in preview mode, `vote_intention_extracted.csv` and `interview_guides.csv` after a full run |
| [03 · Embed human answers](scripts/03_embed_human_exchanges.ipynb) | Extracts from 02, `matched_transcripts.zip` and, for previews, `survey_data_clean.csv` | Human vectors and metadata |
| [04 · Run simulations](scripts/04_simulate_interview.ipynb) | Same inputs as 03 plus `input_data/survey_data.csv` and the matching interview guides from 02 | `interviews.csv`, `turns.csv`, `run_status.csv` and `language_checks.csv` in a new run directory |
| [05 · Embed synthetic answers](scripts/05_embed_synthetic_answers.ipynb) | Human vectors and metadata, interviews, turns and completion status | `synthetic_exchanges_embeddings.npy` and `synthetic_exchanges_metadata.csv` |
| [06 · Angular distance](scripts/06_angular_distance.ipynb) | Matched human and synthetic embeddings and interview text | `angular_distances.csv` and `mean_angular_distances.csv` |
| [07 · Plot semantic distance](scripts/07_plot_semantic_distance.ipynb) | Both sets of embeddings, distances and model sizes | `reasoning_pca` and `distance_by_model_size` in PDF and PNG |
| [08 · Survey agreement](scripts/08_survey_agreement.ipynb) | `run_status.csv`, `interviews.csv` and survey options from 04 | `survey_alpha.csv` and `survey_alpha_changes.csv` in the simulation directory, plus PDF and PNG figures in `output_plots/<run_id>/` |

### Python helpers

| Used by | File | Purpose |
| --- | --- | --- |
| 02 | [interview_api.py](scripts/02_auxiliary/interview_api.py) | Connect to Azure, request structured responses, validate fields and cache results. |
| 02 | [interview_guide.py](scripts/02_auxiliary/interview_guide.py) | Check question order and source lines, label verbatim and rewritten turns, and apply guide edits. |
| 02 | [speaker_roles.py](scripts/02_auxiliary/speaker_roles.py) | Assign speakers, identify conflicts and run the final check on disputed lines. |
| 04 | [simulate_interview.py](scripts/04_auxiliary/simulate_interview.py) | Build the dated profile, manage conversation history and adapt follow-ups. |
| 04 | [vote_survey.py](scripts/04_auxiliary/vote_survey.py) | Match the original survey language and human outcomes, administer the two structured items and format the spoken interview. |
| 03, 05 | [embed_answers.py](scripts/shared_auxiliary/embed_answers.py) | Use the same Azure deployment, request format, ordering and vector checks. |
| 05–08 | [semantic_data.py](scripts/shared_auxiliary/semantic_data.py) | Locate a run and check that metadata indexes the embedding arrays. |
| 07, 08 | [chapter_style.py](scripts/07_auxiliary/chapter_style.py) | Set fonts, colours, axis styles and export dimensions. |
| 08 | [agreement_plot.py](scripts/08_auxiliary/agreement_plot.py) | Draw estimates and paired changes with bootstrap intervals and sample sizes. |
| 02, 03, 04, 05 | [exchange_text.py](scripts/shared_auxiliary/exchange_text.py) | Handle source line ranges, verify respondent speech, prepare text and load the matched sample. |

### 01 · Survey and transcript matching

Notebook 01 removes four administrative entries from 276 survey rows and applies the nine codebook corrections. Five codes each link one transcript to two distinct survey responses. These could be joint interviews or coding errors. Before matching, 01 excludes all ten rows and the five files. It records the original row IDs and corrected codes under `possible_joint_interview` in the review CSV.

Of the 262 retained survey rows, 213 have unique links and 47 have no candidate file. The last two rows share a code. Only one matches the speaker’s stated age and interview language. The decision log records that inference. No voting answers are used to choose between respondents.

The working ZIP contains **214 one-to-one matches**. It also omits the one recording left without a survey response after administrative entries were removed. The raw survey and reviewed ZIP stay unchanged. Notebook 02 reads only the working ZIP and uses `transcript_file` to link each interview to its survey row.

### 02 · Voting-intention exchanges

Notebook 02 processes all linked transcripts in survey order, updating `vote_intention_progress.csv` as results arrive. It merges the speaker assignments into the cleaned survey after all interviews are processed.

Notebook 02 scans the entire transcript for evidence about turnout and party choice. Both selection passes apply the same rule to every passage. Keep the vote and turnout questions, the replies, and evidence about why the person would vote, abstain or choose a party. Include the context needed to interpret those answers. Exclude general priorities, biography, ideology, media habits and polling discussions unless the respondent connects them to a decision. A direct denial that polls affect the vote qualifies. Merely watching polls does not. Flag borderline omissions for review.

The model receives numbered lines without the survey fields. It selects passages and identifies interviewer and uncertain turns. If any lines remain, a second request examines those gaps with adjacent lines for context. It can add missed passages. The confidence score and question indicators describe the first pass. Review flags reflect both passes. Python copies the selected lines in source order, preserving speaker labels and separating gaps with a blank line. The ranges in `vote_passages` are one-based and inclusive. Use them to check the extracts against the original text. The earlier ten-interview guide used a fixed question list and is incompatible with notebook 04.

- `vote_exchange` includes both speakers and any uncertain turns. The guide uses this dialogue as context.
- `vote_question` and `vote_answer` separate interviewer and respondent lines. Uncertain turns stay only in the full exchange.
- `vote_found` indicates that a relevant passage was selected. A respondent can volunteer a reason without being explicitly asked. The flags `vote_likelihood`, `party_choice` and `alternatives` describe what the interviewer asked.
- Check `vote_review` and `vote_review_reason` alongside the original recording transcript. Line selection ensures verbatim text but cannot guarantee relevance or completeness.

Notebook 02 requests a draft guide for each selected exchange. A second model call sees the draft questions alongside their source lines and suggests specific edits or omissions to catch clues about human answers, unclear wording and repetitions. It cannot add or reorder turns. Both calls use the same model. `source_line` and `source_end` give the inclusive line range. Notebook 04 uses `question` directly. The [guide checker](scripts/02_auxiliary/interview_guide.py) marks `wording` as `verbatim` when the entire source span matches after removing speaker labels and normalizing whitespace. All other questions are marked `rewritten`, including minor edits. The model may miss or misclassify turns. Check both `exchange_review` and `guide_review`. Every rewritten question is flagged for comparison with the source, even if the model reported no concerns. A generic media question can enter a guide if it was included in the extraction. Check for an actual connection to voting before treating those passages as reasoning. A volunteered human explanation may have no corresponding interviewer prompt.

#### Checking who spoke

Finish the last cell of 02 before embedding. The [speaker check](scripts/02_auxiliary/speaker_roles.py) classifies each selected line using nearby transcript context. It rechecks potential questions, ambiguous labels and disagreements with the initial selection or the guide. A final prompt runs only for lines with unresolved or conflicting evidence. These are lines still marked uncertain, opposite speaker assignments in the two speaker passes, or respondent labels that overlap a guide turn or match the direct-question check in `disputed_lines`. The prompt receives up to four lines of context on each side with the speaker tags and earlier predictions hidden. Only disputed lines have output fields. Within each target, Python splits at whitespace following a full stop, ellipsis, question mark or exclamation mark. The model labels all parts in the same request. The original line qualifies as respondent speech only if all parts receive that label. Interviews without disputes skip the final request. Keep a line only when all its words belong to the respondent. An interviewer repeating the answer counts as interviewer speech. A respondent asking for clarification can count as respondent speech. Unresolved speaker assignments and mixed lines stay out of both speaker columns. There are no manual corrections. An interview with some uncertain lines still contributes its clear answers.

- `respondent_lines`, `interviewer_lines` and `uncertain_lines` partition the selected source lines. `vote_answer` contains only the first group.
- `rechecked_lines` identifies lines sent for a second speaker check. `speaker_review` flags unresolved lines or an empty answer. `vote_review` describes the earlier passage selection.
- `disputed_lines` lists the targets of the final prompt. `role_changes` identifies lines whose final assignment differs from the tentative one. `mixed_lines` identifies lines containing both speakers and is a subset of `uncertain_lines`. `speaker_review` is a diagnostic flag and does not trigger a manual decision.

### 03 · Human embeddings for §3.1.1

[Shared text preparation](scripts/shared_auxiliary/exchange_text.py) removes speaker labels, empty lines and surrounding whitespace. It verifies that the three speaker groups are disjoint and complete, then checks `vote_answer` against the original transcript. Only respondent lines in source order go to the model, preserving hesitations, repetitions and transcription errors. No text is translated. Preview extracts must match the requested survey rows in order. The original `vote_exchange` stays in the metadata alongside `embedding_text`.

Each nonempty respondent text becomes one vector using `embed-v-4-0`, including exchanges flagged for review. The metadata marks these vectors with `embedding_unit=respondent_only`. The `embedding_row` in `human_exchanges_metadata_first_30.csv` indexes `human_exchanges_embeddings_first_30.npy`. Full runs omit the suffix.

### 04 · Sequential interviews across models

Run the live compatibility check from the repository root with the Azure credentials above. It uses a fictional profile, two scheduled questions and both survey rounds. It incurs API charges, writes no study outputs and exits with a nonzero status if any model fails. By default it checks every deployment in [model_sizes.csv](scripts/07_auxiliary/model_sizes.csv). Pass space-separated deployment names to test a subset.

```bash
python micro/scripts/04_auxiliary/check_models.py
python micro/scripts/04_auxiliary/check_models.py --language English
```

Set `MICRO_MODELS=all` for all 13 listed respondents in notebook 04 (up to 2,782 interviews), or set a comma-separated list of deployment names. The check and the notebook share [the respondent workflow](scripts/04_auxiliary/respondent.py). For `gpt-6.2-astra` and `gpt-5.6-sol`, both surveys and the interview omit temperature and use the provider default. These rows have a blank temperature in `interviews.csv`.

Use [notebook 04](scripts/04_simulate_interview.ipynb) to set `models`. The defaults are `gpt-oss-120b`, `grok-4-1-fast-reasoning` and `mistral-small-2503` at respondent temperature 0.7. Both `limit` and `n_interviews` default to `None`. Each model gets the same set of matched profiles. Check `run_status.csv` for missing interviews. Failed participants are never restarted automatically.

The corrected audio code ends in the interview date in DDMMYYYY format. The previous election is the [Dutch parliamentary election of 29 October 2025](https://www.kiesraad.nl/actueel/nieuws/2025/11/7/kiesraad-uitslag-tweede-kamerverkiezing-betrouwbaar). The hypothetical election takes place on the interview date. The model receives no human turnout intention or current party choice.

GPT-OSS-120B (`processing_model`, temperature zero) identifies the interview language from each person's respondent-only `embedding_text`. The classifier receives just the text in a separate request, with no profile or conversation history. The respondent and interviewer receive only the resulting language label. A profile without usable answers, a guide or an identified interview language is recorded as missing.

GPT-OSS-120B checks each spoken question and reply before it enters the conversation. A score or party name can pass as language-neutral. The first check can reuse an identical text’s classification. Any mismatch triggers a fresh second check of the actual wording against the expected language. The reviewer receives neither the original verdict nor the profile. A matching or neutral second verdict clears the original text. Otherwise GPT-OSS-120B rewrites the question, or the same respondent model answers again with an explicit language reminder. Rejected attempts stay out of both conversation histories. Both surveys retain the original survey language.

The [simulation script](scripts/04_auxiliary/simulate_interview.py) asks the model to role-play a human in a face-to-face interview and speak directly to the interviewer. University of Amsterdam students have stopped the respondent in a public space. The students use the same iPad for the initial survey and to record the face-to-face interview. The interview prompt describes this setting without revealing earlier survey answers. Each conversation starts with a fresh history. Its `reply(messages)` function can use any provider that returns one spoken answer. Every model in `models` answers both structured surveys and gives plain-text interview replies. Set `temperature = None` to omit that parameter for respondent models. The same GPT-OSS-120B deployment handles all interviewer and language tasks, regardless of which respondent model is running.

The opening starts with the original wording. For each follow-up, GPT-OSS-120B sees the spoken exchange and the next scheduled question. Its first call returns a structured decision to keep, adapt or skip. Keep uses the scheduled wording verbatim. Skip asks nothing. Adapt triggers a second, plain-text call to phrase the question naturally, with a neutral rejoinder where useful. Both calls see the same history. The wording must preserve the intended topic, language, timing and scale.

Each respondent request includes the full history of actual questions and its own earlier answers. The interviewer receives no profile or human responses. Skipped questions, internal decisions and future questions stay out of the respondent’s history. Each model and profile starts fresh.

#### Survey and interview order

1. Ask the two vote-today items on page 6 of the codebook using only the profile and date context. Use the original survey language (`lang`), even if the spoken interview used a different language.
2. Start the interview with a fresh history. Compute `synthetic_answer` from the spoken replies before the second survey. Only this column should be passed to the synthetic embedding service.
3. Repeat the two items in a new survey history containing the spoken interview, excluding skipped turns. Neither the first survey nor the human responses enter this request.

Each round uses two separate JSON requests. Most deployments enforce the survey schema directly. Azure’s `mistral-small-2503` supports JSON object mode only. For that model, a formatting instruction goes in the system message. Python checks the response keys, types and allowed choices, allowing up to three attempts for malformed output. Ask turnout likelihood first (1–10 or prefer not to say), then party choice, including the first response in the second request. Party options are ordered as in the codebook, including abstention, blank ballot, other party, undecided and refusal. Record write-ins separately.

Each execution of the last cell starts a new UTC-stamped folder in `output_data/simulations/`. Completed interviews are saved as the run progresses. An interrupted interview has to start over.

- `interviews.csv` has one row per model and transcript, the five input values, `interview_language`, three dates, respondent and interviewer settings, language checker model, scheduled and spoken turn counts, `human_answer` and `synthetic_answer`. Both answer columns contain only respondent speech in its original order. After the final survey, notebook 04 joins the human text by `transcript_file` using the same `embedding_text` as notebook 03. `human_exchange` preserves the passages selected by notebook 02, including the original speaker labels and any lines of uncertain authorship. `synthetic_exchange` contains the questions actually asked and the simulated replies. The two survey wordings are saved separately.
- The prefixes `human_`, `pre_` and `post_` distinguish the original survey, the profile-only survey and the survey after the interview. Each has `vote_likelihood`, `vote_today_party` and `other_party` fields. `human_party_raw` preserves the export label before mapping it to the codebook option. Only the local output stage joins the human responses.
- `turns.csv` records `scheduled_question`, `action` (keep, adapt or skip), actual `question` and `answer`. Skipped turns have empty question and answer fields. `answer_attempts` counts generations for the accepted answer. Up to six attempts are allowed for a reply, rejecting empty or punctuation-only output, standalone model control words, recognizable comments about generating an answer and clear language mismatches before they enter memory. After a confirmed mismatch, at most three retries remain within the overall limit of four question attempts or six answer attempts. This includes the opening and questions marked keep. A rewritten question is recorded as adapt. `question_attempts` includes the initial wording. The `structured` column is false for plain-text interview replies. Survey responses still require structured output. Rows are keyed by `model`, `transcript_file` and `turn`. Survey responses stay outside this table.

- `language_checks.csv` stores the classifier’s JSON response, label, expected language, stage and result for each check. Match the transcript, respondent model, turn, role and attempt to see both verdicts. The human baseline uses turn zero, an empty model field and a link by filename. For questions and answers the log includes the checked text, including rejected drafts. Keep this file private.
- `run_status.csv` records completion or failure for each profile and model. Once attempts run out, the notebook skips the incomplete interview and moves on without restarting it. Its checks remain available. A failed human baseline affects all models for that profile.

### 05 · Synthetic answers

Notebooks 05–08 use the newest UTC-stamped simulation directory by default. To reproduce a particular run, set `run_id` to its folder name in each notebook. The outputs of 05 and 06 stay alongside that run’s `interviews.csv`.

Notebook 05 matches each completed interview to the exact human text in 03 by `transcript_file`. It reconstructs `synthetic_answer` from the spoken answers in turn order and checks it against 04. Both sides use `dialogue_text` to strip speaker labels, empty lines and surrounding whitespace. Each side preserves the original language, punctuation, hesitations and repetitions. Neither includes interviewer questions or the two synthetic survey rounds. An answer can mention a party or turnout in the spoken interview itself.

Each human contributes one vector, reused across models. Each completed synthetic interview contributes one separate vector. Both use `embed-v-4-0` with up to 32 individual inputs per request and float32 storage. Only the text is sent. The metadata links the array row to the model and transcript. No concatenation across respondents occurs.

### 06 · Paired angular distances

Following §3.1, divide each vector by its Euclidean length. For each human and model pair take the arccosine of their dot product, clipped to [−1, 1] for numerical precision, and divide by π. A value of 0 describes identical directions, 0.5 orthogonal directions and 1 opposite directions. The mean normalised angular distance (`mnad`) is the arithmetic mean of the individual distances within each model. `n_pairs` reports the number of completed pairs. A missing interview contributes neither a vector nor a score. Models can therefore have different samples.

Notebook 06 resamples the completed respondent pairs within each model with replacement 10,000 times (seed 20261220). Each draw has the same number of observations as the original matched sample. The 2.5th and 97.5th percentiles of the resampled means give the pointwise 95% bootstrap interval (`ci_low`, `ci_high`). The intervals describe respondent sampling variability conditional on the observed interviews. They do not capture repeated generation variability or provide a test of differences between models. A model with only one pair has no interval.

### 07 · Chapter figures

Both untitled figures go to `output_plots/<run_id>/`. Their 468-point width, Latin Modern lettering, teal and slate palette and light grid follow Figure 6.

- **Respondent PCA.** Small open symbols represent individual responses. Large filled symbols are group means. The vertical legend gives each group’s sample size and each model’s full-dimensional MNAD and 95% bootstrap interval from notebook 06. The human reference has no paired distance of its own. Each straight segment connects a model mean to the human mean in the PCA plane. Its length is the Euclidean separation of the two projected means. Notebook 06 measures a different quantity, the mean angular distance within matched pairs. Each contour bounds the highest-density region containing 80% of that group’s estimated probability mass under a two-dimensional Gaussian kernel density estimate with Scott’s bandwidth. The contours describe respondent variation. They are not confidence intervals. The shared PCA uses unit vectors, includes each matched human once, and centres the pooled matrix. Only the full-dimensional vectors enter notebook 06.
- **Model size.** Each point shows the mean paired distance against total parameters in billions. Vertical bars show 95% bootstrap intervals for MNAD. An open marker denotes an estimated size. Only models with completed simulations are plotted. These few observations do not establish a scaling relationship.

#### Sources for total parameters

[Model sizes used by notebook 07](scripts/07_auxiliary/model_sizes.csv) records the source URLs and caveats. Published counts take precedence over deployment names. The estimates below have different levels of support and should be treated as approximate. In particular, AI BENCHY supplies a total of 500B for Grok 4.1 Fast while [Flowdot](https://flowdot.ai/environmental-impact) lists 400B. The plot uses 500B. The Astra estimate is a low-confidence family proxy.

| Deployment | Total (B) | Source | Basis |
| --- | ---: | --- | --- |
| `Kimi-K2.6` | 1000 | [Moonshot AI](https://huggingface.co/moonshotai/Kimi-K2.6) | Published |
| `Kimi-K3.1-Pro` | 2800 | [Moonshot AI](https://huggingface.co/moonshotai/Kimi-K3.1-Pro) | Published |
| `grok-4-1-fast-reasoning` | 500 | [AI BENCHY](https://aibenchy.com/model/x-ai-grok-4-1-fast-medium/) | Estimated |
| `grok-4-20-reasoning` | 500 | [Engineered](https://engineered.at/articles/anthropic-and-xai-model-parameter-counts) | Estimated |
| `grok-4.6` | 1500 | [DataCamp](https://www.datacamp.com/blog/grok-4-6) | Estimated |
| `grok-4.7` | 2100 | [Decrypt](https://decrypt.co/378824/xai-launches-grok-4-78) | Estimated |
| `mistral-small-2503` | 24 | [Mistral](https://docs.mistral.ai/resources/release-notes/2025-03-17-mistral-small-3-1-release) | Published |
| `mistral-medium-3-5` | 128 | [Mistral](https://docs.mistral.ai/models/model-cards/mistral-medium-3-5-26-04) | Published |
| `Mistral-Large-3` | 675 | [Mistral](https://docs.mistral.ai/models/mistral-large-3-25-12) | Published |
| `mistral-large-4-latest` | 1050 | [Mistral](https://docs.mistral.ai/models/mistral-large-4-0) | Published |
| `gpt-6.2-astra` | 2000 | [AI BENCHY](https://aibenchy.com/model/openai-gpt-6-2-astra-medium/) | Estimated |
| `gpt-5.6-sol` | 3100 | [Frontier model size estimates](https://github.com/anpaure/frontier-model-sizes/blob/main/README.md) | Estimated |
| `gpt-oss-120b` | 117 | [OpenAI](https://openai.com/index/introducing-gpt-oss/) | Published |

### 08 · Agreement with the human survey

Notebook 08 uses only the structured survey fields saved by 04. Pre refers to the profile-only survey and post to the survey with the spoken interview in memory. Both are compared with the same human responses. No API calls or embeddings are needed.

- **Turnout likelihood** uses interval Krippendorff’s α on the 1–10 scale. The cost is the squared difference between the two original scores, assuming equal spacing. Expected disagreement equals twice the sample variance of the pooled scores.
- **Party choice** uses nominal α. Dutch and English labels are matched by questionnaire position. Abstention and blank ballots are distinct categories. Write-ins use the stated party name, ignoring case and extra spaces. Empty answers, refusals and “don’t know” are excluded from the relevant comparison.

Following §2.1, expected disagreement is calculated without replacement from the pooled responses. `survey_alpha.csv` reports each model, question and survey round separately. The planned, completed and usable counts distinguish failed interviews from item-level omissions. `survey_alpha_changes.csv` restricts each model and question to respondents with usable human, pre and post answers. It reports both estimates on this common sample and their difference (post minus pre).

The 95% percentile intervals use 10,000 bootstrap samples of respondents with replacement (seed 20261220). The paired change uses identical respondent draws for both rounds. Each draw recomputes observed and expected disagreement using the original scoring scale. The bounds are the 2.5th and 97.5th percentiles of the defined bootstrap estimates. Zero expected disagreement makes α undefined. Those draws are omitted from the interval and `valid_bootstraps` records the number used. Intervals describe respondent sampling variability conditional on the saved simulations.

The past-vote benchmark predicts a repeat of reported behaviour in October 2025. Code a voter as 10 and a nonvoter as 1 on the current turnout scale. These endpoints are assumptions. Exclude unknown turnout and people who were ineligible. A voter with no reported party still counts for turnout. For party choice, match named parties, blank votes and abstention across elections and drop missing or unknown party choices.

`survey_alpha_past_vote.csv` counts each represented human once, using all available past and current answers for each item. `survey_alpha_vs_past_vote.csv` compares each model with this benchmark on the subset with usable human, past, pre and post responses. Within each bootstrap sample the model and baseline use identical respondents. The original post-minus-pre comparison retains respondents without a usable past vote. Check the displayed sample sizes before comparing differences.

The plotting cells export three figures to `output_plots/<run_id>/` in PDF and PNG. In `survey_alpha`, open circles show pre-interview predictions and filled squares show post-interview predictions. The dashed line marks zero agreement beyond chance. In `survey_alpha_changes`, each diamond shows post-interview α minus pre-interview α for the same respondents. The bootstrap is paired. Each draw uses the same resampled respondents for both rounds. Positive values indicate greater agreement after the interview. Both figures use horizontal bars for 95% bootstrap intervals and show the number of usable pairs beside each estimate.

The two panels in `survey_alpha_by_size` share a vertical scale for α and use a logarithmic horizontal axis for total parameters. Open circles and filled squares straddle the model size to keep the pre- and post-interview intervals distinct. Whiskers show each estimate’s 95% bootstrap interval. The dashed line and shaded region give the past-vote benchmark and its 95% interval. Grok 4.1 Fast uses the estimated size documented in 07.

### API calls and restarts

Notebook 02 uses `gpt-oss-120b` at temperature zero. Notebook 02 uses strict Structured Outputs for the initial selection, the check of omitted lines, the interview guide and speaker assignment. Each pass has its own checkpoint. If the deployment rejects the schema, the run stops. Checkpoints from requests without the schema are separate. [interview_api.py](scripts/02_auxiliary/interview_api.py) checks response fields and saves successful requests' results under `processed_data/checkpoints/` in separate extraction, guide and speaker folders. Each JSON file contains a model response. Its filename is the hash of the request. Extraction checkpoints include line selections, indicators and notes. Guide checkpoints contain question wording and edits. Speaker checkpoints contain role assignments. Earlier trials can remain in these folders. Keep them private because responses can include interview details. Rerunning the cell reuses matching requests. Changes to the text, model or prompt produce a new request. If a draft question crosses a gap or fails the source checks, 02 requests a correction up to twice. Unusable guides leave the simulation missing. Malformed extraction ranges get up to two corrections before the notebook stops for inspection. Notebooks 03, 04 and 05 make fresh requests on each run.

## Previous notebooks

[old_01_transcripts.ipynb](scripts/old_01_transcripts.ipynb) and [old_02_embeddings.ipynb](scripts/old_02_embeddings.ipynb) preserve the earlier workflow for reference. The old notebooks share output paths with the new ones. Running them can overwrite current results.

The folders `output_data/`, `output_plots/` and `output_latex/` remain available for the later analysis and chapter figures.
