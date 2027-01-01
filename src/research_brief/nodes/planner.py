"""Planner node: asks the local LLM to turn the topic into sub-questions."""

import time
from collections.abc import Callable
from typing import Any

from research_brief.config import Settings
from research_brief.llm.ollama_chat import LlmError, create_chat_model
from research_brief.llm.prompts import PLANNER_SYSTEM_PROMPT, build_planner_user_prompt
from research_brief.llm.structured_call import call_for_structured_output
from research_brief.nodes.plan_coverage import ensure_place_workers_are_used
from research_brief.nodes.planner_fallback import build_default_plan
from research_brief.state.graph_state import GraphState
from research_brief.state.models import LlmStepReport, Plan

# Small models sometimes write these words instead of leaving a place empty.
WORDS_MEANING_NO_PLACE = {"", "null", "none", "n/a", "unknown"}


def clean_place(place: str | None) -> str | None:
    if place is None:
        return None
    stripped_place = place.strip()
    if stripped_place.lower() in WORDS_MEANING_NO_PLACE:
        return None
    return stripped_place


def apply_place_hints(
    plan: Plan, location_hint: str | None, country_hint: str | None
) -> Plan:
    """A place given by the user always wins over the one the model chose."""
    return plan.model_copy(
        update={
            "location": clean_place(location_hint) or clean_place(plan.location),
            "country": clean_place(country_hint) or clean_place(plan.country),
        }
    )


def ask_model_for_plan(state: GraphState, settings: Settings) -> Plan:
    chat_model = create_chat_model(
        settings.planner_model,
        settings,
        Plan.model_json_schema(),
        settings.planner_max_output_tokens,
    )
    user_prompt = build_planner_user_prompt(
        state.topic, state.location_hint, state.country_hint
    )
    return call_for_structured_output(
        chat_model,
        PLANNER_SYSTEM_PROMPT,
        user_prompt,
        Plan,
        settings.llm_invalid_output_retries,
    )


def build_planner_node(settings: Settings) -> Callable[[GraphState], dict[str, Any]]:
    def plan_research(state: GraphState) -> dict[str, Any]:
        started_at = time.perf_counter()
        fallback_reason = None
        try:
            plan = ask_model_for_plan(state, settings)
        except LlmError as llm_error:
            # The run continues with a fixed plan; the reason is kept in the
            # state so the user can see the model was not used.
            fallback_reason = str(llm_error)
            plan = build_default_plan(state.topic)

        report = LlmStepReport(
            model_name=settings.planner_model,
            used_fallback=fallback_reason is not None,
            fallback_reason=fallback_reason,
            duration_seconds=round(time.perf_counter() - started_at, 3),
        )
        plan = apply_place_hints(plan, state.location_hint, state.country_hint)
        return {
            "plan": ensure_place_workers_are_used(plan),
            "planner_report": report,
        }

    return plan_research
