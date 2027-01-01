"""Wires nodes and edges into the compiled graph."""

from collections.abc import Callable
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from research_brief.config import Settings
from research_brief.graph.routing import (
    JUDGE_NODE,
    PLANNER_NODE,
    route_plan_to_workers,
    worker_node_name,
)
from research_brief.nodes.judge import build_judge_node
from research_brief.nodes.planner import build_planner_node
from research_brief.state.graph_state import GraphState
from research_brief.state.models import WorkerTask
from research_brief.workers.registry import WORKER_FUNCTIONS, WorkerFunction


def build_worker_node(
    run_worker: WorkerFunction, settings: Settings
) -> Callable[[Any], dict[str, Any]]:
    """Wrap a worker function as a graph node that receives one WorkerTask."""

    # The parameter is typed Any on purpose: LangGraph reads a node's type
    # hint as a state schema, and a WorkerTask is a message, not graph state.
    def worker_node(task: Any) -> dict[str, Any]:
        worker_result = run_worker(WorkerTask.model_validate(task), settings)
        # A one-item list, so the state reducer can append the results of
        # all parallel branches.
        return {"worker_results": [worker_result]}

    return worker_node


def build_graph(
    settings: Settings, checkpointer: BaseCheckpointSaver | None = None
) -> CompiledStateGraph:
    """Build the graph. With a checkpointer, state is saved after every step."""
    graph_builder = StateGraph(GraphState)
    graph_builder.add_node(PLANNER_NODE, build_planner_node(settings))
    graph_builder.add_node(JUDGE_NODE, build_judge_node(settings))

    worker_node_names = []
    for worker, run_worker in WORKER_FUNCTIONS.items():
        node_name = worker_node_name(worker)
        graph_builder.add_node(node_name, build_worker_node(run_worker, settings))
        # Every worker leads to the judge, which runs once when all are done.
        graph_builder.add_edge(node_name, JUDGE_NODE)
        worker_node_names.append(node_name)

    graph_builder.add_edge(START, PLANNER_NODE)
    graph_builder.add_conditional_edges(
        PLANNER_NODE, route_plan_to_workers, worker_node_names + [JUDGE_NODE]
    )
    graph_builder.add_edge(JUDGE_NODE, END)
    return graph_builder.compile(checkpointer=checkpointer)
