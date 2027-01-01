"""Answers a sub-question from wttr.in weather data."""

from typing import Any

from research_brief.clients.wttr_client import fetch_weather
from research_brief.config import Settings
from research_brief.state.models import WorkerResult, WorkerTask
from research_brief.workers.safe_runner import NoDataError, run_worker_safely


def format_weather(weather: dict[str, Any]) -> str:
    lines = [
        f"Location: {weather['area']}, {weather['country']}",
        (
            f"Now: {weather['description']}, {weather['temperature_c']} C "
            f"(feels like {weather['feels_like_c']} C), "
            f"humidity {weather['humidity_percent']}%, "
            f"wind {weather['wind_speed_kmph']} km/h, "
            f"precipitation {weather['precipitation_mm']} mm"
        ),
    ]
    for day in weather["forecast"]:
        lines.append(
            f"Forecast {day['date']}: "
            f"{day['min_temperature_c']} to {day['max_temperature_c']} C"
        )
    return "\n".join(lines)


def answer_from_weather(task: WorkerTask, settings: Settings) -> str:
    # A country is a coarse but still useful place when no city was found.
    place = task.location or task.country
    if not place:
        raise NoDataError("The topic has no location, so there is no weather to fetch.")

    weather = fetch_weather(place, settings)
    if weather is None:
        raise NoDataError(f'wttr.in does not know the location "{place}".')
    return format_weather(weather)


def run_weather_worker(task: WorkerTask, settings: Settings) -> WorkerResult:
    return run_worker_safely(task, settings, answer_from_weather)
