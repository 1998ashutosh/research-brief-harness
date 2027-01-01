"""All application settings in one place, loaded from environment variables and .env."""

from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class SettingsError(Exception):
    """Raised with a readable message when the configuration is invalid."""


class Settings(BaseSettings):
    # extra="ignore" so unrelated variables in .env do not break startup.
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ollama_base_url: str = "http://localhost:11434"
    planner_model: str = "qwen2.5:3b"
    judge_model: str = "qwen2.5:3b"
    # Longest silence accepted from Ollama. The reply is streamed, so this
    # covers loading the model and the wait for each piece, not the whole
    # call. It is generous because CPU-only inference is slow.
    llm_timeout_seconds: float = Field(default=300, gt=0)
    # Extra attempts when the model's answer is not valid for the schema.
    llm_invalid_output_retries: int = Field(default=1, ge=0)
    # Caps how long one planner call can run; a full plan needs far less.
    planner_max_output_tokens: int = Field(default=600, gt=0)
    judge_max_output_tokens: int = Field(default=900, gt=0)
    # The judge reads every worker's output at once, which does not fit in
    # Ollama's default context window; text beyond the window is silently cut.
    judge_context_tokens: int = Field(default=8192, gt=0)
    # Per-section limit on the worker text shown to the judge. Reading the
    # prompt is the slow part on a CPU, so this trades detail for speed.
    judge_section_input_max_characters: int = Field(default=1200, gt=0)

    guardian_api_key: str = ""
    guardian_base_url: str = "https://content.guardianapis.com"
    wttr_base_url: str = "https://wttr.in"
    # REST Countries retired its keyless API, so country data comes from two
    # keyless sources: a name lookup, then World Bank figures by ISO code.
    countries_graphql_url: str = "https://countries.trevorblades.com/graphql"
    world_bank_base_url: str = "https://api.worldbank.org/v2"

    worker_timeout_seconds: float = Field(default=15, gt=0)
    worker_max_retries: int = Field(default=2, ge=0)
    worker_retry_backoff_seconds: float = Field(default=0.5, ge=0)
    # Small limits keep the judge prompt short enough for a CPU-only model.
    worker_output_max_characters: int = Field(default=2000, gt=0)
    guardian_max_articles: int = Field(default=5, gt=0)
    guardian_summary_max_characters: int = Field(default=300, gt=0)
    weather_forecast_days: int = Field(default=3, gt=0)

    checkpoint_db_path: str = "data/checkpoints.sqlite"

    langsmith_tracing: bool = False
    langsmith_api_key: str = ""
    langsmith_project: str = "research-brief"


def load_settings() -> Settings:
    """Build the settings object, turning validation errors into a friendly message."""
    try:
        return Settings()
    except ValidationError as validation_error:
        problems = []
        for error in validation_error.errors():
            setting_name = ".".join(str(part) for part in error["loc"]).upper()
            problems.append(f"  - {setting_name}: {error['msg']}")
        problem_list = "\n".join(problems)
        raise SettingsError(
            f"Invalid configuration. Check your .env file:\n{problem_list}"
        ) from validation_error
