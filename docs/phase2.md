# Phase 2: core concepts and experiments

The acceptance target is a stateful agent that chooses whether to call a tool.
Study the implementation in this order, then run the experiments yourself.

| Checklist concept | Implementation | Experiment |
| --- | --- | --- |
| `invoke`, `ainvoke`, `stream` | `examples/phase2.py` | Run each matching `--mode` and compare output timing and shape |
| Pydantic structured output | `src/schemas.py`, `--mode structured` | Inspect the returned `LearningSummary` fields |
| Custom tool and binding | `src/tools/arithmetic.py`, `model.bind_tools` in `src/graph.py` | Multiply 17 by 23 and inspect `tool_calls` |
| Message types | `examples/phase2.py` prints concrete class names | Follow HumanMessage → AIMessage → ToolMessage → AIMessage |
| Manual StateGraph | `src/graph.py` | Read `build_graph` from model binding to compilation |
| Nodes and edges | `assistant`, `tools`, `START`, `END` | Follow the Mermaid diagram in the README |
| Conditional routing | `tools_condition` | Compare a greeting with a calculation |
| Reducers | `src/state.py` | Read the same-ID replacement test in `tests/test_phase2.py` |
| Checkpointing | `InMemorySaver`, CLI thread config | Run the default `invoke` demo and inspect the eight saved messages |
| Visualization | `graph.get_graph().draw_mermaid()` | Open `artifacts/phase2-graph.md` after `--mode graph` |

## 1. State and reducers

Each node returns a partial state update. It does not need to return all prior
messages. The `Annotated[..., add_messages]` declaration tells LangGraph how
to merge the new messages into existing history. Without that reducer, a new
message list would replace the previous one. Existing message IDs are updated
in place, while new IDs append to the list.

## 2. Model decisions and tool execution

Binding a tool supplies its name, description, and input schema to the model;
binding alone does not execute Python. An AIMessage's `tool_calls` is the model's
request. `ToolNode` executes the actual Python tool and adds a ToolMessage.
The next assistant invocation receives that result and can answer the user.

The graph routes to `END` if the assistant has no tool calls. Both greetings
and conceptual questions should take this direct path. The system prompt asks
the model to use arithmetic for every addition and multiplication calculation.
Tests prescribe model decisions so routing can be checked independently of
provider variability; live runs demonstrate the configured model's decisions.

## 3. Sync, async, and streaming

Both synchronous and asynchronous assistant functions use the same prompt and
history. `RunnableLambda` selects the appropriate function for the graph call.
The async function awaits `bound_model.ainvoke`. `ToolNode` also supports async
execution. The streaming demo uses `stream_mode="updates"`, so you see an
assistant update, a tool update, then the final assistant update.

## 4. Checkpoint continuation

The CLI supplies a unique `thread_id` for each experiment. In `invoke` mode,
it reuses that thread for a follow-up. The default example multiplies 17 by 23
to get 391, then asks to add 10 to the earlier result, giving 401. Only the new
HumanMessage is submitted on the second call; checkpointing supplies history.
A different thread cannot see that conversation. In-memory checkpoints vanish
when the program exits.

## 5. Structured output

`model.with_structured_output(LearningSummary, method="function_calling")`
asks the provider to produce schema-shaped data, then validates it as a
Pydantic object. `topic` and `explanation` must be non-empty, and `key_points`
must contain one to five strings. This experiment is a separate model call,
so its schema tool is not mixed into the conversation's arithmetic tool loop.

## Practice

1. Run a greeting and explain why there is no ToolMessage.
2. Run a multiplication and identify the tool call ID and matching result.
3. Run the follow-up and locate both HumanMessages in saved history.
4. Read the reducer test to see replacement versus append behavior.
5. Run `uv run pytest -q` to check thread isolation, invalid tool input,
   asynchronous execution, streaming, and repeated-call termination.

Implementation and successful tests provide the examples for Phase 2; your
understanding comes from running and explaining each experiment. Later phases
will replace this small arithmetic exercise with research tools and subgraphs.

## Verification on December 12, 2026

- `uv run pytest -q`: 12 passed using scripted model responses and real tools.
- Live NVIDIA runs: multiplication returned 391 via a ToolMessage; checkpoint
  continuation added 10 and returned 401 via a second ToolMessage.
- Live `ainvoke` and node-update streaming completed the same multiplication.
- Live structured output returned a validated `LearningSummary`.
- A direct conversation used no tools and remembered the name Bavly on the
  next turn in the same thread.
- Graph export and Python compilation completed successfully.

One earlier live follow-up returned a provider-generated `Invalid JSON input
for tool arithmetic` error as plain assistant text, without a usable tool call.
A repeat succeeded. The basic graph does not repair provider text errors, so
successful deterministic tests do not guarantee every live tool request will
succeed. Provider error recovery and broader quality evaluation remain later
reliability work.

The initial environment used Python 3.15 alpha and failed dependency imports.
The project environment was rebuilt with Python 3.12.13, which passed the
checks above. No Git commit or remote repository operation was performed.
