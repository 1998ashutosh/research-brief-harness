"""Prints the outcome of a finished run: warnings, verbose details, then the brief."""

from research_brief.reporting.brief_formatter import format_brief
from research_brief.reporting.console import (
    EXIT_OK,
    EXIT_PIPELINE_ERROR,
    print_error,
    print_warning,
)
from research_brief.reporting.verbose_printer import (
    format_judge_report,
    format_plan,
    format_planner_report,
    format_run_header,
    format_worker_report,
)
from research_brief.state.graph_state import GraphState


def print_verbose_details(final_state: GraphState, duration_seconds: float) -> None:
    print(format_run_header(final_state, duration_seconds))
    if final_state.planner_report is not None:
        print(format_planner_report(final_state.planner_report))
    if final_state.plan is not None:
        print(format_plan(final_state.plan))
    print(format_worker_report(final_state.worker_results))
    if final_state.judge_report is not None:
        print(format_judge_report(final_state.judge_report))
    print()


def print_run_result(
    final_state: GraphState, verbose: bool, duration_seconds: float
) -> int:
    """Print the result and return the process exit code."""
    if final_state.plan is None or final_state.brief is None:
        print_error("The pipeline finished without producing a brief.")
        return EXIT_PIPELINE_ERROR

    planner_report = final_state.planner_report
    if planner_report is not None and planner_report.used_fallback:
        # Shown even without --verbose: the brief is still produced, but the
        # user should know the model did not write the plan.
        print_warning(
            "the planner model could not be used, so a fixed plan was used "
            f"instead. Reason: {planner_report.fallback_reason}"
        )

    if verbose:
        print_verbose_details(final_state, duration_seconds)
    print(format_brief(final_state.topic, final_state.brief))
    return EXIT_OK
