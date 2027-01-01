import httpx
import pytest

from research_brief.clients.api_errors import (
    ApiHttpStatusError,
    ApiMalformedResponseError,
    ApiTimeoutError,
)
from research_brief.clients.http_client import fetch_json

URL = "https://api.example.test/data"


def test_server_error_is_retried_until_success(respx_mock, worker_settings):
    route = respx_mock.get(URL).mock(
        side_effect=[httpx.Response(503), httpx.Response(200, json={"ok": True})]
    )

    assert fetch_json("Example", URL, worker_settings) == {"ok": True}
    assert route.call_count == 2


def test_client_error_is_not_retried(respx_mock, worker_settings):
    route = respx_mock.get(URL).mock(return_value=httpx.Response(400))

    with pytest.raises(ApiHttpStatusError, match="Example returned HTTP 400"):
        fetch_json("Example", URL, worker_settings)
    assert route.call_count == 1


def test_timeout_becomes_friendly_error_after_all_attempts(respx_mock, worker_settings):
    route = respx_mock.get(URL).mock(side_effect=httpx.ConnectTimeout("timed out"))

    with pytest.raises(ApiTimeoutError, match="did not answer within 1 seconds"):
        fetch_json("Example", URL, worker_settings)
    # worker_max_retries=1 means one first attempt plus one retry.
    assert route.call_count == 2


def test_non_json_body_is_reported_as_malformed(respx_mock, worker_settings):
    respx_mock.get(URL).mock(return_value=httpx.Response(200, text="<html>oops</html>"))

    with pytest.raises(ApiMalformedResponseError):
        fetch_json("Example", URL, worker_settings)
