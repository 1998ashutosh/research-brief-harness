"""Makes sure a known place is actually researched.

Small models often find the place but forget to give the weather or
countries worker a question about it. This step adds the missing question
in plain code, so it does not depend on the model following instructions.
"""

from research_brief.state.models import (
    MAX_SUB_QUESTIONS,
    Plan,
    SubQuestion,
    WorkerName,
)


def count_questions_for(sub_questions: list[SubQuestion], worker: WorkerName) -> int:
    count = 0
    for sub_question in sub_questions:
        if sub_question.worker == worker:
            count += 1
    return count


def find_replaceable_index(sub_questions: list[SubQuestion]) -> int | None:
    """Find the last question whose worker has another one, so no worker loses its only question."""
    for index in range(len(sub_questions) - 1, -1, -1):
        worker = sub_questions[index].worker
        if count_questions_for(sub_questions, worker) > 1:
            return index
    return None


def add_sub_question(
    sub_questions: list[SubQuestion], new_sub_question: SubQuestion
) -> list[SubQuestion]:
    """Add a question, replacing a spare one when the plan is already full."""
    if len(sub_questions) < MAX_SUB_QUESTIONS:
        return sub_questions + [new_sub_question]

    replaceable_index = find_replaceable_index(sub_questions)
    if replaceable_index is None:
        return sub_questions
    updated_sub_questions = list(sub_questions)
    updated_sub_questions[replaceable_index] = new_sub_question
    return updated_sub_questions


def ensure_place_workers_are_used(plan: Plan) -> Plan:
    sub_questions = list(plan.sub_questions)

    # Only a specific place gets a weather question; country-wide weather
    # says little, so a country alone adds the countries question only.
    if plan.location and count_questions_for(sub_questions, WorkerName.WEATHER) == 0:
        weather_question = SubQuestion(
            question=f"What is the current weather and forecast in {plan.location}?",
            worker=WorkerName.WEATHER,
        )
        sub_questions = add_sub_question(sub_questions, weather_question)

    if plan.country and count_questions_for(sub_questions, WorkerName.COUNTRIES) == 0:
        countries_question = SubQuestion(
            question=f"What are the key facts about {plan.country}?",
            worker=WorkerName.COUNTRIES,
        )
        sub_questions = add_sub_question(sub_questions, countries_question)

    return plan.model_copy(update={"sub_questions": sub_questions})
