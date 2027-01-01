import httpx

from research_brief.config import Settings
from research_brief.state.models import WorkerName, WorkerStatus, WorkerTask
from research_brief.workers.guardian_worker import run_guardian_worker
from research_brief.workers.weather_worker import run_weather_worker
from tests import sample_payloads

GUARDIAN_TASK = WorkerTask(
    question="What is the latest news on the Valencia floods?",
    worker=WorkerName.GUARDIAN,
    search_terms="valencia floods",
)
WEATHER_TASK = WorkerTask(
    question="What is the weather in Valencia?",
    worker=WorkerName.WEATHER,
    location="Valencia",
)


def test_guardian_worker_fails_without_api_key_and_makes_no_request(respx_mock):
    settings_without_key = Settings(_env_file=None, guardian_api_key="")

    result = run_guardian_worker(GUARDIAN_TASK, settings_without_key)

    assert result.status == WorkerStatus.FAILED
    assert "GUARDIAN_API_KEY is not set" in result.error_detail
    assert respx_mock.calls.call_count == 0


def test_guardian_worker_searches_with_keywords_and_lists_articles(
    respx_mock, worker_settings
):
    route = respx_mock.get(sample_payloads.GUARDIAN_SEARCH_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.GUARDIAN_PAYLOAD)
    )

    result = run_guardian_worker(GUARDIAN_TASK, worker_settings)

    assert result.status == WorkerStatus.SUCCESS
    assert route.calls.last.request.url.params["q"] == "valencia AND floods"
    assert result.trimmed_output == (
        "- Valencia floods: recovery continues (2026-11-02): "
        "Tourism is slowly returning "
        "[https://www.theguardian.com/world/valencia-floods]"
    )


def test_guardian_worker_is_empty_when_search_finds_nothing(respx_mock, worker_settings):
    respx_mock.get(sample_payloads.GUARDIAN_SEARCH_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.GUARDIAN_NO_RESULTS_PAYLOAD)
    )

    result = run_guardian_worker(GUARDIAN_TASK, worker_settings)

    assert result.status == WorkerStatus.EMPTY
    assert "no articles" in result.error_detail


def test_weather_worker_is_empty_without_a_place(respx_mock, worker_settings):
    task_without_place = WorkerTask(question="Weather?", worker=WorkerName.WEATHER)

    result = run_weather_worker(task_without_place, worker_settings)

    assert result.status == WorkerStatus.EMPTY
    assert respx_mock.calls.call_count == 0


def test_weather_worker_reports_current_conditions(respx_mock, worker_settings):
    respx_mock.get(sample_payloads.WTTR_VALENCIA_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.WTTR_PAYLOAD)
    )

    result = run_weather_worker(WEATHER_TASK, worker_settings)

    assert result.status == WorkerStatus.SUCCESS
    assert "Location: Valencia, Spain" in result.trimmed_output
    assert "Now: Sunny, 21 C" in result.trimmed_output


def test_weather_worker_fails_on_timeout_without_raising(respx_mock, worker_settings):
    respx_mock.get(sample_payloads.WTTR_VALENCIA_URL).mock(
        side_effect=httpx.ReadTimeout("timed out")
    )

    result = run_weather_worker(WEATHER_TASK, worker_settings)

    assert result.status == WorkerStatus.FAILED
    assert "wttr.in did not answer" in result.error_detail
