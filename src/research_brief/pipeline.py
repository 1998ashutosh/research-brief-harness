"""Starts and resumes pipeline runs. The CLI and any future API call this."""

from dataclasses import dataclass
from typing import Any

from research_brief.config import Settings
from research_brief.graph.builder import build_graph
from research_brief.graph.checkpointer import (
    checkpoint_database_exists,
    open_checkpointer,
)
from research_brief.state.graph_state import GraphState
from research_brief.utils.run_metadata import create_run_id, current_timestamp

TRACE_RUN_NAME = "research-brief"


class UnknownRunError(Exception):
    """Raised when no saved run has the given run id."""


@dataclass(frozen=True)
class SavedRun:
    run_id: str
    topic: str
    # Graph steps that have not finished yet; empty when the run completed.
    pending_steps: tuple[str, ...]

    @property
    def is_finished(self) -> bool:
        return len(self.pending_steps) == 0


def build_run_config(run_id: str) -> dict[str, Any]:
    return {
        # LangGraph files checkpoints under a thread id; the run id is used for it.
        "configurable": {"thread_id": run_id},
        # Only used to label the run in LangSmith when tracing is on.
        "run_name": TRACE_RUN_NAME,
        "metadata": {"run_id": run_id},
    }


def build_unknown_run_error(run_id: str) -> UnknownRunError:
    return UnknownRunError(
        f'No saved run has the id "{run_id}". '
        "The run id is printed at the start of every run."
    )


def run_pipeline(
    topic: str,
    settings: Settings,
    location_hint: str | None = None,
    country_hint: str | None = None,
    run_id: str | None = None,
) -> GraphState:
    """Run a topic through the graph, saving a checkpoint after every step."""
    initial_state = GraphState(
        topic=topic,
        run_id=run_id or create_run_id(),
        started_at=current_timestamp(),
        location_hint=location_hint,
        country_hint=country_hint,
    )
    with open_checkpointer(settings.checkpoint_db_path) as checkpointer:
        graph = build_graph(settings, checkpointer)
        final_values = graph.invoke(initial_state, build_run_config(initial_state.run_id))
    # LangGraph returns plain values; validating gives callers typed access.
    return GraphState.model_validate(final_values)


def find_saved_run(run_id: str, settings: Settings) -> SavedRun:
    """Describe a saved run without running anything, or raise UnknownRunError."""
    # Checked first so that asking about a run never creates an empty database.
    if not checkpoint_database_exists(settings.checkpoint_db_path):
        raise build_unknown_run_error(run_id)

    with open_checkpointer(settings.checkpoint_db_path) as checkpointer:
        graph = build_graph(settings, checkpointer)
        snapshot = graph.get_state(build_run_config(run_id))

    if not snapshot.values:
        raise build_unknown_run_error(run_id)
    return SavedRun(
        run_id=run_id,
        topic=snapshot.values.get("topic", ""),
        pending_steps=tuple(snapshot.next),
    )


def resume_pipeline(run_id: str, settings: Settings) -> GraphState:
    """Continue a saved run from its last checkpoint; finished steps do not rerun."""
    saved_run = find_saved_run(run_id, settings)
    with open_checkpointer(settings.checkpoint_db_path) as checkpointer:
        graph = build_graph(settings, checkpointer)
        run_config = build_run_config(run_id)
        if saved_run.is_finished:
            final_values = graph.get_state(run_config).values
        else:
            # Passing no input tells LangGraph to continue the saved run.
            final_values = graph.invoke(None, run_config)
    return GraphState.model_validate(final_values)
