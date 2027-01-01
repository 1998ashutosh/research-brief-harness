"""Runs a worker so that every outcome, including a crash, becomes a WorkerResult."""

import time
from collections.abc import Callable

from research_brief.clients.api_errors import ApiError
from research_brief.config import Settings
from research_brief.state.models import WorkerResult, WorkerStatus, WorkerTask
from research_brief.utils.text import trim_text

AnswerFunction = Callable[[WorkerTask, Settings], str]


class NoDataError(Exception):
    """Raised by a worker when the API worked but has nothing relevant to say."""


def run_worker_safely(
    task: WorkerTask, settings: Settings, answer_function: AnswerFunction
) -> WorkerResult:
    """Call answer_function, timing it and recording any failure instead of raising."""
    started_at = time.perf_counter()
    trimmed_output = ""
    error_detail = None

    try:
        answer = answer_function(task, settings)
        trimmed_output = trim_text(answer, settings.worker_output_max_characters)
        status = WorkerStatus.SUCCESS
    except NoDataError as no_data_error:
        status = WorkerStatus.EMPTY
        error_detail = str(no_data_error)
    except ApiError as api_error:
        status = WorkerStatus.FAILED
        error_detail = str(api_error)
    except Exception as unexpected_error:
        # Last line of defence: a bug in one worker must not stop the other
        # workers or the judge, so it is reported as a failed section instead.
        status = WorkerStatus.FAILED
        error_detail = (
            f"Unexpected error ({type(unexpected_error).__name__}): {unexpected_error}"
        )

    return WorkerResult(
        worker=task.worker,
        question=task.question,
        status=status,
        trimmed_output=trimmed_output,
        error_detail=error_detail,
        duration_seconds=round(time.perf_counter() - started_at, 3),
    )
