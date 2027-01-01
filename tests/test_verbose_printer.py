from research_brief.nodes.planner_fallback import build_default_plan
from research_brief.reporting.verbose_printer import format_plan, format_worker_report
from research_brief.state.models import WorkerName, WorkerResult, WorkerStatus


def test_worker_report_shows_status_timing_and_error_for_each_worker():
    worker_results = [
        WorkerResult(
            worker=WorkerName.GUARDIAN,
            question="News?",
            status=WorkerStatus.FAILED,
            error_detail="GUARDIAN_API_KEY is not set.",
            duration_seconds=0.004,
        ),
        WorkerResult(
            worker=WorkerName.WEATHER,
            question="Weather?",
            status=WorkerStatus.SUCCESS,
            trimmed_output="Sunny",
            duration_seconds=1.239,
        ),
    ]

    report = format_worker_report(worker_results)

    assert report.splitlines() == [
        "Workers:",
        "  guardian  failed      0.00s  GUARDIAN_API_KEY is not set.",
        "  weather   success     1.24s",
    ]


def test_worker_report_says_so_when_no_worker_ran():
    assert format_worker_report([]) == "Workers: none ran."


def test_plan_lists_each_assignment_and_the_places():
    plan = build_default_plan("Valencia", location="Valencia")

    assert format_plan(plan).splitlines() == [
        "Plan (3 sub-questions):",
        "  1. [guardian] What is the latest news about Valencia?",
        "  2. [weather] What is the current weather relevant to Valencia?",
        "  3. [countries] What are the key country facts relevant to Valencia?",
        "  Places: location=Valencia, country=not set",
    ]
