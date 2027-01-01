"""The two things the command line can do: start a new run or resume a saved one."""

import time
from collections.abc import Callable

from research_brief.config import Settings
from research_brief.pipeline import (
    UnknownRunError,
    find_saved_run,
    resume_pipeline,
    run_pipeline,
)
from research_brief.reporting.console import (
    EXIT_INTERRUPTED,
    EXIT_PIPELINE_ERROR,
    EXIT_USAGE_ERROR,
    print_error,
)
from research_brief.reporting.run_report import print_run_result
from research_brief.state.graph_state import GraphState
from research_brief.utils.run_metadata import create_run_id

COMMAND_NAME = "research-brief"


def build_resume_command(run_id: str) -> str:
    return f"{COMMAND_NAME} --resume {run_id}"


def execute_run(run_id: str, run_function: Callable[[], GraphState], verbose: bool) -> int:
    """Run the pipeline, print the result, and turn any stop into a resume hint."""
    started_at = time.perf_counter()
    try:
        final_state = run_function()
    except KeyboardInterrupt:
        print_error(f"Stopped. To continue this run: {build_resume_command(run_id)}")
        return EXIT_INTERRUPTED
    except Exception as pipeline_error:
        # Worker and model failures never reach this point (they are data in
        # the state). This catches defects in the graph itself, so the user
        # gets a sentence and a way forward instead of a stack trace.
        error_name = type(pipeline_error).__name__
        print_error(
            f"The pipeline stopped unexpectedly ({error_name}): {pipeline_error}\n"
            f"Finished steps are saved. To continue this run: {build_resume_command(run_id)}"
        )
        return EXIT_PIPELINE_ERROR

    duration_seconds = time.perf_counter() - started_at
    return print_run_result(final_state, verbose, duration_seconds)


def start_new_run(
    topic: str,
    settings: Settings,
    location_hint: str | None,
    country_hint: str | None,
    verbose: bool,
) -> int:
    run_id = create_run_id()
    # Printed before the slow work starts, so the id is known if the run stops.
    print(f"Run id: {run_id}")
    return execute_run(
        run_id,
        lambda: run_pipeline(topic, settings, location_hint, country_hint, run_id),
        verbose,
    )


def resume_saved_run(run_id: str, settings: Settings, verbose: bool) -> int:
    try:
        saved_run = find_saved_run(run_id, settings)
    except UnknownRunError as unknown_run_error:
        print_error(str(unknown_run_error))
        return EXIT_USAGE_ERROR

    if saved_run.is_finished:
        print(f"Run {run_id} already finished. Showing its saved brief; nothing is rerun.")
    else:
        next_steps = ", ".join(saved_run.pending_steps)
        print(
            f'Resuming run {run_id} ("{saved_run.topic}") from its last '
            f"checkpoint. Next step: {next_steps}."
        )
    return execute_run(run_id, lambda: resume_pipeline(run_id, settings), verbose)
