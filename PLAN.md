# PLAN — Multi-agent research brief pipeline

Status: **built**. All seven stages are done; this file records the design and what changed while building. See [README.md](./README.md) for install and run commands.

## 1. Stack

Python 3.12+ · LangGraph · langchain-ollama · httpx + truststore · Pydantic v2 · SQLite (`langgraph-checkpoint-sqlite`) · argparse CLI · pytest + respx.

- **Why:** LangGraph gives parallel fan-out, typed state and SQLite checkpoint/resume out of the box, which is most of the brief. Everything else is the thinnest library that does the job.
- **.NET Core + EF:** not better here. There is no first-class LangGraph equivalent in .NET, and EF solves relational CRUD, which this app does not have (the only persistence is the checkpointer's own SQLite file).

## 2. Hardware and model choice

Measured on this machine:

| Item | Value |
|---|---|
| CPU | Intel i5-1145G7, 4 cores / 8 threads |
| RAM | 31.7 GB installed, 13.3 GB free at time of check |
| GPU | Intel Iris Xe (integrated, no usable VRAM) — inference is **CPU-only** |
| Ollama | not installed at planning time; later installed (0.40.26) with `qwen2.5:3b` |
| Python | 3.13.7 and 3.12 available |

Measured later with `qwen2.5:3b` on this CPU: about 10 tokens per second. A planner call takes 12–35 s, a judge call 40–95 s, and a full run roughly 1.5 to 2 minutes.

Commands to re-check:

```powershell
Get-CimInstance Win32_ComputerSystem | Select-Object @{n='RAM_GB';e={[math]::Round($_.TotalPhysicalMemory/1GB,1)}}
Get-CimInstance Win32_VideoController | Select-Object Name, AdapterRAM
nvidia-smi   # "not found" = no NVIDIA GPU
```

**Decision (after review): `qwen2.5:3b` is the default in `.env.example` and `config.py`; `qwen2.5:7b` is the documented upgrade.** The original recommendation below still describes the trade-off.

**Recommendation: `qwen2.5:7b` (4.7 GB, Q4_K_M) for both planner and judge.**

- Best JSON/structured-output reliability in the 3B–8B class, which is what both nodes depend on.
- One model for both nodes avoids a model swap (reload costs seconds on CPU) between planner and judge.
- RAM is not the limit; the 4-core CPU is. Speed has not been measured on this machine — expect single-digit tokens/second, so a full run will likely take a few minutes.
- **Fast fallback: `qwen2.5:3b` (1.9 GB).** Roughly twice as fast, weaker synthesis. Switch via `.env` only, no code change.
- Model names are per-node settings (`PLANNER_MODEL`, `JUDGE_MODEL`), so mixing (3b planner, 7b judge) is a config change.

Install:

```powershell
irm https://ollama.com/install.ps1 | iex
ollama pull qwen2.5:7b
ollama run qwen2.5:7b "Reply with the word ready" --verbose   # prints eval rate in tokens/s
```

Ollama Cloud is not used; the client is pinned to `http://localhost:11434`.

## 3. Architecture

```
topic (CLI)
   |
   v
[planner]  LLM -> 3-5 sub-questions, each assigned to a worker, plus location/country hints
   |
   |  fan-out (LangGraph Send, one branch per assignment)
   +--> [guardian_worker]   Guardian Open Platform
   +--> [weather_worker]    wttr.in
   +--> [countries_worker]  Countries GraphQL (name lookup) + World Bank (figures by ISO code)
   |
   v  fan-in (results appended to state by a reducer)
[judge]    LLM -> brief, per-section confidence, unavailable sections
   |
   v
brief printed to stdout, state checkpointed in SQLite at every step
```

Key decisions:

- **Workers never raise.** A shared wrapper catches timeouts, HTTP errors and malformed payloads and returns a `WorkerResult` with `status` = `success | failed | empty`, error detail and timing. Failure is data in state, not an exception.
- **Fallback logic is deterministic Python, not the LLM.** Before calling the judge model, code marks failed sections `unavailable` and passes only usable outputs. If no worker succeeded, the LLM is skipped and a structured `degraded` response is built in code.
- **LLM output is validated with Pydantic.** Planner: one retry on invalid JSON, then a fixed default plan (one sub-question per worker). Judge: one retry, then a degraded response that says the judge failed.
- **Resume:** each run has a `run_id` used as the LangGraph `thread_id`. `--resume <run_id>` continues from the last checkpoint.
- **Sync nodes with httpx.** LangGraph runs fan-out branches in parallel threads; async adds complexity with no gain at three workers.
- **LangSmith** is on only when `LANGSMITH_TRACING=true` and a key are set in `.env`. No code path depends on it.
- **Adding a worker** = one client file, one worker file, one registry entry.

## 4. Assumptions

- CLI only for the first version. A minimal API endpoint can be added later on top of the same `run_pipeline` function.
- The planner extracts a location and country from the topic for the weather and countries workers; if it finds none, those workers return `empty`.
- Raw API responses are trimmed before going into state, to keep prompts small for a CPU-only model.
- A Guardian API key is needed for the news worker; without one that worker reports `failed` and the run continues.

Changes found while building stage 2:

- **REST Countries is replaced.** Its keyless API (v1–v4) was retired; v5 needs an account and API key. The countries worker now uses two keyless sources: Countries GraphQL (`countries.trevorblades.com`) to look a country up by name, then the World Bank API by ISO code for population, region and income level.
- **World Bank data is optional enrichment.** If it fails or is slow, the worker still succeeds with the basic facts and says in its output that the World Bank data is unavailable.
- **Country names must match exactly** ("Spain", not "spain"). The planner prompt (stage 4) must ask for the standard English country name.
- **Sub-questions carry optional `search_terms`.** A full question is a poor Guardian search query, so the planner can supply keywords; the question is used when it does not.
- **HTTPS uses the operating system's certificate store** (`truststore`), because Python's bundled certificate list rejects connections that pass through a company proxy.

Changes made while building stage 3:

- **`--location` and `--country` CLI options.** They give the weather and countries workers a place without an LLM, and in stage 4 they override whatever the planner extracts.
- **Brief status has three values:** `ok`, `partial` (some sections unavailable) and `degraded` (nothing usable, the brief only explains what failed).
- **Sections follow the plan order,** not the order workers finish in, and a sub-question with no result at all is reported as unavailable.
- **A worker that finds nothing (`empty`) also gives an unavailable section,** with the reason as its content.

Changes made while building stage 4:

- **A deterministic coverage step runs after the planner model** (`plan_coverage.py`). Measured on `qwen2.5:3b`, the model often finds the place but writes no weather or countries question for it. If a location is known and no weather question exists, one is added; the same for a country and the countries worker. A full plan swaps out a spare question instead of exceeding five.
- **The planner's outcome is kept in state** (`LlmStepReport`: model, duration, whether the fixed plan was used and why). A fallback prints a warning even without `--verbose`.
- **`LLM_TIMEOUT_SECONDS` is the longest silence accepted,** not a limit on the whole call, because Ollama streams its answer. Total time is bounded by a cap on output tokens.
- **Ollama errors are translated:** not running, model not pulled (with the `ollama pull` command), and no answer in time all lead to the fixed plan.

Changes made after the Guardian key allowed live testing, and while building stage 5:

- **Guardian searches use the first two keywords joined with AND** (`guardian_query.py`). Measured live: loose multi-word queries and three or more AND-ed keywords both return off-topic articles.
- **The judge model gives a three-way verdict per section, not a number** (`direct`, `partial`, `none`). Code maps it to confidence 0.9 / 0.5 / 0.1. Measured on `qwen2.5:3b`: asked for a number, it copied the prompt's example value for every section.
- **Unavailable sections are decided in code before the model is called,** and the model is only shown sections that have data. With no usable data the model is not called at all.
- **A failed judge gives a `degraded` brief that keeps the workers' own output,** marked unassessed (confidence 0), and says why the judge failed.
- **A section the model skips keeps the worker's output,** also unassessed, instead of failing the whole brief.
- **The judge reads up to 1200 characters per section in an 8192-token context.** Ollama's default context would silently cut a prompt of this size.

Changes made while building stages 6 and 7:

- **Every run prints its run id first** and saves a checkpoint after every step to `data/checkpoints.sqlite`. `--resume <run_id>` continues from the last checkpoint; finished steps are not repeated (verified by killing a live run inside the judge).
- **Resuming a finished run prints its saved brief** and reruns nothing. An unknown run id is an error and creates no database.
- **State types are registered with the checkpoint serializer** (`CHECKPOINTED_TYPES`). LangGraph restores unlisted types as plain dictionaries, so a new state model must be added to that list; a test fails if one is missing.
- **Run metadata in state is the run id and start time;** model names and step durations are in the planner and judge reports. The total duration shown by `--verbose` covers the current command only and is not saved.
- **LangSmith tracing is switched by copying three settings into the environment** (`tracing.py`). It is forced off unless the flag is true and a key is set, including against stale variables in the shell.
- **Not built:** the `--json` output and the minimal API endpoint mentioned earlier in this plan. `run_pipeline` and `resume_pipeline` are the entry points either would use.

## 5. Folder and file structure

```
agentHarness/
├── .env.example                  Fake values for every setting and secret
├── .gitignore                    Keeps .env, data/ and build output out of git
├── pyproject.toml                Dependencies, package metadata, CLI entry point
├── README.md                     What it does, install/run, architecture diagram, failure example
├── PLAN.md                       This file
├── data/                         SQLite checkpoint file (git-ignored)
├── src/research_brief/
│   ├── __init__.py               Package marker
│   ├── __main__.py               Lets `python -m research_brief` run the CLI
│   ├── config.py                 All settings in one place, loaded from .env
│   ├── cli.py                    Parses and checks the command line arguments
│   ├── run_commands.py           Starts a new run or resumes a saved one, with a resume hint on any stop
│   ├── pipeline.py               run_pipeline(), find_saved_run(), resume_pipeline()
│   ├── tracing.py                Switches optional LangSmith tracing on or off
│   ├── state/
│   │   ├── models.py             Pydantic models: plan, worker task and result, judge output, brief
│   │   └── graph_state.py        Graph state definition and the reducer that merges worker results
│   ├── graph/
│   │   ├── builder.py            Wires nodes and edges into the compiled graph
│   │   ├── routing.py            Fan-out: turns planner assignments into parallel worker branches
│   │   └── checkpointer.py       Opens the SQLite checkpointer and registers the state types
│   ├── nodes/
│   │   ├── planner.py            Planner node: topic -> validated sub-questions and assignments
│   │   ├── plan_coverage.py      Adds a weather or countries question when a known place has none
│   │   ├── planner_fallback.py   Default plan used when the planner model returns invalid output
│   │   ├── judge.py              Judge node: decides in code what can be judged, then asks the model
│   │   ├── judge_synthesis.py    Asks the judge model and combines its verdicts into the brief
│   │   └── judge_fallback.py     Marks unavailable sections and builds the degraded responses
│   ├── workers/
│   │   ├── registry.py           Maps worker names to worker functions
│   │   ├── safe_runner.py        Wrapper that times a worker and converts any error to a WorkerResult
│   │   ├── guardian_worker.py    Answers a sub-question from Guardian articles
│   │   ├── guardian_query.py     Builds the two-keyword AND search text
│   │   ├── weather_worker.py     Answers a sub-question from wttr.in weather data
│   │   └── countries_worker.py   Answers a sub-question from country facts (two sources)
│   ├── clients/
│   │   ├── http_client.py        Shared httpx client: timeout, retry, OS certificate store
│   │   ├── api_errors.py         Friendly error types shared by all clients
│   │   ├── guardian_client.py    Guardian API request and response trimming
│   │   ├── wttr_client.py        wttr.in request and response trimming
│   │   ├── countries_graphql_client.py  Country lookup by name and response trimming
│   │   └── world_bank_client.py  Country profile and population by ISO code
│   ├── llm/
│   │   ├── ollama_chat.py        Creates local Ollama chat models and calls them with friendly errors
│   │   ├── structured_call.py    Calls a model, validates JSON against a Pydantic model, retries once
│   │   └── prompts.py            Planner and judge prompt text
│   ├── reporting/
│   │   ├── brief_formatter.py    Renders the final brief or degraded response as text
│   │   ├── verbose_printer.py    Run, planner, worker and judge lines for --verbose
│   │   ├── run_report.py         Prints a finished run: warnings, verbose details, brief
│   │   └── console.py            Exit codes and error/warning printing
│   └── utils/
│       ├── text.py               Trims text and removes HTML tags
│       └── run_metadata.py       Run id and timestamp
└── tests/
    ├── conftest.py               Blocks real network calls; shared test settings
    ├── sample_payloads.py        Cut-down API responses used by the mocks
    ├── test_cli.py               Brief output, verbose output, warnings, usage errors
    ├── test_models.py            Plan bounds and unknown worker names are rejected
    ├── test_http_client.py       Retry rules, timeout and non-JSON responses (respx mocks)
    ├── test_clients.py           Guardian and wttr.in requests and trimming (respx mocks)
    ├── test_country_clients.py   Countries GraphQL and World Bank requests and trimming (respx mocks)
    ├── test_safe_runner.py       Crash, no-data and long answers become WorkerResults
    ├── test_workers.py           Guardian and weather workers: success, empty, failed (respx mocks)
    ├── test_countries_worker.py  Countries worker, including World Bank being down (respx mocks)
    ├── test_judge.py             Judge model: synthesis, one unavailable section, retry, judge failure
    ├── test_judge_fallback.py    No model call: all workers failed, missing result, missing plan
    ├── test_guardian_query.py    Two keywords joined with AND; question when there are none
    ├── test_routing.py           Fan-out: one Send per sub-question, to the right worker node
    ├── test_graph.py             Whole graph with mocked APIs: partial and degraded briefs
    ├── test_verbose_printer.py   Plan and per-worker status, timing and error text
    ├── ollama_mock.py            Makes respx answer like a local Ollama server
    ├── test_structured_call.py   Valid JSON, invalid JSON triggers a retry, error after the retry fails
    ├── test_planner.py           Planner node: model plan, retry, fixed plan, place overrides
    ├── test_plan_coverage.py     Missing weather/countries questions are added within the limit
    ├── test_graph_resume.py      Resume after a stop, checkpoint file creation, unknown run id
    ├── test_cli_resume.py        CLI offers --resume after a stop and says so when resuming
    └── test_tracing.py           Tracing is on only with flag and key, and forced off otherwise
```

## 6. Build stages

Each stage ended with exact test steps before the next started. All are done.

1. **Skeleton:** `pyproject.toml`, `config.py`, `.env.example`, state models, CLI that echoes the topic.
2. **API clients and workers:** four clients, `safe_runner`, workers runnable without any LLM.
3. **Graph with fan-out:** stub planner (fixed plan), parallel workers, stub judge, `--verbose`.
4. **Planner node:** Ollama, structured output, retry and default plan.
5. **Judge node and fallback:** synthesis, confidence, unavailable sections, degraded response.
6. **Persistence:** SQLite checkpointer, `--resume`.
7. **LangSmith and README:** optional tracing, architecture diagram, failure example, run commands.

## 7. CLI

```powershell
research-brief "Impact of flooding on Valencia tourism"
research-brief "Impact of flooding on Valencia tourism" --verbose
research-brief "Impact of flooding on Valencia tourism" --location Valencia --country Spain
research-brief --resume <run_id>
python -m research_brief "Impact of flooding on Valencia tourism"
```

## 8. Known limits

- `qwen2.5:3b` sometimes writes summary sentences the data does not support. `JUDGE_MODEL=qwen2.5:7b` is the upgrade to try.
- Guardian search is two keywords joined with AND; topics the Guardian has not covered return loosely related articles, which the judge rates low.
- Country names must match the standard English name exactly.
- LangSmith tracing has not been run against a real LangSmith account.
