import httpx
import pytest

from research_brief.cli import EXIT_OK, EXIT_PIPELINE_ERROR, EXIT_USAGE_ERROR, main
from research_brief.nodes.planner_fallback import build_default_plan
from tests import sample_payloads
from tests.ollama_mock import (
    OLLAMA_CHAT_URL,
    mock_planner_reply,
    mock_planner_then_judge,
)

TOPIC = "Flooding in Valencia"


@pytest.fixture
def use_test_settings(monkeypatch, settings_without_guardian_key):
    # The CLI normally reads .env; tests must not depend on a developer's file.
    monkeypatch.setattr(
        "research_brief.cli.load_settings", lambda: settings_without_guardian_key
    )


def test_cli_prints_degraded_brief_when_no_worker_has_data(
    capsys, respx_mock, use_test_settings
):
    mock_planner_reply(respx_mock, build_default_plan(TOPIC))

    exit_code = main(["  Flooding in Valencia  "])

    captured = capsys.readouterr()
    output = captured.out
    assert exit_code == EXIT_OK
    assert "Topic: Flooding in Valencia" in output
    assert "Status: degraded" in output
    # Worker details belong to --verbose only.
    assert "Workers:" not in output
    assert "Warning" not in captured.err


def test_cli_warns_and_still_prints_a_brief_when_ollama_is_not_running(
    capsys, respx_mock, use_test_settings
):
    respx_mock.post(OLLAMA_CHAT_URL).mock(side_effect=httpx.ConnectError("refused"))

    exit_code = main([TOPIC])

    captured = capsys.readouterr()
    assert exit_code == EXIT_OK
    assert "Warning: the planner model could not be used" in captured.err
    assert "Ollama is not reachable" in captured.err
    assert "=== Research brief ===" in captured.out


def test_cli_verbose_prints_plan_and_each_worker_status(
    capsys, respx_mock, use_test_settings
):
    # Only the weather section (2) has data for the judge.
    mock_planner_then_judge(respx_mock, build_default_plan(TOPIC), [2])
    respx_mock.get(sample_payloads.WTTR_VALENCIA_URL).mock(
        return_value=httpx.Response(200, json=sample_payloads.WTTR_PAYLOAD)
    )

    exit_code = main(["Flooding in Valencia", "--location", "Valencia", "--verbose"])

    output = capsys.readouterr().out
    assert exit_code == EXIT_OK
    assert "Planner: qwen2.5:3b," in output
    assert "Plan (3 sub-questions):" in output
    assert "Places: location=Valencia, country=not set" in output
    assert "guardian  failed" in output
    assert "GUARDIAN_API_KEY is not set" in output
    assert "weather   success" in output
    assert "countries empty" in output
    assert "Judge: qwen2.5:3b," in output
    assert "Status: partial" in output
    assert "Summary: Judge summary." in output
    assert "Judged answer 2." in output


def test_cli_reports_graph_defect_as_a_sentence(capsys, monkeypatch, use_test_settings):
    def broken_pipeline(*arguments):
        raise RuntimeError("graph is miswired")

    monkeypatch.setattr("research_brief.run_commands.run_pipeline", broken_pipeline)

    exit_code = main(["Flooding in Valencia"])

    assert exit_code == EXIT_PIPELINE_ERROR
    captured = capsys.readouterr()
    assert "stopped unexpectedly (RuntimeError): graph is miswired" in captured.err
    # The run id printed at the start is the one offered for resuming.
    run_id = captured.out.split("Run id: ")[1].split()[0]
    assert f"research-brief --resume {run_id}" in captured.err


def test_cli_rejects_topic_together_with_resume(capsys):
    exit_code = main(["Flooding in Valencia", "--resume", "some-run"])

    assert exit_code == EXIT_USAGE_ERROR
    assert "either a topic or --resume" in capsys.readouterr().err


def test_cli_rejects_blank_topic(capsys):
    exit_code = main(["   "])

    assert exit_code == EXIT_USAGE_ERROR
    assert "topic is empty" in capsys.readouterr().err


def test_cli_reports_invalid_setting(capsys, monkeypatch):
    monkeypatch.setenv("WORKER_TIMEOUT_SECONDS", "-1")

    exit_code = main(["Flooding in Valencia"])

    assert exit_code == EXIT_USAGE_ERROR
    assert "WORKER_TIMEOUT_SECONDS" in capsys.readouterr().err
