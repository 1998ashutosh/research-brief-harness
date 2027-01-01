from research_brief.state.models import WorkerName, WorkerStatus, WorkerTask
from research_brief.workers.safe_runner import NoDataError, run_worker_safely

TASK = WorkerTask(question="What happened?", worker=WorkerName.GUARDIAN)


def test_unexpected_exception_becomes_failed_result(worker_settings):
    def crash(task, settings):
        raise ZeroDivisionError("division by zero")

    result = run_worker_safely(TASK, worker_settings, crash)

    assert result.status == WorkerStatus.FAILED
    assert result.error_detail == "Unexpected error (ZeroDivisionError): division by zero"
    assert result.worker == WorkerName.GUARDIAN
    assert result.question == "What happened?"


def test_no_data_becomes_empty_result_with_reason(worker_settings):
    def find_nothing(task, settings):
        raise NoDataError("Nothing relevant.")

    result = run_worker_safely(TASK, worker_settings, find_nothing)

    assert result.status == WorkerStatus.EMPTY
    assert result.error_detail == "Nothing relevant."
    assert result.trimmed_output == ""


def test_long_answer_is_trimmed_to_the_configured_limit(worker_settings):
    def answer_at_length(task, settings):
        return "x" * 5000

    result = run_worker_safely(TASK, worker_settings, answer_at_length)

    assert result.status == WorkerStatus.SUCCESS
    assert len(result.trimmed_output) == worker_settings.worker_output_max_characters
    assert result.trimmed_output.endswith("...")
