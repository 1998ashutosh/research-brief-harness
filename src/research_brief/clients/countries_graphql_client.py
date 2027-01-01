"""Countries GraphQL: looks a country up by name and returns its basic facts."""

from typing import Any

from research_brief.clients.api_errors import (
    UNEXPECTED_SHAPE_ERRORS,
    ApiError,
    build_malformed_response_error,
)
from research_brief.clients.http_client import fetch_json
from research_brief.config import Settings

SERVICE_NAME = "Countries GraphQL"

# The name is passed as a variable, never pasted into the query text, so a
# country name can never change what the query does.
COUNTRY_BY_NAME_QUERY = """
query CountryByName($name: String!) {
  countries(filter: { name: { eq: $name } }) {
    code
    name
    capital
    currency
    continent { name }
    languages { name }
  }
}
"""


def trim_country(raw_country: dict[str, Any]) -> dict[str, Any]:
    """Flatten one country record into simple values."""
    language_names = []
    for language in raw_country.get("languages") or []:
        language_names.append(language["name"])

    return {
        "iso_code": raw_country["code"],
        "name": raw_country["name"],
        "capital": raw_country.get("capital") or "",
        "currency_codes": raw_country.get("currency") or "",
        "continent": raw_country["continent"]["name"],
        "languages": language_names,
    }


def fetch_country(country_name: str, settings: Settings) -> dict[str, Any] | None:
    """Return trimmed facts for a country, or None when the name is unknown.

    The API matches names exactly and case-sensitively ("Spain", not "spain").
    """
    payload = fetch_json(
        SERVICE_NAME,
        settings.countries_graphql_url,
        settings,
        json_body={
            "query": COUNTRY_BY_NAME_QUERY,
            "variables": {"name": country_name.strip()},
        },
    )

    try:
        # GraphQL reports errors inside an HTTP 200 response, so the status
        # code alone does not prove the query worked.
        errors = payload.get("errors")
        if errors:
            raise ApiError(f"{SERVICE_NAME} reported an error: {errors[0]['message']}")

        matching_countries = payload["data"]["countries"]
        if not matching_countries:
            return None
        return trim_country(matching_countries[0])
    except UNEXPECTED_SHAPE_ERRORS as shape_error:
        raise build_malformed_response_error(SERVICE_NAME) from shape_error
