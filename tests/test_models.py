import pytest
from pydantic import ValidationError

from research_brief.state.models import Plan, SubQuestion, WorkerName


def build_sub_questions(count: int) -> list[SubQuestion]:
    return [
        SubQuestion(question=f"Question {number}", worker=WorkerName.GUARDIAN)
        for number in range(count)
    ]


@pytest.mark.parametrize("count", [2, 6])
def test_plan_rejects_sub_question_count_outside_three_to_five(count):
    with pytest.raises(ValidationError):
        Plan(sub_questions=build_sub_questions(count))


def test_plan_rejects_unknown_worker():
    with pytest.raises(ValidationError):
        Plan.model_validate(
            {"sub_questions": [{"question": "Q", "worker": "wikipedia"}] * 3}
        )
