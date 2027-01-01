"""Text for --verbose: the plan, then each worker's status, timing and error."""

from research_brief.state.graph_state import GraphState
from research_brief.state.models import LlmStepReport, Plan, WorkerResult

NOT_SET = "not set"


def format_run_header(final_state: GraphState, duration_seconds: float) -> str:
    # The duration covers this command only; for a resumed run the earlier
    # attempt's time is not included.
    return (
        f"Run: {final_state.run_id}, started {final_state.started_at}, "
        f"this command took {duration_seconds:.1f}s"
    )


def format_planner_report(planner_report: LlmStepReport) -> str:
    duration = f"{planner_report.duration_seconds:.2f}s"
    if planner_report.used_fallback:
        return (
            f"Planner: fixed fallback plan used after {duration} "
            f"({planner_report.model_name}): {planner_report.fallback_reason}"
        )
    return f"Planner: {planner_report.model_name}, {duration}"


def format_judge_report(judge_report: LlmStepReport) -> str:
    duration = f"{judge_report.duration_seconds:.2f}s"
    if not judge_report.llm_called:
        return "Judge: model not called, because no worker produced data"
    if judge_report.used_fallback:
        return (
            f"Judge: failed after {duration} "
            f"({judge_report.model_name}): {judge_report.fallback_reason}"
        )
    return f"Judge: {judge_report.model_name}, {duration}"


def format_plan(plan: Plan) -> str:
    lines = [f"Plan ({len(plan.sub_questions)} sub-questions):"]
    for number, sub_question in enumerate(plan.sub_questions, start=1):
        lines.append(f"  {number}. [{sub_question.worker.value}] {sub_question.question}")
    lines.append(
        f"  Places: location={plan.location or NOT_SET}, "
        f"country={plan.country or NOT_SET}"
    )
    return "\n".join(lines)


def format_worker_line(worker_result: WorkerResult) -> str:
    # Fixed-width columns so statuses and timings line up down the screen.
    line = (
        f"  {worker_result.worker.value:<10}"
        f"{worker_result.status.value:<9}"
        f"{worker_result.duration_seconds:>7.2f}s"
    )
    if worker_result.error_detail:
        line += f"  {worker_result.error_detail}"
    return line


def format_worker_report(worker_results: list[WorkerResult]) -> str:
    if not worker_results:
        return "Workers: none ran."

    lines = ["Workers:"]
    for worker_result in worker_results:
        lines.append(format_worker_line(worker_result))
    return "\n".join(lines)
