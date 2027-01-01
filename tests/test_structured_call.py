import pytest
from pydantic import BaseModel

from research_brief.llm.ollama_chat import create_chat_model
from research_brief.llm.structured_call import (
    InvalidLlmOutputError,
    call_for_structured_output,
)
from tests.ollama_mock import mock_ollama_replies, read_sent_messages


class Answer(BaseModel):
    city: str
    population: int


def ask(settings, retries: int = 1) -> Answer:
    chat_model = create_chat_model(
        settings.planner_model, settings, Answer.model_json_schema(), 100
    )
    return call_for_structured_output(
        chat_model, "You answer in JSON.", "Describe Valencia.", Answer, retries
    )


def test_valid_json_is_returned_as_the_model_after_one_call(respx_mock, worker_settings):
    route = mock_ollama_replies(respx_mock, ['{"city": "Valencia", "population": 800000}'])

    answer = ask(worker_settings)

    assert answer == Answer(city="Valencia", population=800000)
    assert route.call_count == 1


def test_invalid_json_triggers_one_retry_that_explains_the_problem(
    respx_mock, worker_settings
):
    route = mock_ollama_replies(
        respx_mock,
        ['{"city": "Valencia"', '{"city": "Valencia", "population": 800000}'],
    )

    answer = ask(worker_settings)

    assert answer.population == 800000
    assert route.call_count == 2
    retry_messages = read_sent_messages(route, call_index=1)
    # The retry shows the model its own broken answer, then what was wrong.
    assert retry_messages[-2] == {"role": "assistant", "content": '{"city": "Valencia"'}
    assert "Your answer was not valid" in retry_messages[-1]["content"]


def test_wrong_shape_counts_as_invalid_and_names_the_field(respx_mock, worker_settings):
    route = mock_ollama_replies(
        respx_mock,
        ['{"city": "Valencia"}', '{"city": "Valencia", "population": 800000}'],
    )

    ask(worker_settings)

    retry_messages = read_sent_messages(route, call_index=1)
    assert "population: Field required" in retry_messages[-1]["content"]


def test_error_is_raised_when_the_retry_is_also_invalid(respx_mock, worker_settings):
    route = mock_ollama_replies(respx_mock, ["not json", "still not json"])

    with pytest.raises(InvalidLlmOutputError, match="invalid answer 2 time"):
        ask(worker_settings)
    assert route.call_count == 2
