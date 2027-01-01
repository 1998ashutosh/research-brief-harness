"""World Bank: country profile and population by ISO code, with response trimming."""

from typing import Any
from urllib.parse import quote

from research_brief.clients.api_errors import (
    UNEXPECTED_SHAPE_ERRORS,
    build_malformed_response_error,
)
from research_brief.clients.http_client import fetch_json
from research_brief.config import Settings

SERVICE_NAME = "World Bank"
POPULATION_INDICATOR = "SP.POP.TOTL"
JSON_FORMAT = "json"


def fetch_first_record(
    path: str, settings: Settings, extra_parameters: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Return the first record of a World Bank answer, or None when it has none.

    A normal answer is [page_info, records]. For a code it does not know, the
    API still answers HTTP 200 but with a single error-message item.
    """
    query_parameters = {"format": JSON_FORMAT}
    if extra_parameters:
        query_parameters.update(extra_parameters)

    payload = fetch_json(
        SERVICE_NAME, f"{settings.world_bank_base_url}/{path}", settings, query_parameters
    )

    try:
        if len(payload) < 2 or not payload[1]:
            return None
        return payload[1][0]
    except UNEXPECTED_SHAPE_ERRORS as shape_error:
        raise build_malformed_response_error(SERVICE_NAME) from shape_error


def fetch_country_profile(iso_code: str, settings: Settings) -> dict[str, str] | None:
    """Return region, income level and coordinates, or None for an unknown code."""
    record = fetch_first_record(f"country/{quote(iso_code, safe='')}", settings)
    if record is None:
        return None

    try:
        return {
            # Some region names arrive with a trailing space.
            "region": record["region"]["value"].strip(),
            "income_level": record["incomeLevel"]["value"].strip(),
            "latitude": record.get("latitude", ""),
            "longitude": record.get("longitude", ""),
        }
    except UNEXPECTED_SHAPE_ERRORS as shape_error:
        raise build_malformed_response_error(SERVICE_NAME) from shape_error


def fetch_population(iso_code: str, settings: Settings) -> dict[str, Any] | None:
    """Return the latest population figure and its year, or None when there is none."""
    record = fetch_first_record(
        f"country/{quote(iso_code, safe='')}/indicator/{POPULATION_INDICATOR}",
        settings,
        # "mrnev=1" asks for the single most recent year that has a value.
        {"mrnev": 1},
    )
    if record is None:
        return None

    try:
        return {"population": record["value"], "year": record["date"]}
    except UNEXPECTED_SHAPE_ERRORS as shape_error:
        raise build_malformed_response_error(SERVICE_NAME) from shape_error
