"""Text helpers used to keep API responses short."""

import re

HTML_TAG_PATTERN = re.compile(r"<[^>]+>")
ELLIPSIS = "..."


def remove_html_tags(text: str) -> str:
    return HTML_TAG_PATTERN.sub("", text).strip()


def trim_text(text: str, max_characters: int) -> str:
    """Cut text to max_characters, marking the cut so readers know it is incomplete."""
    if len(text) <= max_characters:
        return text
    if max_characters <= len(ELLIPSIS):
        return text[:max_characters]
    kept_text = text[: max_characters - len(ELLIPSIS)].rstrip()
    return kept_text + ELLIPSIS
