# Research prototype checklist

The checks below track implementation and practice examples. Learning items refer to material covered in the project. The existing GitHub course fork is separate from the local implementation. The first local commit contains the prototype.

## Verification notes

- Phase 2 has its own [walkthrough](phase2.md).
- Phases 3 to 7 follow the five notebooks linked from the README. Live runs covered an ambiguous comparison, a follow-up about Python lists and tuples, and a parallel web report on ice density. The guide and paragraph lookup tools were also called over stdio.
- The HTTP client retrieved the supervisor paragraph from the FastMCP server over Streamable HTTP. A live researcher also read the local guide over stdio and cited it.
- Phase 8 includes 20 cases. One live paired comparison of asyncio.gather and TaskGroup took 12.23 seconds and 7,548 tokens for single mode versus 24.70 seconds and 23,011 tokens for parallel mode. Paragraph citation coverage was 85.7% and 87.5%. The same model scored both at 1.0 for accuracy, support and completeness. This small self-evaluation cannot establish general quality. A LangSmith query returned successful hosted runs for the test period.
- Phase 9 includes SQLite history, SSE, Streamlit and Docker. The local video is output/playwright/research.webm. Generated files and secrets are excluded from Git.

## Phase 1: Environment & project setup
- [x] Create your own GitHub repository
- [x] Install Python 3.11+, uv and Node.js
- [x] Create and activate a virtual environment
- [x] Install LangChain, LangGraph and Pydantic
- [x] Configure LLM, Tavily and LangSmith API keys
- [x] Create .env, .env.example and .gitignore
- [x] Test a simple LLM invocation
- [x] Make your first Git commit

Acceptance criteria: A working Python environment and successful LLM response.

## Phase 2: Core concepts & experiments
- [x] Understand invoke, ainvoke and stream
- [x] Create a Pydantic structured output schema
- [x] Create and bind a custom tool to an LLM
- [x] Understand HumanMessage, AIMessage and ToolMessage
- [x] Create a basic StateGraph manually
- [x] Implement nodes and edges
- [x] Implement conditional routing
- [x] Experiment with state reducers and checkpointing
- [x] Visualize the graph

Acceptance criteria: A simple stateful agent that chooses whether to call a tool.

## Phase 3: Scoping agent
- [x] Study notebook 1: 1_scoping.ipynb
- [x] Define the scoping state schema
- [x] Design the ClarifyWithUser schema
- [x] Write the clarification system prompt
- [x] Implement the clarification node
- [x] Define the ResearchQuestion schema
- [x] Implement research brief generation
- [x] Implement conditional routing and conversation continuation
- [x] Test clear, ambiguous and multi-turn requests

Acceptance criteria: An agent that converts a user request into a structured research brief.

## Phase 4: Single research agent
- [x] Study notebook 2: 2_research_agent.ipynb
- [x] Implement the Tavily search tool
- [x] Normalize search results and preserve source URLs
- [x] Implement search result summarization
- [x] Create the researcher state schema
- [x] Write the researcher system prompt
- [x] Implement the LLM decision node
- [x] Implement the tool execution node
- [x] Build the iterative ReAct loop
- [x] Implement a reflection tool to identify research gaps
- [x] Add stopping conditions and maximum iterations
- [x] Implement research findings compression
- [x] Test research quality and source relevance

Acceptance criteria: An independent agent that searches, reflects and produces research findings.

## Phase 5: MCP integration
- [x] Study notebook 3: 3_research_agent_mcp.ipynb
- [x] Understand MCP host, client and server roles
- [x] Understand stdio and Streamable HTTP transports
- [x] Configure MultiServerMCPClient
- [x] Connect an existing filesystem MCP server
- [x] Discover available MCP tools
- [x] Execute MCP tools through the research agent
- [x] Implement asynchronous tool execution
- [x] Build your own basic FastMCP server
- [x] Expose a document or database lookup tool
- [x] Test invalid inputs and unavailable servers

Acceptance criteria: A researcher capable of using native tools and external MCP tools.

## Phase 6: Multi-agent supervisor
- [x] Study notebook 4: 4_research_supervisor.ipynb
- [x] Define supervisor state and output schemas
- [x] Create a ConductResearch delegation schema
- [x] Create a ResearchComplete control schema
- [x] Write the supervisor planning prompt
- [x] Implement research topic decomposition
- [x] Implement researcher subgraphs
- [x] Implement parallel execution using asyncio.gather
- [x] Isolate each researcher's context
- [x] Aggregate findings into supervisor state
- [x] Implement gap analysis and follow-up delegation
- [x] Limit concurrency and research iterations
- [x] Test independent and overlapping research topics

Acceptance criteria: A supervisor coordinating multiple parallel research agents.

## Phase 7: Complete deep research system
- [x] Study notebook 5: 5_full_agent.ipynb
- [x] Define the overall application state
- [x] Integrate the scoping subgraph
- [x] Integrate the supervisor subgraph
- [x] Preserve research evidence across subgraphs
- [x] Write the final report generation prompt
- [x] Implement report generation with citations
- [x] Implement thread-based conversation persistence
- [x] Test the complete workflow from query to report
- [x] Export reports as Markdown

Acceptance criteria: A functional end-to-end deep research application.

## Phase 8: Evaluation & reliability
- [x] Enable LangSmith tracing
- [x] Create a dataset of at least 20 research questions
- [x] Evaluate factual accuracy
- [x] Evaluate citation correctness and coverage
- [x] Evaluate research completeness
- [x] Measure token consumption and execution latency
- [x] Implement timeouts and retry policies
- [x] Handle partial researcher failures
- [x] Add structured logging
- [x] Test prompt injection and restrict sensitive tool access
- [x] Compare single-agent and multi-agent performance

Acceptance criteria: A measurable and more reliable research system.

## Phase 9: API, UI & deployment
- [x] Expose the workflow through FastAPI
- [x] Define request and response models
- [x] Implement asynchronous research jobs
- [x] Stream progress and agent status
- [x] Build a simple Streamlit interface
- [x] Display final reports and sources
- [x] Add research history
- [x] Create Dockerfile and dependency configuration
- [x] Document architecture and setup in README
- [x] Record an end-to-end demonstration

Acceptance criteria: A deployable research-agent prototype.
