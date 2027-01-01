"""Answers a sub-question from Guardian news articles."""

from research_brief.clients.guardian_client import search_guardian_articles
from research_brief.config import Settings
from research_brief.state.models import WorkerResult, WorkerTask
from research_brief.workers.guardian_query import build_search_query
from research_brief.workers.safe_runner import NoDataError, run_worker_safely


def format_article(article: dict[str, str]) -> str:
    return (
        f"- {article['title']} ({article['published_date']}): "
        f"{article['summary']} [{article['url']}]"
    )


def answer_from_guardian(task: WorkerTask, settings: Settings) -> str:
    search_text = build_search_query(task)
    articles = search_guardian_articles(search_text, settings)
    if not articles:
        raise NoDataError(f'The Guardian has no articles matching "{search_text}".')

    lines = []
    for article in articles:
        lines.append(format_article(article))
    return "\n".join(lines)


def run_guardian_worker(task: WorkerTask, settings: Settings) -> WorkerResult:
    return run_worker_safely(task, settings, answer_from_guardian)
