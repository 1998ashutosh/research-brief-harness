"""Judge paths that must work without any model call."""

from research_brief.nodes.judge import build_judge_node
from research_brief.nodes.planner_fallback import build_default_plan
from research_brief.state.graph_state import GraphState
from research_brief.state.models import BriefStatus, WorkerResult, WorkerStatus

PLAN = build_default_plan("Valencia")


def build_result(index: int, status: WorkerStatus, **fields) -> WorkerResult:
    sub_question = PLAN.sub_questions[index]
    return WorkerResult(
        worker=sub_question.worker, question=sub_question.question, status=status, **fields
    )


def test_all_workers_failed_skips_the_model_and_explains_each_failure(
    respx_mock, worker_settings
):
    judge_node = build_judge_node(worker_settings)
    state = GraphState(
        topic="Valencia",
        plan=PLAN,
        worker_results=[
            build_result(0, WorkerStatus.FAILED, error_detail="No API key."),
            build_result(1, WorkerStatus.EMPTY, error_detail="No location."),
            # The countries worker reports nothing at all.
        ],
    )

    update = judge_node(state)

    brief = update["brief"]
    # No Ollama route is mocked, so any model call would have failed the test.
    assert respx_mock.calls.call_count == 0
    assert update["judge_report"].llm_called is False
    assert brief.status == BriefStatus.DEGRADED
    assert "every worker failed or found no data" in brief.failure_explanation
    assert len(brief.unavailable_sections) == 3
    assert [section.content for section in brief.sections] == [
        "Worker failed: No API key.",
        "Worker empty: No location.",
        "The worker did not report a result.",
    ]


def test_missing_plan_gives_degraded_brief_without_a_model_call(
    respx_mock, worker_settings
):
    judge_node = build_judge_node(worker_settings)

    update = judge_node(GraphState(topic="Valencia"))

    assert respx_mock.calls.call_count == 0
    assert update["brief"].status == BriefStatus.DEGRADED
    assert "no plan" in update["brief"].failure_explanation
