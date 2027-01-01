"""The state that LangGraph passes between nodes and saves at each step."""

from typing import Annotated

from pydantic import BaseModel, Field

from research_brief.state.models import Brief, LlmStepReport, Plan, WorkerResult


def append_worker_results(
    existing_results: list[WorkerResult], new_results: list[WorkerResult]
) -> list[WorkerResult]:
    """Reducer: parallel workers each add their result instead of overwriting."""
    return existing_results + new_results


class GraphState(BaseModel):
    topic: str
    # The run id is also the LangGraph thread id, so it finds the checkpoints.
    run_id: str = ""
    started_at: str = ""
    # Optional places given by the user; they override anything the planner finds.
    location_hint: str | None = None
    country_hint: str | None = None

    plan: Plan | None = None
    planner_report: LlmStepReport | None = None
    worker_results: Annotated[list[WorkerResult], append_worker_results] = Field(
        default_factory=list
    )
    brief: Brief | None = None
    judge_report: LlmStepReport | None = None
