"""Link speaker assignments to the original text before embedding replies."""

from zipfile import ZipFile

import re
import pandas as pd


def line_numbers(selection, total):
    """Expand inclusive ranges, rejecting malformed or out-of-bounds references."""
    numbers = set()
    if not selection.strip():
        return numbers
    for part in selection.split(","):
        match = re.fullmatch(r"(\d+)(?:\s*[-–]\s*(\d+))?", part.strip())
        if not match:
            raise ValueError(f"Invalid line reference: {part}")
        start, end = match.groups()
        start, end = int(start), int(end or start)
        if not 1 <= start <= end <= total:
            raise ValueError(f"Out-of-bounds line reference: {part}")
        numbers.update(range(start, end + 1))
    return numbers


def copy_lines(lines, numbers):
    """Use blank lines to mark gaps without adding words to the exchange."""
    parts = []
    previous = 0
    for i in sorted(numbers):
        if previous and i > previous + 1:
            parts.append("")
        parts.append(lines[i - 1])
        previous = i
    return "\n".join(parts)


def format_ranges(numbers):
    """Report each contiguous stretch once, using the source line numbers."""
    ranges = []
    for i in sorted(numbers):
        if ranges and i == ranges[-1][1] + 1:
            ranges[-1][1] = i
        else:
            ranges.append([i, i])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in ranges)


def dialogue_text(exchange):
    """Keep the original words and line order, with one newline between utterances."""
    lines = []
    for line in exchange.splitlines():
        words = re.sub(r"^\s*(?:\[SPEAKER_\d+\]|Interviewer|Respondent):\s*", "", line)
        if words.strip():
            lines.append(words.strip())
    return "\n".join(lines)


def verified_answer(row, archive):
    """Make sure the answer is exactly the respondent subset of the source."""
    lines = archive.read(row.transcript_file).decode("utf-8-sig").splitlines()
    selected = line_numbers(row.vote_passages, len(lines))
    respondent = line_numbers(row.respondent_lines, len(lines))
    interviewer = line_numbers(row.interviewer_lines, len(lines))
    uncertain = line_numbers(row.uncertain_lines, len(lines))
    if (respondent | interviewer | uncertain) != selected or (
        respondent & interviewer or (respondent | interviewer) & uncertain
    ):
        raise ValueError(f"Overlapping or missing speaker assignments in {row.transcript_file}")
    answer = copy_lines(lines, respondent)
    if answer != row.vote_answer or copy_lines(lines, selected) != row.vote_exchange:
        raise ValueError(f"Transcript and extraction disagree for {row.transcript_file}")
    return dialogue_text(answer)


def read_exchanges(processed, limit):
    """Preview files contain only the extracts. Join them to the same survey rows as 02."""
    def read(name):
        return pd.read_csv(processed / name, dtype=str, keep_default_na=False)

    if limit is None:
        data = read("vote_intention_extracted.csv")
    else:
        extracts = read(f"vote_intention_full_first_{limit}.csv")
        survey = read("survey_data_clean.csv")
        sample = survey.loc[survey["transcript_file"] != ""].head(limit)
        if len(extracts) != limit or extracts["transcript_file"].tolist() != sample["transcript_file"].tolist():
            raise ValueError("Incomplete or out-of-order preview. Finish notebook 02 first.")
        data = sample.merge(extracts, on="transcript_file", validate="one_to_one")

    if "respondent_lines" not in data:
        raise ValueError("Finish the speaker check in notebook 02 before embedding.")
    data = data.loc[data["vote_found"].eq("True")].copy()
    with ZipFile(processed / "matched_transcripts.zip") as archive:
        data["embedding_text"] = [verified_answer(row, archive) for row in data.itertuples()]
    eligible = ~data["embedding_text"].isin(["", "NaN"])
    return data.loc[eligible].reset_index(drop=True)
