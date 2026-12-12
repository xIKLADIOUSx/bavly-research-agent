# Bavly Research Agent

Ask a question, answer a clarification if needed, and download a Markdown report with numbered sources. The app uses NVIDIA for language tasks, Tavily for web search and optional MCP tools for the sample project guide.

## Run the research app

From the repository root run `uv sync --locked` and `npm ci` (Node 24 for the filesystem server). If you have no .env, copy .env.example to .env. Fill NVIDIA_API_KEY and TAVILY_API_KEY. Set LANGSMITH_TRACING=true and LANGSMITH_API_KEY for hosted tracing of prompts and evidence.

On Windows, run `./start.ps1` to start the local services in the background. It reuses running services and prints the address when ready. To run in the foreground instead, use separate terminals.

```powershell
uv run uvicorn app.api:app --port 8117
uv run streamlit run app/ui.py --server.port 8507 --server.address 127.0.0.1
```

Open [the app](http://127.0.0.1:8507) or [API docs](http://127.0.0.1:8117/docs). Alternatively run `docker compose up --build` with the same .env and ports. Docker keeps history in a named volume. This is a single-user local prototype. Everyone with access can see the same history and start provider calls.

## How research works

```mermaid
flowchart LR
  Q[User] --> S[Scope]
  S -->|Missing detail| Q
  S --> B[Brief]
  B --> P[Supervisor]
  P --> R[Researchers]
  R --> T[Search or MCP]
  T --> F[Reflect]
  F -->|Gap| R
  F --> C[Compress]
  C -->|Missing topic| P
  C --> W[Cited report]
```

The [five course notebooks](https://github.com/langchain-ai/deep_research_from_scratch/tree/93f35e5d2a51590f9542207a9ff66a01901da5bc) map in order to src/agents/scoping.py, researcher.py, src/tools/mcp_client.py, supervisor.py and src/workflow.py with report_writer.py. The [checklist](docs/checklist.md) tracks the original milestones.

The scope graph asks only for essential details. A supervisor splits the brief into up to three questions with two workers per job and one possible follow-up round. Each researcher has isolated state, up to two retrieval attempts, ranked extracts and a compressed summary. The writer sees both summaries and extracts. Code checks citation IDs against retrieved sources. Check original pages for factual support. A partial failure appears as a warning. If no evidence survives, the job fails.

The application hosts the MCP client. MultiServerMCPClient discovers tools from a Node filesystem server and a Python FastMCP server over stdio (child processes). The host allows only reading the fixed guide or searching its paragraphs. To use Streamable HTTP, run `uv run python mcp_servers/document_server.py --http` and set DOCUMENT_HTTP=1 in the API environment before startup. That client connects to a separately running server on loopback port 8765. Enable the guide in the sidebar when asking about this project.

## Jobs and history

POST /jobs with `{"prompt":"Compare Python lists and tuples","multi":true,"library":false}`. Reuse the returned thread UUID in the next POST to clarify or continue. GET /jobs lists the latest 50 jobs. GET /jobs/{id} returns status and answer, /jobs/{id}/events streams progress via SSE, and /jobs/{id}/report downloads Markdown. The UI polls status. SQLite in artifacts/jobs.sqlite stores conversations across restarts. The model sees the last six turns with shortened answers. Run one API worker. Restarting interrupts active jobs. Completed reports also live under artifacts as UUID-named Markdown files.

## Evaluation

Run `uv run pytest -q` for deterministic checks. Run `uv run python -m evaluation.evaluate 1` for a live paired comparison or omit 1 to run all 20 questions in both modes. This consumes provider quota. Each line in artifacts/evaluation.jsonl records a result or error. Times and usage exclude the judge. Coverage measures paragraphs with citation markers, including limitations. The same model scores factual agreement with extracts, citation support, topical relevance and completeness against expected concepts. These scores need independent review.

## Original Phase 2 exercise

## Setup (PowerShell)

The project pins Python 3.12 in `.python-version`; `uv` manages the virtual
environment and `uv.lock` records exact dependency versions.

```powershell
uv sync --locked
# Only if .env does not already exist:
Copy-Item .env.example .env
```

Set `NVIDIA_API_KEY` in `.env`. Optional `LLM_MODEL`, `LLM_BASE_URL`, and
`LLM_TIMEOUT_SECONDS` override the defaults. Live examples call the configured
NVIDIA endpoint. LangSmith tracing follows your environment configuration;
disable it for a session with `$env:LANGSMITH_TRACING='false'` if desired.

## Run Phase 2

```powershell
# All experiments: synchronous, checkpoint continuation, asynchronous,
# graph update streaming, structured output, and graph export.
uv run python -m examples.phase2 --mode all

# Inspect tool routing and the result of a follow-up in the same thread.
uv run python -m examples.phase2 --mode invoke

# A conceptual question should skip the arithmetic tool.
uv run python -m examples.phase2 --mode invoke --prompt "What is a state reducer?" --follow-up "Explain that more simply."

uv run python -m examples.phase2 --mode ainvoke
uv run python -m examples.phase2 --mode stream
uv run python -m examples.phase2 --mode structured

# Export Mermaid without credentials or network access.
uv run python -m examples.phase2 --mode graph

# A minimal model connection test.
uv run python -m src.LLM

# Deterministic tests: no network or credentials required.
uv run pytest -q
```

Graph export writes `artifacts/phase2-graph.md`, which can be viewed in a
Mermaid-capable Markdown viewer. Generated artifacts are ignored by Git.

## How it works

```mermaid
flowchart TD
    START --> assistant
    assistant -->|AIMessage with tool_calls| tools
    tools -->|ToolMessage| assistant
    assistant -->|AIMessage without tool_calls| END
```

- `HumanMessage` contains the user's input.
- The assistant model returns an `AIMessage`, possibly requesting a tool.
- `ToolNode` validates the arguments, executes `arithmetic`, and returns a
  `ToolMessage` linked to the requested call ID.
- Conditional routing repeats the assistant after tool execution, or ends
  when the model answers directly.
- `add_messages` merges updates into history and replaces a message when an
  existing ID is supplied.
- `InMemorySaver` checkpoints history per `thread_id`. Reuse the same compiled
  graph and thread ID for follow-ups. New CLI processes start fresh memory;
  disk persistence is deferred to a later phase.

`invoke` returns a completed result synchronously. `ainvoke` can be awaited
without blocking the event loop on the model request. `stream` in this example
emits completed **node updates**, rather than individual model tokens.
`LearningSummary` demonstrates Pydantic structured output using function
calling, separately from the conversation graph. Provider support is required.

See [the Phase 2 walkthrough](docs/phase2.md) for the file-by-file study path.

## Scope and limits

The example supports addition and multiplication with finite numbers and uses
a graph recursion limit of 12 in the CLI to stop repeated tool calls. Model
requests have a configurable timeout and one retry. The graph has no search,
filesystem, shell, or database tools. Automated tests use scripted model replies
to check actual tool execution and state behavior; they do not measure model
quality. Live examples require valid credentials and endpoint availability.

The arithmetic demo is independent of the research application.

References: [LangGraph quickstart](https://docs.langchain.com/oss/python/langgraph/quickstart),
[memory](https://docs.langchain.com/oss/python/langgraph/add-memory), and
[structured output](https://docs.langchain.com/oss/python/langchain/structured-output).
