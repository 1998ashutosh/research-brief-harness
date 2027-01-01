"""wttr.in: weather request and response trimming."""

from typing import Any
from urllib.parse import quote

from research_brief.clients.api_errors import (
    UNEXPECTED_SHAPE_ERRORS,
    build_malformed_response_error,
)
from research_brief.clients.http_client import fetch_json_or_none_if_not_found
from research_brief.config import Settings

SERVICE_NAME = "wttr.in"
# "j1" is the wttr.in name for its JSON output format.
JSON_FORMAT = "j1"


def trim_weather(payload: dict[str, Any], settings: Settings) -> dict[str, Any]:
    """Keep current conditions and a short forecast from the full response."""
    current = payload["current_condition"][0]
    area = payload["nearest_area"][0]

    forecast = []
    for day in payload.get("weather", [])[: settings.weather_forecast_days]:
        forecast.append(
            {
                "date": day["date"],
                "min_temperature_c": day["mintempC"],
                "max_temperature_c": day["maxtempC"],
            }
        )

    return {
        "area": area["areaName"][0]["value"],
        "country": area["country"][0]["value"],
        "description": current["weatherDesc"][0]["value"],
        "temperature_c": current["temp_C"],
        "feels_like_c": current["FeelsLikeC"],
        "humidity_percent": current["humidity"],
        "wind_speed_kmph": current["windspeedKmph"],
        "precipitation_mm": current["precipMM"],
        "forecast": forecast,
    }


def fetch_weather(location: str, settings: Settings) -> dict[str, Any] | None:
    """Return trimmed weather for a location, or None when wttr.in does not know it."""
    # safe="" so a "/" in a place name cannot change the request path.
    encoded_location = quote(location, safe="")
    payload = fetch_json_or_none_if_not_found(
        SERVICE_NAME,
        f"{settings.wttr_base_url}/{encoded_location}",
        settings,
        {"format": JSON_FORMAT},
    )
    if payload is None:
        return None

    try:
        return trim_weather(payload, settings)
    except UNEXPECTED_SHAPE_ERRORS as shape_error:
        raise build_malformed_response_error(SERVICE_NAME) from shape_error
