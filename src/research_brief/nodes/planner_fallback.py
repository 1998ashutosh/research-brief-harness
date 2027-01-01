"""A fixed plan that needs no LLM: one sub-question for every worker."""

from research_brief.state.models import Plan, SubQuestion, WorkerName


def build_default_plan(
    topic: str, location: str | None = None, country: str | None = None
) -> Plan:
    sub_questions = [
        SubQuestion(
            question=f"What is the latest news about {topic}?",
            worker=WorkerName.GUARDIAN,
            # The topic itself is the best keyword search available without an LLM.
            search_terms=topic,
        ),
        SubQuestion(
            question=f"What is the current weather relevant to {topic}?",
            worker=WorkerName.WEATHER,
        ),
        SubQuestion(
            question=f"What are the key country facts relevant to {topic}?",
            worker=WorkerName.COUNTRIES,
        ),
    ]
    return Plan(sub_questions=sub_questions, location=location, country=country)
