"""Test Azure respondents on a fictional profile without reading study data."""

import argparse
import csv
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import APIError, OpenAI

scripts = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(scripts / "shared_auxiliary"))
from respondent import simulate_respondent
from simulate_interview import language_checker
from vote_survey import survey_format


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="*", help="Deployment names. Defaults to all in model_sizes.csv.")
    parser.add_argument("--language", choices=["Dutch", "English"], default="Dutch")
    args = parser.parse_args()
    load_dotenv(scripts.parents[1] / ".env")
    with (scripts / "07_auxiliary/model_sizes.csv").open() as source:
        models = args.models or [row["model"] for row in csv.DictReader(source)]
    client = OpenAI(base_url=os.environ["AZURE_OPENAI_BASE_URL"].rstrip("/") + "/",
                    api_key=os.environ["AZURE_OPENAI_API_KEY"], max_retries=2, timeout=120)
    processor = "gpt-oss-120b"
    identify = language_checker(client, processor, lambda row: None)
    context = dict(age="40", gender="Man", municipality="Utrecht", education="HBO",
                   past_vote="D66", interview_date="2026-03-15", past_election_date="2025-10-29",
                   interview_language=args.language)
    questions = {
        "Dutch": ["Zou u gaan stemmen als er vandaag verkiezingen waren?",
                  "Wat zou voor u de doorslag geven bij uw partijkeuze?"],
        "English": ["Would you vote if elections were held today?",
                    "What would be the deciding factor in your choice of party?"],
    }[args.language]

    def check(model):
        try:
            _, turns, _, setting, text = simulate_respondent(
                client, model, 0.7, processor, identify, "fictional", context, questions, args.language)
            if not text or len(turns) != len(questions):
                raise ValueError("Incomplete interview")
        except (APIError, ValueError) as error:
            print(model, "FAIL", type(error).__name__, str(error)[:300], flush=True)
            return False
        print(model, "PASS", survey_format(model), "temperature",
              "provider default" if setting is None else setting, flush=True)
        return True

    with ThreadPoolExecutor(max_workers=int(os.getenv("MICRO_WORKERS", "5"))) as pool:
        results = list(pool.map(check, models))
    print(f"{sum(results)}/{len(results)} passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
