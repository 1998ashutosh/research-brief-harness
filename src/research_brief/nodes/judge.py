"""Judge node: decides in code what can be judged, then asks the local LLM."""

import time
from collections.abc import Callable
from typing import Any

from research_brief.config import Settings
from research_brief.llm.ollama_chat import LlmError
from research_brief.nodes.judge_fallback import (
    NO_PLAN_EXPLANATION,
    NOTHING_AVAILABLE_EXPLANATION,
    build_degraded_brief,
    build_judge_failed_brief,
    build_sections_without_judge,
    is_usable,
    number_questions,
)
from research_brief.nodes.judge_synthesis import ask_model_to_judge, build_judged_brief
from research_brief.state.graph_state import GraphState
from research_brief.state.models import LlmStepReport


def build_judge_node(settings: Settings) -> Callable[[GraphState], dict[str, Any]]:
    def judge_worker_results(state: GraphState) -> dict[str, Any]:
        started_at = time.perf_counter()
        llm_called = False
        failure_reason = None

        if state.plan is None:
            brief = build_degraded_brief([], NO_PLAN_EXPLANATION)
        else:
            numbered_questions = number_questions(state.plan, state.worker_results)
            # Decided in code before any model call: with nothing usable
            # there is nothing to synthesize, so the model is not asked.
            usable_results = [
                result for _number, _question, result in numbered_questions if is_usable(result)
            ]
            if not usable_results:
                brief = build_degraded_brief(
                    build_sections_without_judge(numbered_questions),
                    NOTHING_AVAILABLE_EXPLANATION,
                )
            else:
                llm_called = True
                try:
                    judge_output = ask_model_to_judge(
                        state.topic, numbered_questions, settings
                    )
                    brief = build_judged_brief(numbered_questions, judge_output)
                except LlmError as llm_error:
                    failure_reason = str(llm_error)
                    brief = build_judge_failed_brief(numbered_questions, failure_reason)

        report = LlmStepReport(
            model_name=settings.judge_model,
            llm_called=llm_called,
            used_fallback=failure_reason is not None,
            fallback_reason=failure_reason,
            duration_seconds=round(time.perf_counter() - started_at, 3),
        )
        return {"brief": brief, "judge_report": report}

    return judge_worker_results
