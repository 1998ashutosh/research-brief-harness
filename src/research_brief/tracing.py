"""Optional LangSmith tracing. Nothing else in the app depends on it."""

import os

from research_brief.config import Settings

TRACING_VARIABLE = "LANGSMITH_TRACING"
# Older LangChain versions read this name for the same switch.
LEGACY_TRACING_VARIABLE = "LANGCHAIN_TRACING_V2"
API_KEY_VARIABLE = "LANGSMITH_API_KEY"
PROJECT_VARIABLE = "LANGSMITH_PROJECT"


def is_tracing_enabled(settings: Settings) -> bool:
    return settings.langsmith_tracing and bool(settings.langsmith_api_key)


def configure_tracing(settings: Settings) -> str | None:
    """Switch LangSmith tracing on or off; return a warning if it was wanted but cannot run.

    LangChain reads these environment variables itself, while this app reads
    its settings from .env. Copying them across is the whole integration.
    """
    if is_tracing_enabled(settings):
        # Both names are set, because a legacy value left in the shell
        # would otherwise override the new one.
        os.environ[TRACING_VARIABLE] = "true"
        os.environ[LEGACY_TRACING_VARIABLE] = "true"
        os.environ[API_KEY_VARIABLE] = settings.langsmith_api_key
        os.environ[PROJECT_VARIABLE] = settings.langsmith_project
        return None

    # Switched off explicitly, so tracing can never start by accident from
    # a variable left over in the shell.
    os.environ[TRACING_VARIABLE] = "false"
    os.environ[LEGACY_TRACING_VARIABLE] = "false"
    if settings.langsmith_tracing:
        return (
            "LANGSMITH_TRACING is true but LANGSMITH_API_KEY is empty, "
            "so tracing is off."
        )
    return None
