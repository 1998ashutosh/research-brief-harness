"""Shared HTTP access for all API clients: one client, timeout and retry."""

import ssl
import time
from functools import lru_cache
from typing import Any

import httpx
import truststore

from research_brief.clients.api_errors import (
    ApiConnectionError,
    ApiError,
    ApiHttpStatusError,
    ApiTimeoutError,
    build_http_status_error,
    build_malformed_response_error,
)
from research_brief.config import Settings

HTTP_NOT_FOUND = 404


@lru_cache(maxsize=1)
def get_operating_system_trust() -> ssl.SSLContext:
    # The operating system's certificate store is used instead of Python's
    # bundled list, because company proxies that inspect HTTPS traffic are
    # only trusted by the operating system. Loading it is slow, so it is
    # built once and shared by every HTTP client in the app.
    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


@lru_cache(maxsize=1)
def get_shared_http_client() -> httpx.Client:
    # One client for all workers; httpx.Client is safe to share between threads.
    return httpx.Client(follow_redirects=True, verify=get_operating_system_trust())


def request_json_once(
    service_name: str,
    url: str,
    settings: Settings,
    query_parameters: dict[str, Any] | None,
    json_body: dict[str, Any] | None,
) -> Any:
    http_client = get_shared_http_client()
    timeout_seconds = settings.worker_timeout_seconds
    try:
        if json_body is None:
            response = http_client.get(
                url, params=query_parameters, timeout=timeout_seconds
            )
        else:
            # GraphQL APIs take their query in a JSON body, which needs POST.
            response = http_client.post(
                url, params=query_parameters, json=json_body, timeout=timeout_seconds
            )

    except httpx.TimeoutException as timeout_error:
        raise ApiTimeoutError(
            f"{service_name} did not answer within "
            f"{settings.worker_timeout_seconds:g} seconds."
        ) from timeout_error
    except httpx.HTTPError as connection_error:
        raise ApiConnectionError(
            f"Could not connect to {service_name}. Check your network or proxy."
        ) from connection_error

    if response.status_code >= 400:
        raise build_http_status_error(service_name, response.status_code)

    try:
        return response.json()
    except ValueError as json_error:
        raise build_malformed_response_error(service_name) from json_error


def fetch_json(
    service_name: str,
    url: str,
    settings: Settings,
    query_parameters: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
) -> Any:
    """Request a URL and return parsed JSON, retrying only errors that can go away.

    Sends GET, or POST when json_body is given. Only use json_body for
    read-only queries, because a retry sends the body again.
    """
    total_attempts = settings.worker_max_retries + 1
    attempt_number = 1
    while True:
        try:
            return request_json_once(
                service_name, url, settings, query_parameters, json_body
            )

        except ApiError as api_error:
            if not api_error.is_retryable or attempt_number >= total_attempts:
                raise
        # Wait a little longer each time so a struggling service can recover.
        time.sleep(settings.worker_retry_backoff_seconds * attempt_number)
        attempt_number += 1


def fetch_json_or_none_if_not_found(
    service_name: str,
    url: str,
    settings: Settings,
    query_parameters: dict[str, Any] | None = None,
) -> Any | None:
    """Like fetch_json, but HTTP 404 means "no such item" rather than a failure."""
    try:
        return fetch_json(service_name, url, settings, query_parameters)
    except ApiHttpStatusError as status_error:
        if status_error.status_code == HTTP_NOT_FOUND:
            return None
        raise
