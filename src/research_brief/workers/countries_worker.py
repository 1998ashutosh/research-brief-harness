"""Answers a sub-question from country facts (Countries GraphQL plus World Bank)."""

from typing import Any

from research_brief.clients.api_errors import ApiError
from research_brief.clients.countries_graphql_client import fetch_country
from research_brief.clients.world_bank_client import (
    fetch_country_profile,
    fetch_population,
)
from research_brief.config import Settings
from research_brief.state.models import WorkerResult, WorkerTask
from research_brief.workers.safe_runner import NoDataError, run_worker_safely

NOT_AVAILABLE = "n/a"


def format_basic_facts(country: dict[str, Any]) -> list[str]:
    languages = ", ".join(country["languages"]) or NOT_AVAILABLE
    return [
        f"Country: {country['name']} ({country['iso_code']})",
        f"Capital: {country['capital'] or NOT_AVAILABLE}",
        f"Continent: {country['continent']}",
        f"Languages: {languages}",
        f"Currency: {country['currency_codes'] or NOT_AVAILABLE}",
    ]


def build_world_bank_lines(iso_code: str, settings: Settings) -> list[str]:
    """Return population and region lines, or one line saying why they are missing."""
    try:
        profile = fetch_country_profile(iso_code, settings)
        population = fetch_population(iso_code, settings)
    except ApiError as api_error:
        # The basic facts are still useful alone, so a World Bank problem is
        # written into the answer instead of failing the whole worker.
        return [f"World Bank data unavailable: {api_error}"]

    if profile is None and population is None:
        return ["World Bank data unavailable: it has no entry for this country."]

    lines = []
    if population is not None:
        lines.append(f"Population: {population['population']} ({population['year']})")
    if profile is not None:
        lines.append(f"Region: {profile['region']}")
        lines.append(f"Income level: {profile['income_level']}")
        lines.append(f"Capital coordinates: {profile['latitude']}, {profile['longitude']}")
    return lines


def answer_from_countries(task: WorkerTask, settings: Settings) -> str:
    if not task.country:
        raise NoDataError("The topic has no country, so there are no facts to fetch.")

    country = fetch_country(task.country, settings)
    if country is None:
        raise NoDataError(
            f'No country is named "{task.country}". '
            'Names must match exactly, for example "Spain" or "United States".'
        )

    lines = format_basic_facts(country)
    lines.extend(build_world_bank_lines(country["iso_code"], settings))
    return "\n".join(lines)


def run_countries_worker(task: WorkerTask, settings: Settings) -> WorkerResult:
    return run_worker_safely(task, settings, answer_from_countries)
