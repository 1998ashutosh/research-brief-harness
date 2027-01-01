from research_brief.nodes.judge import build_judge_node
from research_brief.nodes.planner_fallback import build_default_plan
from research_brief.state.graph_state import GraphState
from research_brief.state.models import (
    BriefStatus,
    SectionStatus,
    WorkerResult,
    WorkerStatus,
)
from tests.ollama_mock import build_judge_json, mock_ollama_replies, read_sent_messages

TOPIC = "Valencia"
PLAN = build_default_plan(TOPIC)


def build_result(index: int, status: WorkerStatus, **fields) -> WorkerResult:
    sub_question = PLAN.sub_questions[index]
    return WorkerResult(
        worker=sub_question.worker, question=sub_question.question, status=status, **fields
    )


ALL_SUCCESSFUL = [
    build_result(0, WorkerStatus.SUCCESS, trimmed_output="Article about floods"),
    build_result(1, WorkerStatus.SUCCESS, trimmed_output="Sunny, 21 C"),
    build_result(2, WorkerStatus.SUCCESS, trimmed_output="Capital: Madrid"),
]


def run_judge(settings, worker_results: list[WorkerResult]) -> dict:
    judge_node = build_judge_node(settings)
    return judge_node(GraphState(topic=TOPIC, plan=PLAN, worker_results=worker_results))


def test_normal_synthesis_uses_the_models_summary_answers_and_confidence(
    respx_mock, worker_settings
):
    route = mock_ollama_replies(
        respx_mock,
        [
            build_judge_json(
                [1, 2, 3],
                summary="Floods hit Valencia.",
                supports=["direct", "partial", "none"],
            )
        ],
    )

    update = run_judge(worker_settings, ALL_SUCCESSFUL)

    brief = update["brief"]
    assert brief.status == BriefStatus.OK
    assert brief.summary == "Floods hit Valencia."
    assert brief.unavailable_sections == []
    assert [section.content for section in brief.sections] == [
        "Judged answer 1.",
        "Judged answer 2.",
        "Judged answer 3.",
    ]
    # The model's verdict per section becomes the confidence number.
    assert [section.confidence for section in brief.sections] == [0.9, 0.5, 0.1]
    assert update["judge_report"].llm_called is True
    assert update["judge_report"].used_fallback is False
    # The model was shown each worker's data under its section number.
    user_prompt = read_sent_messages(route, call_index=0)[1]["content"]
    assert "Section 2" in user_prompt
    assert "Sunny, 21 C" in user_prompt


def test_one_unavailable_section_is_marked_in_code_and_hidden_from_the_model(
    respx_mock, worker_settings
):
    route = mock_ollama_replies(respx_mock, [build_judge_json([2, 3])])
    worker_results = [
        # Results arrive in a different order than the plan on purpose.
        ALL_SUCCESSFUL[2],
        build_result(0, WorkerStatus.FAILED, error_detail="No API key."),
        ALL_SUCCESSFUL[1],
    ]

    brief = run_judge(worker_settings, worker_results)["brief"]

    assert brief.status == BriefStatus.PARTIAL
    assert brief.unavailable_sections == [PLAN.sub_questions[0].question]
    # Sections follow the plan order, and numbers 2 and 3 map to the right ones.
    guardian_section, weather_section, countries_section = brief.sections
    assert guardian_section.status == SectionStatus.UNAVAILABLE
    assert guardian_section.content == "Worker failed: No API key."
    assert guardian_section.confidence == 0
    assert weather_section.content == "Judged answer 2."
    assert countries_section.content == "Judged answer 3."

    user_prompt = read_sent_messages(route, call_index=0)[1]["content"]
    assert "Section 1\nQuestion" not in user_prompt
    assert "Questions with no data" in user_prompt


def test_invalid_judge_json_is_retried_once_and_the_second_answer_is_used(
    respx_mock, worker_settings
):
    route = mock_ollama_replies(respx_mock, ["not json", build_judge_json([1, 2, 3])])

    update = run_judge(worker_settings, ALL_SUCCESSFUL)

    assert update["brief"].status == BriefStatus.OK
    assert update["judge_report"].used_fallback is False
    assert route.call_count == 2


def test_degraded_brief_says_the_judge_failed_after_the_retry_also_fails(
    respx_mock, worker_settings
):
    route = mock_ollama_replies(respx_mock, ["not json", '{"sections": []}'])

    update = run_judge(worker_settings, ALL_SUCCESSFUL)

    brief = update["brief"]
    assert route.call_count == 2
    assert brief.status == BriefStatus.DEGRADED
    assert "The judge model could not write the brief" in brief.failure_explanation
    assert "invalid answer 2 time" in brief.failure_explanation
    assert brief.summary == ""
    # The workers' data is kept, marked as unassessed.
    assert brief.sections[1].content == "Sunny, 21 C"
    assert brief.sections[1].confidence == 0
    assert update["judge_report"].used_fallback is True


def test_section_the_model_skipped_keeps_the_workers_output_unassessed(
    respx_mock, worker_settings
):
    mock_ollama_replies(respx_mock, [build_judge_json([1, 3])])

    brief = run_judge(worker_settings, ALL_SUCCESSFUL)["brief"]

    assert brief.status == BriefStatus.OK
    assert brief.sections[1].status == SectionStatus.AVAILABLE
    assert brief.sections[1].content == "Sunny, 21 C"
    assert brief.sections[1].confidence == 0
