import logging
from pathlib import Path

import httpx
import pytest

from research_brief.nodes.planner_fallback import build_default_plan
from research_brief.pipeline import (
    UnknownRunError,
    find_saved_run,
    resume_pipeline,
    run_pipeline,
)
from research_brief.state.models import BriefStatus
from tests import sample_payloads
from tests.ollama_mock import mock_planner_then_judge

TOPIC = "Flooding in Valencia"
RUN_ID = "test-run-1"
JUDGE_FUNCTION = "research_brief.nodes.judge.ask_model_to_judge"
SERIALIZER_LOGGER_NAME = "langgraph.checkpoint.serde.jsonplus"


def crash_in_judge(*arguments):
    raise RuntimeError("power cut")


def mock_one_successful_worker(respx_mock):
    """Planner and judge answer once each; only the weather worker has data."""
    ollama_route = mock_planner_then_judge(respx_mock, build_default_plan(TOPIC), [2])
    weather_route = respx_mock.get(sample_payloads.WTTR_VALENCIA_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.WTTR_PAYLOAD)
    )
    return ollama_route, weather_route


def test_run_stopped_in_the_judge_resumes_without_repeating_finished_steps(
    respx_mock, monkeypatch, caplog, settings_without_guardian_key
):
    settings = settings_without_guardian_key
    ollama_route, weather_route = mock_one_successful_worker(respx_mock)
    caplog.set_level(logging.WARNING)

    with monkeypatch.context() as patch:
        patch.setattr(JUDGE_FUNCTION, crash_in_judge)
        with pytest.raises(RuntimeError, match="power cut"):
            run_pipeline(TOPIC, settings, location_hint="Valencia", run_id=RUN_ID)

    saved_run = find_saved_run(RUN_ID, settings)
    assert saved_run.topic == TOPIC
    assert saved_run.pending_steps == ("judge",)

    final_state = resume_pipeline(RUN_ID, settings)

    assert final_state.run_id == RUN_ID
    assert final_state.brief.status == BriefStatus.PARTIAL
    assert final_state.brief.sections[1].content == "Judged answer 2."
    assert len(final_state.worker_results) == 3
    # The planner and the weather worker ran once in total: their saved
    # results were reused, and only the judge ran during the resume.
    assert ollama_route.call_count == 2
    assert weather_route.call_count == 1
    # Fails when a state type is missing from CHECKPOINTED_TYPES: LangGraph
    # logs a message for every saved type it was not told about.
    serializer_messages = [
        record.getMessage()
        for record in caplog.records
        if record.name == SERIALIZER_LOGGER_NAME
    ]
    assert serializer_messages == []


def test_run_creates_the_checkpoint_file_and_its_folder(
    respx_mock, settings_without_guardian_key
):
    settings = settings_without_guardian_key
    checkpoint_file = Path(settings.checkpoint_db_path)
    mock_one_successful_worker(respx_mock)
    assert not checkpoint_file.parent.exists()

    run_pipeline(TOPIC, settings, location_hint="Valencia", run_id=RUN_ID)

    assert checkpoint_file.is_file()
    assert checkpoint_file.stat().st_size > 0


def test_resuming_a_finished_run_returns_the_saved_brief_without_any_call(
    respx_mock, settings_without_guardian_key
):
    settings = settings_without_guardian_key
    mock_one_successful_worker(respx_mock)
    first_state = run_pipeline(TOPIC, settings, location_hint="Valencia", run_id=RUN_ID)
    calls_after_first_run = respx_mock.calls.call_count

    resumed_state = resume_pipeline(RUN_ID, settings)

    assert find_saved_run(RUN_ID, settings).is_finished
    assert resumed_state.brief == first_state.brief
    assert respx_mock.calls.call_count == calls_after_first_run


def test_unknown_run_id_raises_a_friendly_error_and_creates_no_database(
    settings_without_guardian_key,
):
    settings = settings_without_guardian_key

    with pytest.raises(UnknownRunError, match='No saved run has the id "nope"'):
        resume_pipeline("nope", settings)
    assert not Path(settings.checkpoint_db_path).exists()


def test_unknown_run_id_in_an_existing_database_is_also_reported(
    respx_mock, settings_without_guardian_key
):
    settings = settings_without_guardian_key
    mock_one_successful_worker(respx_mock)
    run_pipeline(TOPIC, settings, location_hint="Valencia", run_id=RUN_ID)

    with pytest.raises(UnknownRunError):
        resume_pipeline("nope", settings)
