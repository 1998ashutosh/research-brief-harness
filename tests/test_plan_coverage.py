from research_brief.nodes.plan_coverage import ensure_place_workers_are_used
from research_brief.state.models import Plan, SubQuestion, WorkerName


def build_guardian_questions(count: int) -> list[SubQuestion]:
    return [
        SubQuestion(question=f"News question {number}?", worker=WorkerName.GUARDIAN)
        for number in range(1, count + 1)
    ]


def list_workers(plan: Plan) -> list[WorkerName]:
    return [sub_question.worker for sub_question in plan.sub_questions]


def test_known_places_get_a_weather_and_a_countries_question():
    plan = Plan(
        sub_questions=build_guardian_questions(3), location="Valencia", country="Spain"
    )

    covered_plan = ensure_place_workers_are_used(plan)

    assert covered_plan.sub_questions[:3] == plan.sub_questions
    assert covered_plan.sub_questions[3:] == [
        SubQuestion(
            question="What is the current weather and forecast in Valencia?",
            worker=WorkerName.WEATHER,
        ),
        SubQuestion(
            question="What are the key facts about Spain?", worker=WorkerName.COUNTRIES
        ),
    ]


def test_country_alone_adds_a_countries_question_but_no_weather_question():
    plan = Plan(sub_questions=build_guardian_questions(3), country="Turkey")

    covered_plan = ensure_place_workers_are_used(plan)

    assert list_workers(covered_plan)[3:] == [WorkerName.COUNTRIES]


def test_plan_without_places_is_left_unchanged():
    plan = Plan(sub_questions=build_guardian_questions(4))

    assert ensure_place_workers_are_used(plan) == plan


def test_workers_that_already_have_a_question_are_not_given_another():
    plan = Plan(
        sub_questions=[
            SubQuestion(question="News?", worker=WorkerName.GUARDIAN),
            SubQuestion(question="Weather?", worker=WorkerName.WEATHER),
            SubQuestion(question="Facts?", worker=WorkerName.COUNTRIES),
        ],
        location="Valencia",
        country="Spain",
    )

    assert ensure_place_workers_are_used(plan) == plan


def test_full_plan_swaps_spare_questions_and_stays_within_five():
    plan = Plan(
        sub_questions=build_guardian_questions(5), location="Valencia", country="Spain"
    )

    covered_plan = ensure_place_workers_are_used(plan)

    assert list_workers(covered_plan) == [
        WorkerName.GUARDIAN,
        WorkerName.GUARDIAN,
        WorkerName.GUARDIAN,
        WorkerName.COUNTRIES,
        WorkerName.WEATHER,
    ]


def test_full_plan_never_removes_a_workers_only_question():
    plan = Plan(
        sub_questions=build_guardian_questions(4)
        + [SubQuestion(question="Weather?", worker=WorkerName.WEATHER)],
        location="Valencia",
        country="Spain",
    )

    covered_plan = ensure_place_workers_are_used(plan)

    # The single weather question stays; a spare guardian question is swapped.
    assert list_workers(covered_plan) == [
        WorkerName.GUARDIAN,
        WorkerName.GUARDIAN,
        WorkerName.GUARDIAN,
        WorkerName.COUNTRIES,
        WorkerName.WEATHER,
    ]
