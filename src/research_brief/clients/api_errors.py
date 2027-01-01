"""Friendly error types shared by all API clients.

Error messages name the service only, never the URL, because the URL can
contain an API key.
"""

HTTP_TOO_MANY_REQUESTS = 429
HTTP_FIRST_SERVER_ERROR = 500
API_KEY_REJECTED_STATUS_CODES = (401, 403)

# Raised by Python when a payload does not have the shape a client expects.
UNEXPECTED_SHAPE_ERRORS = (KeyError, IndexError, TypeError, AttributeError)


class ApiError(Exception):
    """Base class for every problem talking to a public API."""

    is_retryable = False


class MissingApiKeyError(ApiError):
    pass


class ApiTimeoutError(ApiError):
    is_retryable = True


class ApiConnectionError(ApiError):
    is_retryable = True


class ApiMalformedResponseError(ApiError):
    pass


class ApiHttpStatusError(ApiError):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code
        # 4xx means the request itself is wrong, so repeating it cannot help.
        self.is_retryable = (
            status_code >= HTTP_FIRST_SERVER_ERROR
            or status_code == HTTP_TOO_MANY_REQUESTS
        )


def build_malformed_response_error(service_name: str) -> ApiMalformedResponseError:
    return ApiMalformedResponseError(
        f"{service_name} returned data in an unexpected format."
    )


def build_http_status_error(service_name: str, status_code: int) -> ApiHttpStatusError:
    message = f"{service_name} returned HTTP {status_code}."
    if status_code in API_KEY_REJECTED_STATUS_CODES:
        message += " Check the API key in .env."
    return ApiHttpStatusError(message, status_code)
