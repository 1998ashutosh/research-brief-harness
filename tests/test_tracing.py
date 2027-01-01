import os

import pytest

from research_brief.config import Settings
from research_brief.tracing import configure_tracing

TRACING_VARIABLES = [
    "LANGSMITH_TRACING",
    "LANGCHAIN_TRACING_V2",
    "LANGSMITH_API_KEY",
    "LANGSMITH_PROJECT",
]


@pytest.fixture(autouse=True)
def restore_tracing_variables(monkeypatch):
    # configure_tracing changes the process environment; registering each
    # variable with monkeypatch puts the original values back afterwards.
    for variable in TRACING_VARIABLES:
        monkeypatch.setenv(variable, "value-before-the-test")


def build_settings(**fields) -> Settings:
    return Settings(_env_file=None, **fields)


def test_tracing_is_switched_on_only_with_flag_and_key():
    warning = configure_tracing(
        build_settings(
            langsmith_tracing=True,
            langsmith_api_key="test-key",
            langsmith_project="my-project",
        )
    )

    assert warning is None
    assert os.environ["LANGSMITH_TRACING"] == "true"
    # The legacy name must agree, or a stale "false" in the shell would win.
    assert os.environ["LANGCHAIN_TRACING_V2"] == "true"
    assert os.environ["LANGSMITH_API_KEY"] == "test-key"
    assert os.environ["LANGSMITH_PROJECT"] == "my-project"


def test_tracing_is_forced_off_when_the_flag_is_false():
    warning = configure_tracing(
        build_settings(langsmith_tracing=False, langsmith_api_key="test-key")
    )

    assert warning is None
    # Also overrides a value left in the shell, so nothing is sent by accident.
    assert os.environ["LANGSMITH_TRACING"] == "false"
    assert os.environ["LANGCHAIN_TRACING_V2"] == "false"


def test_flag_without_key_stays_off_and_returns_a_warning():
    warning = configure_tracing(
        build_settings(langsmith_tracing=True, langsmith_api_key="")
    )

    assert os.environ["LANGSMITH_TRACING"] == "false"
    assert "LANGSMITH_API_KEY is empty" in warning
