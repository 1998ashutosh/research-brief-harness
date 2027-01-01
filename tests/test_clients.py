import httpx
import pytest

from research_brief.clients.api_errors import (
    ApiHttpStatusError,
    ApiMalformedResponseError,
)
from research_brief.clients.guardian_client import search_guardian_articles
from research_brief.clients.wttr_client import fetch_weather
from tests import sample_payloads


def test_guardian_sends_key_and_trims_articles(respx_mock, worker_settings):
    route = respx_mock.get(sample_payloads.GUARDIAN_SEARCH_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.GUARDIAN_PAYLOAD)
    )

    articles = search_guardian_articles("valencia floods", worker_settings)

    sent_parameters = route.calls.last.request.url.params
    assert sent_parameters["api-key"] == "test-guardian-key"
    assert sent_parameters["q"] == "valencia floods"
    assert articles == [
        {
            "title": "Valencia floods: recovery continues",
            "url": "https://www.theguardian.com/world/valencia-floods",
            "published_date": "2026-11-02",
            "summary": "Tourism is slowly returning",
        }
    ]


def test_guardian_rejected_key_error_does_not_leak_the_key(respx_mock, worker_settings):
    respx_mock.get(sample_payloads.GUARDIAN_SEARCH_URL).mock(
        return_value=httpx.Response(403)
    )

    with pytest.raises(ApiHttpStatusError) as error_info:
        search_guardian_articles("valencia floods", worker_settings)

    message = str(error_info.value)
    assert "Check the API key" in message
    assert "test-guardian-key" not in message


def test_wttr_trims_to_current_conditions_and_short_forecast(respx_mock, worker_settings):
    respx_mock.get(sample_payloads.WTTR_VALENCIA_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.WTTR_PAYLOAD)
    )

    weather = fetch_weather("Valencia", worker_settings)

    assert weather["area"] == "Valencia"
    assert weather["description"] == "Sunny"
    assert weather["temperature_c"] == "21"
    # The payload has four days; the default setting keeps three.
    assert len(weather["forecast"]) == 3


def test_wttr_encodes_location_into_the_path(respx_mock, worker_settings):
    route = respx_mock.get("https://wttr.in/New%20York").mock(
        return_value=httpx.Response(200, json=sample_payloads.WTTR_PAYLOAD)
    )

    fetch_weather("New York", worker_settings)

    assert route.called


def test_wttr_payload_without_conditions_is_malformed(respx_mock, worker_settings):
    respx_mock.get(sample_payloads.WTTR_VALENCIA_URL).mock(
        return_value=httpx.Response(200, json={"weather": []})
    )

    with pytest.raises(ApiMalformedResponseError, match="wttr.in"):
        fetch_weather("Valencia", worker_settings)


def test_wttr_unknown_location_returns_none(respx_mock, worker_settings):
    respx_mock.get("https://wttr.in/Atlantis").mock(return_value=httpx.Response(404))

    assert fetch_weather("Atlantis", worker_settings) is None
