"""Creates local Ollama chat models and calls them with friendly errors."""

from typing import Any

import httpx
import ollama
from langchain_ollama import ChatOllama

from research_brief.clients.http_client import get_operating_system_trust
from research_brief.config import Settings

HTTP_NOT_FOUND = 404
# Temperature 0 makes the model pick its most likely answer every time,
# which gives the most repeatable JSON.
DETERMINISTIC_TEMPERATURE = 0

ChatMessages = list[tuple[str, str]]


class LlmError(Exception):
    """Base class for every reason a local model could not give a usable answer."""


class LlmUnavailableError(LlmError):
    pass


def create_chat_model(
    model_name: str,
    settings: Settings,
    output_schema: dict[str, Any],
    max_output_tokens: int,
    context_tokens: int | None = None,
) -> ChatOllama:
    """Build a chat model that Ollama constrains to the given JSON schema.

    context_tokens is how much text the model can read at once; None keeps
    Ollama's default, which is enough for short prompts.
    """
    return ChatOllama(
        model=model_name,
        base_url=settings.ollama_base_url,
        temperature=DETERMINISTIC_TEMPERATURE,
        format=output_schema,
        num_predict=max_output_tokens,
        num_ctx=context_tokens,
        client_kwargs={
            "timeout": settings.llm_timeout_seconds,
            # Reusing the shared certificate store saves about a second
            # of start-up for every model object.
            "verify": get_operating_system_trust(),
        },
    )


def ask_chat_model(chat_model: ChatOllama, messages: ChatMessages) -> str:
    """Send messages to the model and return its text, or raise LlmUnavailableError."""
    model_name = chat_model.model
    try:
        reply = chat_model.invoke(messages)
    except ollama.ResponseError as response_error:
        if response_error.status_code == HTTP_NOT_FOUND:
            raise LlmUnavailableError(
                f'The model "{model_name}" is not in Ollama. '
                f"Run: ollama pull {model_name}"
            ) from response_error
        raise LlmUnavailableError(
            f"Ollama returned an error: {response_error.error}"
        ) from response_error
    except httpx.TimeoutException as timeout_error:
        raise LlmUnavailableError(
            f'Ollama stopped answering while running "{model_name}". '
            "Raise LLM_TIMEOUT_SECONDS in .env if the model is just slow."
        ) from timeout_error
    except httpx.HTTPError as connection_error:
        raise LlmUnavailableError(
            f"Ollama is not reachable at {chat_model.base_url}. "
            "Start Ollama and try again."
        ) from connection_error
    except Exception as unexpected_error:
        # Callers have a non-LLM fallback, so any other failure of the model
        # call should lead there rather than stop the whole run.
        error_name = type(unexpected_error).__name__
        raise LlmUnavailableError(
            f"The model call failed ({error_name}): {unexpected_error}"
        ) from unexpected_error

    return str(reply.content)
