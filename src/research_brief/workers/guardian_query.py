"""Builds the Guardian search text from a task's keywords."""

import re

from research_brief.state.models import WorkerTask

# Measured against the live API: two keywords joined with AND give on-topic
# articles, while more keywords mostly match long live blogs that happen to
# mention every word.
KEYWORD_LIMIT = 2
KEYWORD_SEPARATOR_PATTERN = re.compile(r"[\s,;]+")
QUOTE_CHARACTERS = "\"'"
# Search operators and filler words carry no meaning as keywords.
WORDS_THAT_ARE_NOT_KEYWORDS = {
    "and", "or", "not", "the", "a", "an", "in", "on", "of", "for", "to",
    "at", "with", "about",
}


def extract_keywords(search_terms: str | None) -> list[str]:
    keywords = []
    for raw_word in KEYWORD_SEPARATOR_PATTERN.split(search_terms or ""):
        word = raw_word.strip(QUOTE_CHARACTERS)
        if word and word.lower() not in WORDS_THAT_ARE_NOT_KEYWORDS:
            keywords.append(word)
    return keywords


def build_search_query(task: WorkerTask) -> str:
    """Return the first two keywords joined with AND, or the question if there are none."""
    keywords = extract_keywords(task.search_terms)
    if not keywords:
        return task.question
    return " AND ".join(keywords[:KEYWORD_LIMIT])
