"""Calls a model and validates its JSON answer, retrying when it is invalid."""

from typing import TypeVar

from langchain_ollama import ChatOllama
from pydantic import BaseModel, ValidationError

from research_brief.llm.ollama_chat import LlmError, ask_chat_model

OutputModel = TypeVar("OutputModel", bound=BaseModel)

MAX_PROBLEMS_SHOWN = 3


class InvalidLlmOutputError(LlmError):
    pass


def summarize_validation_error(validation_error: ValidationError) -> str:
    """Describe the first few problems in one line a model (or person) can act on."""
    problems = []
    for error in validation_error.errors()[:MAX_PROBLEMS_SHOWN]:
        field_path = ".".join(str(part) for part in error["loc"]) or "answer"
        problems.append(f"{field_path}: {error['msg']}")
    return "; ".join(problems)


def build_retry_message(problem: str) -> str:
    return (
        f"Your answer was not valid. Problem: {problem}. "
        "Answer again with only the corrected JSON."
    )


def call_for_structured_output(
    chat_model: ChatOllama,
    system_prompt: str,
    user_prompt: str,
    output_model: type[OutputModel],
    invalid_output_retries: int,
) -> OutputModel:
    """Return the model's answer as output_model, or raise an LlmError."""
    messages = [("system", system_prompt), ("human", user_prompt)]
    total_attempts = invalid_output_retries + 1
    last_problem = ""

    for _attempt_number in range(total_attempts):
        raw_answer = ask_chat_model(chat_model, messages)
        try:
            # This rejects both broken JSON and JSON of the wrong shape.
            return output_model.model_validate_json(raw_answer)
        except ValidationError as validation_error:
            last_problem = summarize_validation_error(validation_error)
            # Showing the model its own answer and what was wrong with it
            # gives the retry a better chance than asking the same thing again.
            messages = messages + [
                ("ai", raw_answer),
                ("human", build_retry_message(last_problem)),
            ]

    raise InvalidLlmOutputError(
        f"The model gave an invalid answer {total_attempts} time(s). "
        f"Last problem: {last_problem}"
    )
