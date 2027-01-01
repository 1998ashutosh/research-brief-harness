import httpx

from research_brief.nodes.planner_fallback import build_default_plan
from research_brief.pipeline import run_pipeline
from research_brief.state.models import (
    BriefStatus,
    SectionStatus,
    WorkerName,
    WorkerStatus,
)
from tests import sample_payloads
from tests.ollama_mock import mock_planner_reply, mock_planner_then_judge

TOPIC = "Flooding in Valencia"


def mock_weather_and_country_apis(respx_mock):
    respx_mock.get(sample_payloads.WTTR_VALENCIA_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.WTTR_PAYLOAD)
    )
    respx_mock.post(sample_payloads.COUNTRIES_GRAPHQL_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.COUNTRIES_GRAPHQL_PAYLOAD)
    )
    respx_mock.get(sample_payloads.WORLD_BANK_PROFILE_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.WORLD_BANK_PROFILE_PAYLOAD)
    )
    respx_mock.get(sample_payloads.WORLD_BANK_POPULATION_URL).mock(
        return_value=httpx.Response(
            200, json=sample_payloads.WORLD_BANK_POPULATION_PAYLOAD
        )
    )


def test_graph_fans_out_to_all_workers_and_judge_survives_one_failure(
    respx_mock, settings_without_guardian_key
):
    mock_weather_and_country_apis(respx_mock)
    # The Guardian section (1) has no data, so the judge is shown 2 and 3 only.
    mock_planner_then_judge(respx_mock, build_default_plan(TOPIC), [2, 3])

    final_state = run_pipeline(
        "Flooding in Valencia",
        settings_without_guardian_key,
        location_hint="Valencia",
        country_hint="Spain",
    )

    status_by_worker = {
        result.worker: result.status for result in final_state.worker_results
    }
    assert status_by_worker == {
        WorkerName.GUARDIAN: WorkerStatus.FAILED,
        WorkerName.WEATHER: WorkerStatus.SUCCESS,
        WorkerName.COUNTRIES: WorkerStatus.SUCCESS,
    }

    brief = final_state.brief
    assert brief.status == BriefStatus.PARTIAL
    assert brief.unavailable_sections == [
        "What is the latest news about Flooding in Valencia?"
    ]
    guardian_section, weather_section, countries_section = brief.sections
    assert guardian_section.status == SectionStatus.UNAVAILABLE
    assert "GUARDIAN_API_KEY is not set" in guardian_section.content
    assert weather_section.content == "Judged answer 2."
    assert countries_section.content == "Judged answer 3."
    assert brief.summary == "Judge summary."


def test_graph_returns_degraded_brief_when_every_worker_fails(
    respx_mock, settings_without_guardian_key
):
    respx_mock.get(sample_payloads.WTTR_VALENCIA_URL).mock(
        side_effect=httpx.ReadTimeout("timed out")
    )
    respx_mock.post(sample_payloads.COUNTRIES_GRAPHQL_URL).mock(
        return_value=httpx.Response(500)
    )
    mock_planner_reply(respx_mock, build_default_plan(TOPIC))

    final_state = run_pipeline(
        "Flooding in Valencia",
        settings_without_guardian_key,
        location_hint="Valencia",
        country_hint="Spain",
    )

    assert len(final_state.worker_results) == 3
    for worker_result in final_state.worker_results:
        assert worker_result.status == WorkerStatus.FAILED

    brief = final_state.brief
    assert brief.status == BriefStatus.DEGRADED
    assert brief.failure_explanation
    assert len(brief.unavailable_sections) == 3
    # Only the planner called Ollama; the judge model was skipped.
    assert final_state.judge_report.llm_called is False
