# Did the questions give away human answers?

Run `20261220T161313405735Z` · [Model-level sensitivity results](question_sensitivity.csv) · [Audit script](../scripts/08_auxiliary/question_audit.py)

The interview questions carried some information about the original respondent. In one case a question introduced the exact ballot option recorded in the survey. A second survey administered after this conversation measures agreement conditional on those cues. It cannot isolate what the model inferred from its profile.

## What reached the model

[The simulation](../scripts/04_auxiliary/respondent.py) starts the interview separately from the pre-interview survey. [The final survey](../scripts/04_auxiliary/vote_survey.py) receives the profile, including past vote, plus the spoken questions and synthetic answers. Human survey answers and raw human replies are absent from this message construction. The scheduled questions come from the human interview and can carry details from earlier human replies.

All 22,164 scheduled turns matched their guide text. Of the 1,753 guide questions, 995 were verbatim and 758 rewritten. The saved conversations contained 20,183 spoken questions after 1,981 skips. I screened them programmatically and checked selected candidates against the source transcript, prior synthetic answers and survey responses. This was a targeted bilingual review, not exhaustive human coding.

The name screen found no listed party or politician names in scheduled questions. In 1,721 spoken questions with recognised names, those names already appeared in earlier synthetic answers, allowing PvdD as an abbreviation. The dictionary can miss paraphrases, spelling variants and ambiguous terms. An interviewer can also reinforce a previously mentioned alternative.

## Examples checked against transcripts

Numbers below are one-based data records in the saved guide CSV, excluding the header.

- **Blank ballot, record 1717.** After a human discussion of voting blank, the second question explicitly asked whether the respondent would vote blank. All 13 simulations mentioned this option in that question. None had previously used the blank-ballot wording. The human survey response was blank ballot and past vote was abstention. Mistral Small 3.1, Grok 4.20 and GPT-OSS-120B changed from abstention to the correct blank ballot. The sequence is consistent with prompting. A neutral alternative was never administered to these same simulations.
- **Blank ballot, record 1671.** The human survey and past vote both indicated a blank ballot. Twelve of 13 synthetic respondents had already mentioned blank voting. The other two guides asking about blank ballots belonged to undecided human survey respondents, excluded from party scoring.
- **Turnout, records 1406–1407 and 1701.** Two guides carried a 50% voting chance from the human conversation. Both human survey scores were 7/10. In one simulation the initial answer gave at most 20%, yet a later question presumed roughly fifty-fifty. In others the model had already said fifty-fifty. Scores about certainty of party preference were distinguished from turnout likelihood.
- **Indirect information.** Questions about loss of faith, switching, the importance of continuing to vote and the absence of debates preserve premises from human conversations. Question order and omitted follow-ups may also be informative.

## Sensitivity of the interview gain

Entries are unweighted model means of post-interview α minus pre-interview α. For each exclusion the past, pre and post estimates use the same remaining people within each model and item. Each flagged profile is removed across models, even if a prompt was skipped or rewritten. These are point estimates. The cutoffs include estimates and proxies.

| Outcome and excluded profiles | Through 2024 (4) | 2025 (4) | 2026 (5) | All 13 |
|---|---:|---:|---:|---:|
| Turnout, none | +0.178 | +0.030 | −0.049 | +0.045 |
| Turnout, six explicit prompts | +0.173 | +0.030 | −0.054 | +0.042 |
| Turnout, broad screen | +0.098 | +0.003 | −0.056 | +0.010 |
| Party, none | +0.026 | +0.008 | +0.001 | +0.011 |
| Party, six explicit prompts | +0.020 | +0.002 | +0.003 | +0.008 |
| Party, broad screen | +0.022 | −0.004 | +0.003 | +0.006 |

The six profiles comprise four guides mentioning blank ballots and two mentioning 50%. The deliberately broad screen removes 112 of 199 profiles, including innocuous scale questions, numbers and generic follow-ups. Its results can change because the sample composition changes. Neither screen identifies the causal effect of leakage. In particular, even the remaining questions might convey cues.

To isolate the effect, repeat the simulations for the same profiles with a common, neutral interview script in each language. Allow follow-ups to depend only on synthetic responses. Compare original and neutral post-interview scores on the same respondents with a paired bootstrap. A second control with a repeated survey but no interview would separate the interview effect from variation between model calls.

Run `python micro/scripts/08_auxiliary/question_audit.py` from the repository root after notebook 08. It checks the original changes and writes aggregate results to the simulation run directory. The CSV here is a copy for this run.
