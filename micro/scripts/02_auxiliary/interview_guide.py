"""Check the model's interviewer turns against the selected transcript lines."""

import re


def checked_turns(turns, lines, selected):
    previous = 0
    for number, turn in enumerate(turns, 1):
        start, end = turn["start"], turn["end"]
        if not previous < start <= end <= len(lines) or not selected.issuperset(range(start, end + 1)):
            raise ValueError(f"Check guide lines {start}-{end} against the selected exchange.")
        previous = end

        # Ignore only speaker tags and line wrapping when checking for verbatim use.
        original = " ".join(
            re.sub(r"^\s*\[SPEAKER_\d+\]:\s*", "", line).strip()
            for line in lines[start - 1:end]
        )
        question = turn["question"].strip()
        if not question or "[SPEAKER_" in question:
            raise ValueError(f"Check question at line {start}.")
        verbatim = question.split() == original.split()
        yield {
            "turn": number,
            "source_line": start,
            "source_end": end,
            "wording": "verbatim" if verbatim else "rewritten",
            "question": question,
        }


def apply_edits(turns, edits):
    """Allow the reviewer to revise or drop a turn, never to add or reorder one."""
    replacements = {}
    for edit in edits:
        number = edit["turn"]
        if not 1 <= number <= len(turns) or number in replacements:
            raise ValueError(f"Check guide edit for turn {number}")
        replacements[number] = edit["question"].strip()
    for number, turn in enumerate(turns, 1):
        question = replacements.get(number, turn["question"])
        # Keep direct requests for a party choice or alternatives open.
        # Asking for a political category would change the response options.
        original = turn["question"]
        asks_party = r"which party would you|welke partij zou u|other parties|andere partijen"
        if re.search(asks_party, original, re.I) and not re.search(r"part(y|ies)|partij", question, re.I):
            if question and re.search(r"political group|politieke groep", question, re.I):
                question = original
        if question:
            yield {**turn, "question": question}
