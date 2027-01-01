import httpx

from research_brief.state.models import WorkerName, WorkerStatus, WorkerTask
from research_brief.workers.countries_worker import run_countries_worker
from tests import sample_payloads

COUNTRIES_TASK = WorkerTask(
    question="What are the key facts about Spain?",
    worker=WorkerName.COUNTRIES,
    country="Spain",
)


def mock_countries_graphql(respx_mock, payload):
    respx_mock.post(sample_payloads.COUNTRIES_GRAPHQL_URL).mock(
        return_value=httpx.Response(200, json=payload)
    )


def test_countries_worker_combines_both_sources(respx_mock, worker_settings):
    mock_countries_graphql(respx_mock, sample_payloads.COUNTRIES_GRAPHQL_PAYLOAD)
    respx_mock.get(sample_payloads.WORLD_BANK_PROFILE_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.WORLD_BANK_PROFILE_PAYLOAD)
    )
    respx_mock.get(sample_payloads.WORLD_BANK_POPULATION_URL).mock(
        return_value=httpx.Response(
            200, json=sample_payloads.WORLD_BANK_POPULATION_PAYLOAD
        )
    )

    result = run_countries_worker(COUNTRIES_TASK, worker_settings)

    assert result.status == WorkerStatus.SUCCESS
    assert result.trimmed_output == (
        "Country: Spain (ES)\n"
        "Capital: Madrid\n"
        "Continent: Europe\n"
        "Languages: Spanish, Catalan\n"
        "Currency: EUR\n"
        "Population: 49359198 (2025)\n"
        "Region: Europe & Central Asia\n"
        "Income level: High income\n"
        "Capital coordinates: 40.4167, -3.70327"
    )


def test_countries_worker_keeps_basic_facts_when_world_bank_is_down(
    respx_mock, worker_settings
):
    mock_countries_graphql(respx_mock, sample_payloads.COUNTRIES_GRAPHQL_PAYLOAD)
    respx_mock.get(sample_payloads.WORLD_BANK_PROFILE_URL).mock(
        return_value=httpx.Response(503)
    )

    result = run_countries_worker(COUNTRIES_TASK, worker_settings)

    assert result.status == WorkerStatus.SUCCESS
    assert "Capital: Madrid" in result.trimmed_output
    assert (
        "World Bank data unavailable: World Bank returned HTTP 503."
        in result.trimmed_output
    )


def test_countries_worker_is_empty_for_unknown_country(respx_mock, worker_settings):
    mock_countries_graphql(
        respx_mock, sample_payloads.COUNTRIES_GRAPHQL_NO_MATCH_PAYLOAD
    )

    result = run_countries_worker(COUNTRIES_TASK, worker_settings)

    assert result.status == WorkerStatus.EMPTY
    assert 'No country is named "Spain"' in result.error_detail


def test_countries_worker_fails_on_malformed_payload(respx_mock, worker_settings):
    mock_countries_graphql(respx_mock, {"data": {"countries": [{"capital": "Madrid"}]}})

    result = run_countries_worker(COUNTRIES_TASK, worker_settings)

    assert result.status == WorkerStatus.FAILED
    assert "unexpected format" in result.error_detail
