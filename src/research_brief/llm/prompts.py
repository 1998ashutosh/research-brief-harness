"""Prompt text for the LLM nodes. Change wording here, not in the nodes."""

from research_brief.state.models import SubQuestion, WorkerName, WorkerResult
from research_brief.utils.text import trim_text

# Tells the judge what kind of data each worker's text is.
WORKER_DATA_DESCRIPTIONS = {
    WorkerName.GUARDIAN: "news articles from The Guardian",
    WorkerName.WEATHER: "weather report",
    WorkerName.COUNTRIES: "country facts",
}

JUDGE_SYSTEM_PROMPT = """You are the judge of a research brief. You receive a topic and numbered sections. Each section has a question and the data a worker collected for it.

Use only the data given. Never add facts, numbers or names that are not in the data. Do not assume something happened because the question asks about it.

For every section you receive, write:
- "section_number": the number of the section.
- "answer": 1 or 2 sentences that answer the section's question using only its data. If the data does not mention what the question asks about, write "The data does not say" and then what the data does cover.
- "support": how well the data answers the question. Use "direct" when the data clearly answers it, "partial" when the data is related but answers only part of it, and "none" when the data is about something else or does not mention what the question asks about.

Then write "summary": 2 to 4 sentences that combine the sections into one answer about the topic. Leave out sections whose support is "none", and say what could not be answered. If questions are listed as having no data, say that too instead of guessing.

Reply with JSON only, in this shape:
{"sections": [{"section_number": 1, "answer": "...", "support": "direct, partial or none"}], "summary": "..."}"""


def build_judge_user_prompt(
    topic: str,
    sections_with_data: list[tuple[int, SubQuestion, WorkerResult]],
    questions_without_data: list[tuple[int, SubQuestion]],
    max_section_characters: int,
) -> str:
    lines = [f"Topic: {topic}"]
    for number, sub_question, worker_result in sections_with_data:
        data = trim_text(worker_result.trimmed_output, max_section_characters)
        lines.extend(
            [
                "",
                f"Section {number}",
                f"Question: {sub_question.question}",
                f"Data ({WORKER_DATA_DESCRIPTIONS[sub_question.worker]}):",
                data,
            ]
        )

    if questions_without_data:
        lines.extend(["", "Questions with no data (do not write a section for these):"])
        for number, sub_question in questions_without_data:
            lines.append(f"- Section {number}: {sub_question.question}")
    return "\n".join(lines)


PLANNER_SYSTEM_PROMPT = """You plan research for a short brief. Split the topic into 3 to 5 sub-questions and give each one to exactly one worker.

There are three workers. Use only these names:
- "guardian": searches recent news articles.
- "weather": gives the current weather and a 3-day forecast for one place.
- "countries": gives facts about one country: capital, languages, currency, population, region.

Follow these steps in order:
1. Find the place. "location" is the city or place the topic is about, for example "Athens". "country" is the country the topic is about, or the country that city is in. Write the country as its exact standard English name with a capital letter, for example "Spain", "United States", "United Kingdom", "South Korea". Never use an abbreviation such as "USA" or "UK", and never lowercase such as "spain". Use null for "location" or "country" when the topic has none.
2. If "location" is not null, write exactly one "weather" question about that place.
3. If "country" is not null, write exactly one "countries" question about that country.
4. Write 1 to 3 "guardian" questions about the news side of the topic. Give each one exactly two search keywords in "search_terms": the place or main subject, then the most important other word, for example "Athens wildfires". Never more than two words.
5. Use null for "search_terms" on "weather" and "countries" questions.

Example for the topic "Wildfires near Athens":
{"sub_questions": [{"question": "What is the latest news about the wildfires near Athens?", "worker": "guardian", "search_terms": "Athens wildfires"}, {"question": "How are the wildfires affecting people living near Athens?", "worker": "guardian", "search_terms": "Athens evacuation"}, {"question": "What is the current weather and forecast in Athens?", "worker": "weather", "search_terms": null}, {"question": "What are the key facts about Greece?", "worker": "countries", "search_terms": null}], "location": "Athens", "country": "Greece"}

Reply with JSON only, in the same shape as the example."""


def build_planner_user_prompt(
    topic: str, location_hint: str | None, country_hint: str | None
) -> str:
    lines = [f"Topic: {topic}"]
    # The model is told to use the user's places as its own answer to step 1,
    # so it still writes the weather and countries questions for them.
    if location_hint:
        lines.append(f'In step 1, use "{location_hint}" as the "location".')
    if country_hint:
        lines.append(f'In step 1, use "{country_hint}" as the "country".')
    return "\n".join(lines)
