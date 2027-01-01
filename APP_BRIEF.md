I want to build:
A multi-agent research brief pipeline that takes a topic, splits it into sub-questions, runs parallel workers against public APIs, and produces a synthesized brief with a judge that handles worker failures.

Who will use it:
Me (solo developer), plus anyone who clones the GitHub repo to run it locally.

What it should do (main things, in any words you like):

Take a research topic as input (CLI argument or minimal API endpoint).

Use a planner node (local LLM via Ollama) to decompose the topic into 3–5 sub-questions and assign each to a worker.

Run parallel worker nodes, each targeting a different public API:

The Guardian Open Platform (news articles)

wttr.in (weather context for a relevant location)

REST Countries (geographic metadata)

Use an output judge node (local LLM via Ollama) to compare worker outputs, synthesize a brief, and assign confidence per section.

Judge must include fallback logic: if a worker fails, times out, or returns malformed output, log the failure in state, mark that section "unavailable", and synthesize from remaining outputs. If all workers fail, return a structured "degraded" response explaining what failed.

Persist graph state (SQLite checkpointer) so runs can resume after failure.

Enable LangSmith tracing (optional, via env vars) for observability.

Provide a --verbose flag that prints per-worker status, timing, and error details.

What information does it store or show?

Input topic

Planner output: sub-questions and worker assignments

Worker outputs: raw API responses (trimmed), status (success/failed/empty), error details, timing

Judge output: synthesized brief, per-section confidence, list of degraded/unavailable sections

Run metadata: timestamp, model names, total duration

Persisted graph state in SQLite (checkpoint per run)

Does it need to connect to anything?

Ollama (local LLM runtime) — required, runs locally

The Guardian Open Platform API — free tier, requires API key (store in .env)

wttr.in — no key required

REST Countries API — no key required

LangSmith (optional tracing) — requires API key in .env

SQLite — local file, no external service

Stack preference (ask the AI to confirm or propose better):
Preferred: Python + LangGraph + Ollama + httpx/requests + SQLite + Pydantic for state schema.
Ask Copilot to confirm this is the best feasible stack for this scenario, or propose an alternative with one-sentence justification. Also ask whether .NET Core EF as backend would be better here and why (one sentence).

Constraints:

Must run on a normal computer with no paid services.

No secrets in code; all keys in .env with .env.example provided.

Split code by responsibility (graph definition, nodes, API clients, state schema, config, CLI).

One file = one job; split files approaching ~150 lines.

README must include architecture diagram, failure example, and exact run commands.