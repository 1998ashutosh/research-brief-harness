import httpx

from research_brief.nodes.planner import build_planner_node
from research_brief.nodes.planner_fallback import build_default_plan
from research_brief.state.graph_state import GraphState
from research_brief.state.models import Plan, SubQuestion, WorkerName
from tests.ollama_mock import OLLAMA_CHAT_URL, mock_ollama_replies, mock_planner_reply

TOPIC = "Flooding in Valencia"
INVALID_PLAN_JSON = '{"sub_questions": []}'

MODEL_PLAN = Plan(
    sub_questions=[
        SubQuestion(
            question="What caused the floods in Valencia?",
            worker=WorkerName.GUARDIAN,
            search_terms="Valencia floods",
        ),
        SubQuestion(question="What is the weather in Valencia?", worker=WorkerName.WEATHER),
        SubQuestion(question="What are the key facts about Spain?", worker=WorkerName.COUNTRIES),
    ],
    location="Valencia",
    country="Spain",
)


def run_planner(settings, **state_fields) -> dict:
    planner_node = build_planner_node(settings)
    return planner_node(GraphState(topic=TOPIC, **state_fields))


def test_valid_model_plan_is_used(respx_mock, worker_settings):
    route = mock_planner_reply(respx_mock, MODEL_PLAN)

    update = run_planner(worker_settings)

    assert update["plan"] == MODEL_PLAN
    assert update["planner_report"].used_fallback is False
    assert update["planner_report"].model_name == "qwen2.5:3b"
    assert route.call_count == 1


def test_invalid_plan_is_retried_once_and_the_second_answer_is_used(
    respx_mock, worker_settings
):
    route = mock_ollama_replies(
        respx_mock, [INVALID_PLAN_JSON, MODEL_PLAN.model_dump_json()]
    )

    update = run_planner(worker_settings)

    assert update["plan"] == MODEL_PLAN
    assert update["planner_report"].used_fallback is False
    assert route.call_count == 2


def test_fixed_plan_is_used_after_the_retry_also_fails(respx_mock, worker_settings):
    route = mock_ollama_replies(respx_mock, [INVALID_PLAN_JSON, "not json"])

    update = run_planner(worker_settings)

    assert update["plan"] == build_default_plan(TOPIC)
    assert update["planner_report"].used_fallback is True
    assert "invalid answer 2 time" in update["planner_report"].fallback_reason
    assert route.call_count == 2


def test_fixed_plan_is_used_when_ollama_is_not_running(respx_mock, worker_settings):
    respx_mock.post(OLLAMA_CHAT_URL).mock(side_effect=httpx.ConnectError("refused"))

    update = run_planner(worker_settings)

    assert update["plan"] == build_default_plan(TOPIC)
    assert "Ollama is not reachable" in update["planner_report"].fallback_reason


def test_fixed_plan_names_the_pull_command_when_the_model_is_missing(
    respx_mock, worker_settings
):
    respx_mock.post(OLLAMA_CHAT_URL).mock(
        return_value=httpx.Response(404, json={"error": "model 'qwen2.5:3b' not found"})
    )

    update = run_planner(worker_settings)

    assert "ollama pull qwen2.5:3b" in update["planner_report"].fallback_reason


def test_user_places_override_the_model_and_placeholder_words_become_empty(
    respx_mock, worker_settings
):
    plan_with_placeholder = MODEL_PLAN.model_copy(
        update={"location": "Madrid", "country": " None "}
    )
    mock_planner_reply(respx_mock, plan_with_placeholder)

    update = run_planner(worker_settings, location_hint="Valencia")

    assert update["plan"].location == "Valencia"
    assert update["plan"].country is None


def test_place_given_by_the_user_gets_its_worker_even_if_the_model_skipped_it(
    respx_mock, worker_settings
):
    news_only_plan = Plan(
        sub_questions=[
            SubQuestion(question=f"News question {number}?", worker=WorkerName.GUARDIAN)
            for number in range(1, 4)
        ]
    )
    mock_planner_reply(respx_mock, news_only_plan)

    update = run_planner(worker_settings, country_hint="South Korea")

    added_workers = [sub_question.worker for sub_question in update["plan"].sub_questions[3:]]
    assert added_workers == [WorkerName.COUNTRIES]
    assert update["plan"].sub_questions[3].question == "What are the key facts about South Korea?"


def test_user_places_are_kept_when_the_fixed_plan_is_used(respx_mock, worker_settings):
    respx_mock.post(OLLAMA_CHAT_URL).mock(side_effect=httpx.ConnectError("refused"))

    update = run_planner(worker_settings, location_hint="Valencia", country_hint="Spain")

    assert update["plan"].location == "Valencia"
    assert update["plan"].country == "Spain"
