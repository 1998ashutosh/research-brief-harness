from research_brief.graph.routing import JUDGE_NODE, route_plan_to_workers
from research_brief.state.graph_state import GraphState
from research_brief.state.models import Plan, SubQuestion, WorkerName, WorkerTask


def build_state(sub_questions: list[SubQuestion]) -> GraphState:
    plan = Plan(sub_questions=sub_questions, location="Valencia", country="Spain")
    return GraphState(topic="Flooding in Valencia", plan=plan)


def test_each_sub_question_becomes_one_send_to_its_own_worker_node():
    state = build_state(
        [
            SubQuestion(question="News?", worker=WorkerName.GUARDIAN, search_terms="floods"),
            SubQuestion(question="Weather?", worker=WorkerName.WEATHER),
            SubQuestion(question="Facts?", worker=WorkerName.COUNTRIES),
        ]
    )

    sends = route_plan_to_workers(state)

    assert [send.node for send in sends] == [
        "guardian_worker",
        "weather_worker",
        "countries_worker",
    ]
    # Every task carries the plan's places, whichever worker it goes to.
    assert sends[0].arg == WorkerTask(
        question="News?",
        worker=WorkerName.GUARDIAN,
        search_terms="floods",
        location="Valencia",
        country="Spain",
    )
    assert sends[1].arg.location == "Valencia"
    assert sends[2].arg.country == "Spain"


def test_two_sub_questions_for_one_worker_become_two_sends():
    state = build_state(
        [
            SubQuestion(question="News about floods?", worker=WorkerName.GUARDIAN),
            SubQuestion(question="News about tourism?", worker=WorkerName.GUARDIAN),
            SubQuestion(question="Weather?", worker=WorkerName.WEATHER),
        ]
    )

    sends = route_plan_to_workers(state)

    assert [send.node for send in sends] == [
        "guardian_worker",
        "guardian_worker",
        "weather_worker",
    ]
    assert sends[0].arg.question == "News about floods?"
    assert sends[1].arg.question == "News about tourism?"


def test_missing_plan_goes_straight_to_the_judge():
    state = GraphState(topic="Flooding in Valencia")

    assert route_plan_to_workers(state) == JUDGE_NODE
