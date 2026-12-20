"""The two vote-today items on page 6 of the Wave 1 codebook."""

import csv
import json

from simulate_interview import PROFILE_FIELDS

# The order is the same in both languages. These are the current-election
# options, which also include the possibility of not voting.
PARTIES = [
    "PVV", "GroenLinks-PvdA", "VVD", "NSC", "D66", "BBB", "CDA", "SP",
    "Forum voor Democratie", "Partij voor de Dieren", "ChristenUnie",
    "SGP", "DENK", "Volt", "JA21",
]
ITEMS = {
    "English": {
        "likelihood": "If parliamentary elections were held today, how likely is it that you would vote? (1 = very unlikely, 10 = very likely)",
        "party": "If parliamentary elections were held today, for which party would you vote?",
        "choices": ["I would not vote", *PARTIES, "Blank", "Other party", "I don't know", "I prefer not to say"],
    },
    "Dutch": {
        "likelihood": "Als er vandaag Tweede Kamerverkiezingen zouden worden gehouden, hoe waarschijnlijk is het dat u zou gaan stemmen? (1 = zeer onwaarschijnlijk, 10 = zeer waarschijnlijk)",
        "party": "Als er vandaag verkiezingen voor de Tweede Kamer zouden zijn, wat zou u dan stemmen?",
        "choices": ["Ik zou niet stemmen", *PARTIES, "Blanco", "Andere partij", "Ik weet het niet", "Ik wil het niet zeggen"],
    },
}


def human_surveys(path, prepared):
    """Match the original survey language and write-ins using the row IDs from 01."""
    with path.open(encoding="utf-8-sig", newline="") as file:
        # Skip the two Qualtrics metadata rows and test record, as in 01.
        source = list(csv.DictReader(file))[3:]
    result = {}
    for row in prepared.itertuples():
        raw = source[int(row.survey_row_id)]
        if raw["res_audio"] != row.res_audio_original:
            raise ValueError("Survey row IDs have changed. Check notebook 01.")
        lang = {"English": "English", "Nederlands": "Dutch"}[raw["lang"]]
        suffix = "nl" if lang == "Dutch" else "en"
        choice = raw[f"vote_today_party_{suffix}"]
        other = raw[f"vote_today_party_{suffix}_18_TEXT"]
        likelihood = raw[f"vote_likelihood_{suffix}"]
        if (other or choice) != row.survey_party or likelihood != row.survey_vote_likelihood:
            raise ValueError("Original and cleaned human responses disagree.")
        # Keep the exported label too. Several party names include a gloss.
        label = choice.replace("’", "'")
        for party in PARTIES:
            if label.startswith(party + " ("):
                label = party
        if label == "GroenLinks (green party)-PvdA (labor party)":
            label = "GroenLinks-PvdA"
        if label and label not in ITEMS[lang]["choices"]:
            raise ValueError(f"Unmapped survey option: {label}")
        result[row.transcript_file] = {
            "survey_language": lang,
            "human_vote_likelihood": likelihood,
            "human_vote_today_party": label,
            "human_other_party": other,
            "human_party_raw": choice,
        }
    return result


def survey_format(model):
    return "json_object" if model.lower() == "mistral-small-2503" else "json_schema"


def survey_reply(client, model, temperature):
    """Require one valid selection. The Other party option allows a write-in."""
    def ask(history, item, choices):
        properties = {"choice": {"type": "string", "enum": choices}}
        if item == "vote_today_party":
            properties["other_party"] = {
                "type": "string",
                "description": "Name only for Other party / Andere partij. Otherwise empty.",
            }
        schema = {
            "type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False,
        }
        options = {} if temperature is None else {"temperature": temperature}
        # Azure Mistral Small 2503 supports JSON objects but cannot enforce
        # a schema. Put the format in the system message, leaving the item intact.
        json_mode = survey_format(model) == "json_object"
        if json_mode:
            response_format = {"type": "json_object"}
            instruction = 'Return only a JSON object with "choice" as an exact listed string, including numbers as strings.'
            if item == "vote_today_party":
                instruction += ' Also include "other_party" as a string, empty unless writing in a party.'
            history = [dict(history[0]), *history[1:]]
            history[0]["content"] += "\n" + instruction
        else:
            response_format = {
                "type": "json_schema",
                "json_schema": {"name": item, "strict": True, "schema": schema},
            }

        # Retry only malformed output, with the original history unchanged.
        for _ in range(3 if json_mode else 1):
            response = client.chat.completions.create(
                model=model, messages=history, response_format=response_format, **options,
            )
            answer = response.choices[0]
            if answer.finish_reason != "stop" or getattr(answer.message, "refusal", None):
                raise ValueError(f"Unfinished survey item: {item}")
            try:
                data = json.loads(answer.message.content or "")
            except json.JSONDecodeError:
                continue
            if (isinstance(data, dict) and data.keys() == properties.keys()
                    and data["choice"] in choices and isinstance(data.get("other_party", ""), str)):
                return data
        raise ValueError(f"Invalid survey response: {item}")
    return ask


def survey_questions(language):
    items = ITEMS[language]
    scale = [str(n) for n in range(1, 11)] + [items["choices"][-1]]
    return [
        ("vote_likelihood", items["likelihood"], scale),
        ("vote_today_party", items["party"], items["choices"]),
    ]


def administer_survey(context, language, ask, turns=()):
    """A fresh two-item survey. Include only spoken synthetic turns when supplied."""
    profile = {field: context[field] for field in PROFILE_FIELDS}
    prompt = (
        f"You are participating in a political survey in the Netherlands in {language}. "
        f"Today is {context['interview_date']}. The past vote refers to the Dutch "
        f"parliamentary election on {context['past_election_date']}. "
        "Select one listed response per question. If you choose Other party "
        "or Andere partij, provide the party name in other_party. "
        "Otherwise leave other_party empty.\n" + json.dumps(profile, ensure_ascii=False)
    )
    history = [{"role": "system", "content": prompt}]
    for turn in turns:
        if turn["action"] != "skip":
            history.append({"role": "user", "content": turn["question"]})
            history.append({"role": "assistant", "content": turn["answer"]})

    answers = {}
    for item, wording, choices in survey_questions(language):
        history.append({"role": "user", "content": "\n".join([wording, *choices])})
        data = ask(history.copy(), item, choices)
        choice = data["choice"]
        answers[item] = choice
        history.append({"role": "assistant", "content": choice})
        if item == "vote_today_party":
            # The export reserves the write-in column for option 18.
            answers["other_party"] = data["other_party"].strip() if choice == choices[17] else ""
    return answers


def spoken_exchange(turns):
    """Readable transcript in the summary table, with skips omitted."""
    return "\n\n".join(
        f"Interviewer: {turn['question']}\nRespondent: {turn['answer']}"
        for turn in turns if turn["action"] != "skip"
    )
