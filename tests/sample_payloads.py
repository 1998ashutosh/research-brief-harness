"""Cut-down copies of real API responses, shared by client and worker tests."""

GUARDIAN_SEARCH_URL = "https://content.guardianapis.com/search"
WTTR_VALENCIA_URL = "https://wttr.in/Valencia"
COUNTRIES_GRAPHQL_URL = "https://countries.trevorblades.com/graphql"
WORLD_BANK_PROFILE_URL = "https://api.worldbank.org/v2/country/ES"
WORLD_BANK_POPULATION_URL = "https://api.worldbank.org/v2/country/ES/indicator/SP.POP.TOTL"

GUARDIAN_PAYLOAD = {
    "response": {
        "status": "ok",
        "results": [
            {
                "webTitle": "Valencia floods: recovery continues",
                "webUrl": "https://www.theguardian.com/world/valencia-floods",
                "webPublicationDate": "2026-11-02T09:30:00Z",
                "fields": {"trailText": "<p>Tourism is <strong>slowly</strong> returning</p>"},
            }
        ],
    }
}

GUARDIAN_NO_RESULTS_PAYLOAD = {"response": {"status": "ok", "results": []}}

WTTR_PAYLOAD = {
    "current_condition": [
        {
            "temp_C": "21",
            "FeelsLikeC": "20",
            "humidity": "60",
            "windspeedKmph": "10",
            "precipMM": "0.0",
            "weatherDesc": [{"value": "Sunny"}],
        }
    ],
    "nearest_area": [
        {"areaName": [{"value": "Valencia"}], "country": [{"value": "Spain"}]}
    ],
    "weather": [
        {"date": "2026-12-31", "mintempC": "9", "maxtempC": "18"},
        {"date": "2027-01-01", "mintempC": "8", "maxtempC": "17"},
        {"date": "2027-01-02", "mintempC": "7", "maxtempC": "16"},
        {"date": "2027-01-03", "mintempC": "6", "maxtempC": "15"},
    ],
}

COUNTRIES_GRAPHQL_PAYLOAD = {
    "data": {
        "countries": [
            {
                "code": "ES",
                "name": "Spain",
                "capital": "Madrid",
                "currency": "EUR",
                "continent": {"name": "Europe"},
                "languages": [{"name": "Spanish"}, {"name": "Catalan"}],
            }
        ]
    }
}

COUNTRIES_GRAPHQL_NO_MATCH_PAYLOAD = {"data": {"countries": []}}

# GraphQL sends errors with HTTP 200.
COUNTRIES_GRAPHQL_ERROR_PAYLOAD = {
    "data": None,
    "errors": [{"message": "Unexpected error."}],
}

WORLD_BANK_PROFILE_PAYLOAD = [
    {"page": 1, "pages": 1, "per_page": "50", "total": 1},
    [
        {
            "id": "ESP",
            "iso2Code": "ES",
            "name": "Spain",
            "region": {"id": "ECS", "value": "Europe & Central Asia "},
            "incomeLevel": {"id": "HIC", "value": "High income"},
            "capitalCity": "Madrid",
            "longitude": "-3.70327",
            "latitude": "40.4167",
        }
    ],
]

WORLD_BANK_POPULATION_PAYLOAD = [
    {"page": 1, "pages": 1, "per_page": 50, "total": 1},
    [
        {
            "indicator": {"id": "SP.POP.TOTL", "value": "Population, total"},
            "country": {"id": "ES", "value": "Spain"},
            "date": "2025",
            "value": 49359198,
        }
    ],
]

# What the World Bank sends, with HTTP 200, for a code it does not know.
WORLD_BANK_UNKNOWN_CODE_PAYLOAD = [
    {"message": [{"id": "120", "key": "Invalid value", "value": "Not valid"}]}
]
