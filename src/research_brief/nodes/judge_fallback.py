"""Deterministic failure handling for the judge. No LLM is involved here."""

from research_brief.state.models import (
    Brief,
    BriefSection,
    BriefStatus,
    Plan,
    SectionStatus,
    SubQuestion,
    WorkerResult,
    WorkerStatus,
)

# One planned question with its position in the plan (from 1) and its result.
NumberedQuestion = tuple[int, SubQuestion, WorkerResult | None]

MISSING_RESULT_REASON = "The worker did not report a result."
NO_DETAIL_REASON = "The worker gave no further detail."
NO_PLAN_EXPLANATION = "The planner produced no plan, so no worker ran."
NOTHING_AVAILABLE_EXPLANATION = (
    "No section could be written: every worker failed or found no data. "
    "Each section below gives the reason."
)
# Used for text the judge model never assessed.
UNASSESSED_CONFIDENCE = 0


def find_worker_result(
    sub_question: SubQuestion, worker_results: list[WorkerResult]
) -> WorkerResult | None:
    for worker_result in worker_results:
        same_worker = worker_result.worker == sub_question.worker
        same_question = worker_result.question == sub_question.question
        if same_worker and same_question:
            return worker_result
    return None


def number_questions(plan: Plan, worker_results: list[WorkerResult]) -> list[NumberedQuestion]:
    """Pair each planned question with its result, in plan order.

    Plan order (not the order workers finished in) keeps the brief the same
    on every run, and a question with no result at all is still reported.
    """
    numbered_questions = []
    for number, sub_question in enumerate(plan.sub_questions, start=1):
        worker_result = find_worker_result(sub_question, worker_results)
        numbered_questions.append((number, sub_question, worker_result))
    return numbered_questions


def is_usable(worker_result: WorkerResult | None) -> bool:
    return worker_result is not None and worker_result.status == WorkerStatus.SUCCESS


def build_unavailable_section(
    sub_question: SubQuestion, worker_result: WorkerResult | None
) -> BriefSection:
    """Describe a section that cannot be written, with the reason as its content."""
    if worker_result is None:
        reason = MISSING_RESULT_REASON
    else:
        detail = worker_result.error_detail or NO_DETAIL_REASON
        reason = f"Worker {worker_result.status.value}: {detail}"

    return BriefSection(
        title=sub_question.question,
        worker=sub_question.worker,
        content=reason,
        status=SectionStatus.UNAVAILABLE,
        confidence=0,
    )


def build_unjudged_section(
    sub_question: SubQuestion, worker_result: WorkerResult
) -> BriefSection:
    """Keep a worker's own output when the judge model did not assess it."""
    return BriefSection(
        title=sub_question.question,
        worker=sub_question.worker,
        content=worker_result.trimmed_output,
        status=SectionStatus.AVAILABLE,
        confidence=UNASSESSED_CONFIDENCE,
    )


def build_sections_without_judge(
    numbered_questions: list[NumberedQuestion],
) -> list[BriefSection]:
    sections = []
    for _number, sub_question, worker_result in numbered_questions:
        if is_usable(worker_result):
            sections.append(build_unjudged_section(sub_question, worker_result))
        else:
            sections.append(build_unavailable_section(sub_question, worker_result))
    return sections


def list_unavailable_titles(sections: list[BriefSection]) -> list[str]:
    titles = []
    for section in sections:
        if section.status == SectionStatus.UNAVAILABLE:
            titles.append(section.title)
    return titles


def build_degraded_brief(sections: list[BriefSection], explanation: str) -> Brief:
    """The structured response used when nothing was synthesized."""
    return Brief(
        status=BriefStatus.DEGRADED,
        summary="",
        sections=sections,
        unavailable_sections=list_unavailable_titles(sections),
        failure_explanation=explanation,
    )


def build_judge_failed_brief(
    numbered_questions: list[NumberedQuestion], failure_reason: str
) -> Brief:
    """Degraded response for a failed judge model; the workers' data is kept."""
    explanation = (
        f"The judge model could not write the brief: {failure_reason} "
        "Sections with data show the worker's own output, unassessed."
    )
    return build_degraded_brief(
        build_sections_without_judge(numbered_questions), explanation
    )
