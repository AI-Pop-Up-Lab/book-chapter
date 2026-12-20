"""Run the same survey and interview sequence for study and test profiles."""

from functools import partial
from exchange_text import dialogue_text

from simulate_interview import chat_interviewer, chat_reply, respondent_temperature, simulate_interview
from vote_survey import administer_survey, survey_reply


def simulate_respondent(client, model, temperature, processing_model, identify,
                        filename, context, questions, survey_language):
    setting = respondent_temperature(model, temperature)
    ask = survey_reply(client, model, setting)
    before = administer_survey(context, survey_language, ask)

    # The interview starts from scratch. Only spoken turns enter the final survey.
    decide, rephrase = chat_interviewer(client, processing_model)
    reply = chat_reply(client, model, temperature=setting)
    check = partial(identify, filename=filename, respondent_model=model)
    turns = simulate_interview(context, questions, reply, decide, rephrase, identify=check)
    answers = [turn["answer"] for turn in turns if turn["action"] != "skip"]
    synthetic_answer = dialogue_text("\n".join(answers))
    after = administer_survey(context, survey_language, ask, turns)
    return before, turns, after, setting, synthetic_answer
