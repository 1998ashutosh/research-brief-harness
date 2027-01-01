# AgentHarness: Fault-Tolerant Multi-Agent Research Engine

A command line tool that turns a topic into a short research brief using
agents that run entirely on your own computer.

You give it a topic. A local LLM splits it
into sub-questions, workers fetch data from public APIs in parallel, and a
second LLM step judges the results and writes the brief. If a worker fails,
the brief says which section is unavailable and why, and still uses the rest.

No paid services are needed. Ollama Cloud is not used.

## Architecture
(IMP: Click below link for breif and instant visual experience about the complete Project! Hope you like it!)
**[Preview the interactive architecture diagram](https://1998ashutosh.github.io/research-brief-harness/ARCHITECTURE.html)** - 11 core
components, the primary execution path, external dependencies, and trust boundaries.
Open the live preview directly in your browser; no download or installation is needed.

**********************************************
For offline viewing, download the root [standalone HTML file](./ARCHITECTURE.html)
and open it in your browser. The editable [Archify specification](./ARCHITECTURE.json)
is alongside it.
The diagram below renders directly on GitHub.

## How it works

```mermaid
flowchart TD
    topic([Topic]) --> planner
    planner["Planner (local LLM)<br/>3 to 5 sub-questions, each given to a worker<br/>fallback: fixed plan"]
    planner -->|one branch per sub-question, in parallel| guardian
    planner --> weather
    planner --> countries
    guardian["Guardian worker<br/>news articles"]
    weather["Weather worker<br/>wttr.in"]
    countries["Countries worker<br/>Countries GraphQL + World Bank"]
    guardian --> check
    weather --> check
    countries --> check
    check{"Code, not the LLM:<br/>mark failed or empty sections unavailable"}
    check -->|at least one section has data| judge
    check -->|nothing has data| degraded
    judge["Judge (local LLM)<br/>answer and confidence per section, summary"]
    judge -->|valid answer| brief([Brief: ok or partial])
    judge -->|invalid twice, or model unavailable| degraded([Brief: degraded, explains what failed])
```

State is saved to a SQLite file after every step, so a run that stops can
be continued with `--resume`.

Three rules shape the design:

- **Failures are data, not crashes.** A worker never raises. A timeout, an
  HTTP error or an unexpected response becomes a result with a status
  (`success`, `failed` or `empty`), an error message and a timing.
- **Guarantees live in code, not in the LLM.** Which sections are
  unavailable is decided in Python before the judge model is called. If no
  worker produced data, the model is not called at all.
- **LLM output is never trusted.** It must match a schema. One retry on an
  invalid answer, then a fallback: a fixed plan for the planner, a degraded
  brief for the judge.

## Install

You need Python 3.12 or newer and [Ollama](https://ollama.com/download).

```powershell
# 1. Ollama and the model (1.9 GB)
irm https://ollama.com/install.ps1 | iex
ollama pull qwen2.5:3b

# 2. The app, in a virtual environment
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"

# 3. Your settings
Copy-Item .env.example .env
```

Then open `.env` and replace the value of `GUARDIAN_API_KEY` with a free key
from <https://open-platform.theguardian.com/access/>. Without a key the app
still runs; the news sections are reported as unavailable.

On macOS or Linux, install Ollama from its website, use
`python3 -m venv .venv`, `source .venv/bin/activate` and `cp .env.example .env`.

## Run

```powershell
research-brief "Flooding in Valencia" --verbose
```

`python -m research_brief "..."` does the same if the `research-brief`
command is not found.

Expected output (wording differs between runs; on a 4-core laptop CPU a run
takes roughly 1 to 2 minutes, most of it in the two model calls). This is
from a real run:

```
Run id: 20261231-203457-469be4
Run: 20261231-203457-469be4, started 2026-12-31T20:34:57+01:00, this command took 126.9s
Planner: qwen2.5:3b, 31.12s
Plan (5 sub-questions):
  1. [guardian] What is the current situation with the flooding in Valencia?
  2. [guardian] How are local authorities responding to the flooding in Valencia?
  3. [guardian] What are the expected impacts of the flooding in Valencia?
  4. [countries] What are the key facts about Spain?
  5. [weather] What is the current weather and forecast in Valencia?
  Places: location=Valencia, country=Spain
Workers:
  guardian  success     0.89s
  guardian  success     1.12s
  guardian  success     0.57s
  countries success     1.27s
  weather   success     0.38s
Judge: qwen2.5:3b, 94.47s

=== Research brief ===
Topic: Flooding in Valencia
Status: ok
Summary: The current situation with flooding in Valencia is severe, as evidenced by the 2026 events. ...

## What is the current situation with the flooding in Valencia? [guardian] (confidence 0.10)
The data does not say what the current situation with the flooding in Valencia is, but it mentions severe flooding in Valencia and the Alicante region in October 2026.

...

## What are the key facts about Spain? [countries] (confidence 0.90)
Spain is a country in Europe with a population of 49,359,198 in 2025, a high income level, and the capital city is Madrid.
```

### Options

| Option | What it does |
|---|---|
| `--verbose` | Also prints the run id and start time, the plan, each worker's status, timing and error, and the planner and judge timings. |
| `--location Valencia` | Fixes the place for the weather worker. Overrides what the planner finds. |
| `--country Spain` | Fixes the country for the countries worker. Use the standard English name ("United States", not "USA"). |
| `--resume RUN_ID` | Continues a saved run from its last checkpoint. |

### Resume a stopped run

Every run prints its run id first. If the run stops (Ctrl+C, a crash, a
closed terminal), continue it:

```powershell
research-brief --resume 20261231-203105-81472d --verbose
```

```
Resuming run 20261231-203105-81472d ("Impact of flooding on Valencia tourism") from its last checkpoint. Next step: judge.
```

Steps that had finished are not repeated: in this example the planner and
the workers are read from the checkpoint and only the judge runs.
Resuming a run that already finished prints its saved brief. An unknown
run id gives an error message and nothing is created.

Checkpoints are stored in `data/checkpoints.sqlite`. They contain topics
and fetched data, not API keys. Delete the file to clear all saved runs.

## When things fail

The brief has one of three statuses:

| Status | Meaning |
|---|---|
| `ok` | Every section has data and was judged. |
| `partial` | Some sections are unavailable; the rest were judged. |
| `degraded` | Nothing was synthesized: no worker produced data, or the judge model failed. The brief explains which. |

Each judged section has a confidence value. The judge model gives a
verdict on how well the data answers the question, and code maps it to a
number: `direct` 0.90, `partial` 0.50, `none` 0.10. A section the model
did not assess shows 0.00.

### Example: one worker fails

With a Guardian key that the API rejects, the news worker fails and the
run continues. This is real output, shortened:

```
Workers:
  guardian  failed      0.92s  The Guardian returned HTTP 401. Check the API key in .env.
  guardian  failed      1.30s  The Guardian returned HTTP 401. Check the API key in .env.
  guardian  failed      1.80s  The Guardian returned HTTP 401. Check the API key in .env.
  countries success     1.65s
  weather   success     0.50s
Judge: qwen2.5:3b, 32.95s

=== Research brief ===
Topic: Flooding in Valencia
Status: partial
Summary: Spain is a European country with a large population and Euro currency. The current weather in Valencia is clear with temperatures around 11°C and humidity at 47%. The forecast predicts temperatures ranging from 5 to 16°C for the next two days. No information is provided about the flooding situation or local authorities' response in Valencia.

## What is the current situation with the flooding in Valencia? [guardian] (UNAVAILABLE)
Worker failed: The Guardian returned HTTP 401. Check the API key in .env.

...

## What is the current weather and forecast in Valencia? [weather] (confidence 0.90)
The current weather in Valencia is clear with temperatures around 11°C and humidity at 47%. The forecast predicts temperatures ranging from 5 to 16°C for the next two days.

Unavailable sections:
  - What is the current situation with the flooding in Valencia?
  - How are local authorities responding to the flooding in Valencia?
  - What are the expected impacts of the flooding in Valencia?
```

With no key at all the message is `GUARDIAN_API_KEY is not set` and no
request is made.

### Example: the judge model fails

If the judge model is not installed, the brief is degraded but keeps the
data the workers collected:

```
Judge: failed after 0.01s (no-such-model:1b): The model "no-such-model:1b" is not in Ollama. Run: ollama pull no-such-model:1b

=== Research brief ===
Topic: Flooding in Valencia
Status: degraded
What went wrong: The judge model could not write the brief: The model "no-such-model:1b" is not in Ollama. Run: ollama pull no-such-model:1b Sections with data show the worker's own output, unassessed.
```

### Other failures and what you see

| What happens | What the app does |
|---|---|
| Ollama is not running, or the planner model is missing | Prints a warning, uses a fixed plan (one question per worker) and continues. |
| The planner returns invalid JSON twice | Same: warning, fixed plan. |
| A public API times out or returns an error | That worker is retried, then reported `failed`; its section is unavailable. |
| The World Bank API is down | The countries section is still written from the basic facts and says the World Bank data is missing. |
| Every worker fails or finds nothing | The judge model is not called; a degraded brief lists each reason. |

## Known limits

- **A 3B model makes mistakes.** `qwen2.5:3b` sometimes writes a summary
  that says more than the data supports, and it can miscopy a number: in
  one run it wrote Spain's population as 493,591,980 when the data said
  49,359,198, and still rated the section 0.90. The confidence value
  reflects whether the data is on topic, not whether the text is accurate.
  Treat the brief as a starting point. A larger judge model helps (see
  below).
- **News search is keyword based.** The Guardian worker searches with two
  keywords joined with AND. For topics the Guardian has not covered it
  returns loosely related articles, which the judge then rates as low
  confidence.
- **Country names must match exactly.** "Spain" works; "spain" and "USA" do
  not.

## Folder guide

```
src/research_brief/
  cli.py            Parses the command line
  run_commands.py   Starts a new run or resumes a saved one
  pipeline.py       run_pipeline / resume_pipeline: the entry points for any front end
  config.py         Every setting, loaded from .env
  tracing.py        Optional LangSmith tracing switch
  state/            Data models and the graph state
  graph/            How the nodes are wired, fan-out routing, SQLite checkpointer
  nodes/            Planner and judge, with their code-only fallbacks
  workers/          One worker per data source, plus the wrapper that catches failures
  clients/          One HTTP client per public API, plus shared retry and errors
  llm/              Ollama access, schema-validated calls, prompt text
  reporting/        Turns results into terminal text
  utils/            Small helpers (text trimming, run ids)
tests/              All HTTP is mocked, including Ollama; no test uses the network
data/               Saved checkpoints (created on first run, ignored by git)
PLAN.md             Design decisions and what was learned while building
```

## Change common things

**Use a bigger model for the judge.** Pull it, then set it in `.env`:

```powershell
ollama pull qwen2.5:7b
```

```
JUDGE_MODEL=qwen2.5:7b
```

`PLANNER_MODEL` works the same way. The 7B model is 4.7 GB and slower on a
CPU; any Ollama model that supports JSON schema output can be used.

**Change what the models are told.** All prompt text is in
`src/research_brief/llm/prompts.py`.

**Change the confidence numbers.** Edit `CONFIDENCE_BY_SUPPORT` in
`src/research_brief/nodes/judge_synthesis.py`.

**Change the text of the brief.** The layout is in
`src/research_brief/reporting/brief_formatter.py`; the `--verbose` lines
are in `verbose_printer.py`. The terminal output has no colors.

**Change timeouts, retries and limits.** Set them in `.env`
(see `.env.example`). Every setting and its default is in
`src/research_brief/config.py`.

**Add a worker** (for example a Wikipedia worker):

1. `clients/wikipedia_client.py`: fetch and trim the API response, using
   `fetch_json` from `http_client.py`.
2. `workers/wikipedia_worker.py`: an `answer_from_wikipedia(task, settings)`
   function that returns text, and a `run_wikipedia_worker` that passes it
   to `run_worker_safely`. Copy `weather_worker.py` as a template.
3. `state/models.py`: add `WIKIPEDIA = "wikipedia"` to `WorkerName`.
4. `workers/registry.py`: add one line to `WORKER_FUNCTIONS`. The graph
   creates the node from this table.
5. `llm/prompts.py`: describe the worker in `PLANNER_SYSTEM_PROMPT` so the
   planner can assign questions to it, and add it to
   `WORKER_DATA_DESCRIPTIONS` (the judge prompt needs an entry for every
   worker).
6. Add tests with respx mocks, as in `tests/test_workers.py`.

## Optional: LangSmith tracing

Tracing is off by default and nothing depends on it. To see each run's
steps in [LangSmith](https://smith.langchain.com), set both values in
`.env`:

```
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your-real-key
LANGSMITH_PROJECT=research-brief
```

With tracing on, the topic, the prompts and the fetched data of every run
are sent to LangSmith's servers. If the flag is `true` but the key is
empty, the app prints a warning and stays off.

## Tests

```powershell
python -m pytest -q
```

Expected: all tests pass in a few seconds. Every HTTP call is mocked with
respx, including the calls to Ollama, and any unmocked call fails the test.

## Before sharing

Keys belong in `.env` only. `.env` and `data/` are ignored by git;
`.env.example` is committed, so it must only ever contain fake values.
