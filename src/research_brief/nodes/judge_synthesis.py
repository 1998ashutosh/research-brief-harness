"""Asks the judge model for its verdicts and combines them into a brief."""

from research_brief.config import Settings
from research_brief.llm.ollama_chat import create_chat_model
from research_brief.llm.prompts import JUDGE_SYSTEM_PROMPT, build_judge_user_prompt
from research_brief.llm.structured_call import call_for_structured_output
from research_brief.nodes.judge_fallback import (
    NumberedQuestion,
    build_unavailable_section,
    build_unjudged_section,
    is_usable,
    list_unavailable_titles,
)
from research_brief.state.models import (
    Brief,
    BriefSection,
    BriefStatus,
    DataSupport,
    JudgedSection,
    JudgeOutput,
    SectionStatus,
)

# The model gives a three-way verdict; these are the confidence values the
# brief shows for each. Change them here if the scale should be different.
CONFIDENCE_BY_SUPPORT = {
    DataSupport.DIRECT: 0.9,
    DataSupport.PARTIAL: 0.5,
    DataSupport.NONE: 0.1,
}


def ask_model_to_judge(
    topic: str, numbered_questions: list[NumberedQuestion], settings: Settings
) -> JudgeOutput:
    chat_model = create_chat_model(
        settings.judge_model,
        settings,
        JudgeOutput.model_json_schema(),
        settings.judge_max_output_tokens,
        settings.judge_context_tokens,
    )
    # Split in code, so the model only ever sees sections that have data.
    sections_with_data = []
    questions_without_data = []
    for number, sub_question, worker_result in numbered_questions:
        if is_usable(worker_result):
            sections_with_data.append((number, sub_question, worker_result))
        else:
            questions_without_data.append((number, sub_question))

    user_prompt = build_judge_user_prompt(
        topic,
        sections_with_data,
        questions_without_data,
        settings.judge_section_input_max_characters,
    )
    return call_for_structured_output(
        chat_model,
        JUDGE_SYSTEM_PROMPT,
        user_prompt,
        JudgeOutput,
        settings.llm_invalid_output_retries,
    )


def find_judged_section(judge_output: JudgeOutput, number: int) -> JudgedSection | None:
    for judged_section in judge_output.sections:
        if judged_section.section_number == number:
            return judged_section
    return None


def build_judged_brief(
    numbered_questions: list[NumberedQuestion], judge_output: JudgeOutput
) -> Brief:
    """Combine the model's answers with the sections that code marked unavailable."""
    sections = []
    for number, sub_question, worker_result in numbered_questions:
        if not is_usable(worker_result):
            sections.append(build_unavailable_section(sub_question, worker_result))
            continue

        judged_section = find_judged_section(judge_output, number)
        if judged_section is None:
            # The model skipped this section. Its data is kept rather than
            # lost, with the lowest confidence because nobody assessed it.
            sections.append(build_unjudged_section(sub_question, worker_result))
            continue

        sections.append(
            BriefSection(
                title=sub_question.question,
                worker=sub_question.worker,
                content=judged_section.answer,
                status=SectionStatus.AVAILABLE,
                confidence=CONFIDENCE_BY_SUPPORT[judged_section.support],
            )
        )

    unavailable_titles = list_unavailable_titles(sections)
    if unavailable_titles:
        status = BriefStatus.PARTIAL
    else:
        status = BriefStatus.OK
    return Brief(
        status=status,
        summary=judge_output.summary,
        sections=sections,
        unavailable_sections=unavailable_titles,
    )
