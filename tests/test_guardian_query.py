import pytest

from research_brief.state.models import WorkerName, WorkerTask
from research_brief.workers.guardian_query import build_search_query

QUESTION = "What is the latest news about the Valencia floods?"


@pytest.mark.parametrize(
    ("search_terms", "expected_query"),
    [
        ("Valencia floods", "Valencia AND floods"),
        # Only the first two keywords are used.
        ("Valencia floods tourism industry", "Valencia AND floods"),
        ("Valencia", "Valencia"),
        # Filler words, operators, commas and quotes are not keywords.
        ('Flooding in "Valencia"', "Flooding AND Valencia"),
        ("Valencia AND floods, tourism", "Valencia AND floods"),
        # With no usable keyword the full question is searched instead.
        (None, QUESTION),
        ("  ", QUESTION),
        ("of the", QUESTION),
    ],
)
def test_search_query_uses_two_keywords_joined_with_and(search_terms, expected_query):
    task = WorkerTask(
        question=QUESTION, worker=WorkerName.GUARDIAN, search_terms=search_terms
    )

    assert build_search_query(task) == expected_query
