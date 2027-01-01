import json

import httpx
import pytest

from research_brief.clients.api_errors import ApiError
from research_brief.clients.countries_graphql_client import fetch_country
from research_brief.clients.world_bank_client import (
    fetch_country_profile,
    fetch_population,
)
from tests import sample_payloads


def test_countries_graphql_posts_name_as_variable_and_flattens_record(
    respx_mock, worker_settings
):
    route = respx_mock.post(sample_payloads.COUNTRIES_GRAPHQL_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.COUNTRIES_GRAPHQL_PAYLOAD)
    )

    country = fetch_country("  Spain ", worker_settings)

    sent_body = json.loads(route.calls.last.request.content)
    assert sent_body["variables"] == {"name": "Spain"}
    assert country == {
        "iso_code": "ES",
        "name": "Spain",
        "capital": "Madrid",
        "currency_codes": "EUR",
        "continent": "Europe",
        "languages": ["Spanish", "Catalan"],
    }


def test_countries_graphql_unknown_name_returns_none(respx_mock, worker_settings):
    respx_mock.post(sample_payloads.COUNTRIES_GRAPHQL_URL).mock(
        return_value=httpx.Response(
            200, json=sample_payloads.COUNTRIES_GRAPHQL_NO_MATCH_PAYLOAD
        )
    )

    assert fetch_country("Atlantis", worker_settings) is None


def test_countries_graphql_error_inside_http_200_is_raised(respx_mock, worker_settings):
    respx_mock.post(sample_payloads.COUNTRIES_GRAPHQL_URL).mock(
        return_value=httpx.Response(
            200, json=sample_payloads.COUNTRIES_GRAPHQL_ERROR_PAYLOAD
        )
    )

    with pytest.raises(ApiError, match="reported an error: Unexpected error."):
        fetch_country("Spain", worker_settings)


def test_world_bank_trims_profile_and_population(respx_mock, worker_settings):
    respx_mock.get(sample_payloads.WORLD_BANK_PROFILE_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.WORLD_BANK_PROFILE_PAYLOAD)
    )
    respx_mock.get(sample_payloads.WORLD_BANK_POPULATION_URL).mock(
        return_value=httpx.Response(
            200, json=sample_payloads.WORLD_BANK_POPULATION_PAYLOAD
        )
    )

    assert fetch_country_profile("ES", worker_settings) == {
        "region": "Europe & Central Asia",
        "income_level": "High income",
        "latitude": "40.4167",
        "longitude": "-3.70327",
    }
    assert fetch_population("ES", worker_settings) == {
        "population": 49359198,
        "year": "2025",
    }


def test_world_bank_unknown_code_returns_none(respx_mock, worker_settings):
    respx_mock.get("https://api.worldbank.org/v2/country/QQ").mock(
        return_value=httpx.Response(
            200, json=sample_payloads.WORLD_BANK_UNKNOWN_CODE_PAYLOAD
        )
    )

    assert fetch_country_profile("QQ", worker_settings) is None
