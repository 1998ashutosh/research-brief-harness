import pytest

from research_brief.config import Settings


@pytest.fixture(autouse=True)
def block_real_network(respx_mock):
    # Any HTTP call that a test did not mock raises, so no test can reach the internet.
    return respx_mock


@pytest.fixture
def checkpoint_path(tmp_path) -> str:
    # Inside a folder that does not exist yet, as on a fresh clone. Each test
    # gets its own file, so no test touches the real data/ folder.
    return str(tmp_path / "data" / "checkpoints.sqlite")


@pytest.fixture
def worker_settings(checkpoint_path) -> Settings:
    # _env_file=None so a developer's real .env cannot change test behaviour.
    return Settings(
        _env_file=None,
        guardian_api_key="test-guardian-key",
        worker_timeout_seconds=1,
        worker_max_retries=1,
        worker_retry_backoff_seconds=0,
        checkpoint_db_path=checkpoint_path,
        langsmith_tracing=False,
    )


@pytest.fixture
def settings_without_guardian_key(checkpoint_path) -> Settings:
    return Settings(
        _env_file=None,
        guardian_api_key="",
        worker_timeout_seconds=1,
        worker_max_retries=0,
        worker_retry_backoff_seconds=0,
        checkpoint_db_path=checkpoint_path,
        langsmith_tracing=False,
    )
