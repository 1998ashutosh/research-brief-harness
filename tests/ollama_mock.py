"""Helpers that make respx answer like a local Ollama server."""

import json

import httpx

from research_brief.state.models import Plan

OLLAMA_CHAT_URL = "http://localhost:11434/api/chat"


def build_ollama_reply(content: str) -> httpx.Response:
    # Ollama streams its answer as lines of JSON; one final line is enough.
    line = {
        "model": "qwen2.5:3b",
        "created_at": "2026-12-31T18:00:00Z",
        "message": {"role": "assistant", "content": content},
        "done": True,
        "done_reason": "stop",
    }
    return httpx.Response(
        200,
        content=json.dumps(line) + "\n",
        headers={"content-type": "application/x-ndjson"},
    )


def mock_ollama_replies(respx_mock, contents: list[str]):
    """Make Ollama answer with each text in turn; returns the route for assertions."""
    replies = [build_ollama_reply(content) for content in contents]
    return respx_mock.post(OLLAMA_CHAT_URL).mock(side_effect=replies)


def mock_planner_reply(respx_mock, plan: Plan):
    return mock_ollama_replies(respx_mock, [plan.model_dump_json()])


def build_judge_json(
    section_numbers: list[int],
    summary: str = "Judge summary.",
    supports: list[str] | None = None,
) -> str:
    """A valid judge answer with one recognisable answer per section number."""
    sections = []
    for position, number in enumerate(section_numbers):
        support = supports[position] if supports else "direct"
        sections.append(
            {
                "section_number": number,
                "answer": f"Judged answer {number}.",
                "support": support,
            }
        )
    return json.dumps({"sections": sections, "summary": summary})


def mock_planner_then_judge(respx_mock, plan: Plan, judged_section_numbers: list[int]):
    """Ollama is called twice in a run: first by the planner, then by the judge."""
    return mock_ollama_replies(
        respx_mock, [plan.model_dump_json(), build_judge_json(judged_section_numbers)]
    )


def read_sent_messages(route, call_index: int) -> list[dict[str, str]]:
    return json.loads(route.calls[call_index].request.content)["messages"]
