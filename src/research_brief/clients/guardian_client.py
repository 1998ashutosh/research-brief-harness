"""Guardian Open Platform: article search request and response trimming."""

from typing import Any

from research_brief.clients.api_errors import (
    UNEXPECTED_SHAPE_ERRORS,
    MissingApiKeyError,
    build_malformed_response_error,
)
from research_brief.clients.http_client import fetch_json
from research_brief.config import Settings
from research_brief.utils.text import remove_html_tags, trim_text

SERVICE_NAME = "The Guardian"


def trim_article(raw_article: dict[str, Any], settings: Settings) -> dict[str, str]:
    """Keep only the fields the judge needs from one search result."""
    raw_summary = raw_article.get("fields", {}).get("trailText", "")
    summary = trim_text(
        remove_html_tags(raw_summary), settings.guardian_summary_max_characters
    )
    return {
        "title": raw_article["webTitle"],
        "url": raw_article["webUrl"],
        # The API returns a full timestamp; the date is enough for a brief.
        "published_date": raw_article.get("webPublicationDate", "")[:10],
        "summary": summary,
    }


def search_guardian_articles(
    search_text: str, settings: Settings
) -> list[dict[str, str]]:
    """Return trimmed articles matching search_text; an empty list means no matches."""
    if not settings.guardian_api_key:
        raise MissingApiKeyError(
            "GUARDIAN_API_KEY is not set. Get a free key at "
            "https://open-platform.theguardian.com/access/ and add it to .env."
        )

    payload = fetch_json(
        SERVICE_NAME,
        f"{settings.guardian_base_url}/search",
        settings,
        {
            "q": search_text,
            "api-key": settings.guardian_api_key,
            "page-size": settings.guardian_max_articles,
            "order-by": "relevance",
            "show-fields": "trailText",
        },
    )

    try:
        raw_articles = payload["response"]["results"]
        trimmed_articles = []
        for raw_article in raw_articles:
            trimmed_articles.append(trim_article(raw_article, settings))
        return trimmed_articles
    except UNEXPECTED_SHAPE_ERRORS as shape_error:
        raise build_malformed_response_error(SERVICE_NAME) from shape_error
