"""Fan-out: turns the planner's assignments into parallel worker branches."""

from langgraph.types import Send

from research_brief.state.graph_state import GraphState
from research_brief.state.models import WorkerName, WorkerTask

PLANNER_NODE = "planner"
JUDGE_NODE = "judge"


def worker_node_name(worker: WorkerName) -> str:
    return f"{worker.value}_worker"


def route_plan_to_workers(state: GraphState) -> list[Send] | str:
    """Return one Send per sub-question; LangGraph runs them in parallel."""
    if state.plan is None:
        # Without a plan no worker can run. Going straight to the judge lets
        # it report the problem in the brief instead of the run ending empty.
        return JUDGE_NODE

    sends = []
    for sub_question in state.plan.sub_questions:
        task = WorkerTask(
            question=sub_question.question,
            worker=sub_question.worker,
            search_terms=sub_question.search_terms,
            location=state.plan.location,
            country=state.plan.country,
        )
        sends.append(Send(worker_node_name(sub_question.worker), task))
    return sends
