from research_brief.cli import EXIT_OK, EXIT_PIPELINE_ERROR, EXIT_USAGE_ERROR, main
from tests.test_graph_resume import (
    JUDGE_FUNCTION,
    TOPIC,
    crash_in_judge,
    mock_one_successful_worker,
)


def test_cli_offers_resume_after_a_stop_and_says_so_when_resuming(
    capsys, respx_mock, monkeypatch, settings_without_guardian_key
):
    monkeypatch.setattr(
        "research_brief.cli.load_settings", lambda: settings_without_guardian_key
    )
    mock_one_successful_worker(respx_mock)

    with monkeypatch.context() as patch:
        patch.setattr(JUDGE_FUNCTION, crash_in_judge)
        first_exit_code = main([TOPIC, "--location", "Valencia"])
    first_output = capsys.readouterr()
    run_id = first_output.out.split("Run id: ")[1].split()[0]
    assert first_exit_code == EXIT_PIPELINE_ERROR
    assert f"research-brief --resume {run_id}" in first_output.err

    second_exit_code = main(["--resume", run_id])

    second_output = capsys.readouterr().out
    assert second_exit_code == EXIT_OK
    assert f'Resuming run {run_id} ("{TOPIC}") from its last checkpoint' in second_output
    assert "Next step: judge." in second_output
    assert "Status: partial" in second_output


def test_cli_reports_unknown_run_id(capsys, monkeypatch, settings_without_guardian_key):
    monkeypatch.setattr(
        "research_brief.cli.load_settings", lambda: settings_without_guardian_key
    )

    exit_code = main(["--resume", "nope"])

    assert exit_code == EXIT_USAGE_ERROR
    assert 'No saved run has the id "nope"' in capsys.readouterr().err
