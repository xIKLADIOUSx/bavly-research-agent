"""Phase 2: a manually assembled model -> tool -> model graph."""

from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from src.prompts import CORE_SYSTEM_PROMPT
from src.state import AgentState
from src.tools.arithmetic import arithmetic


def build_graph(model, *, checkpointer=None):
    """Bind the tool and compile an isolated conversation graph.

    Reuse this graph and a thread_id to continue a conversation. The default
    in-memory checkpointer lasts only for this Python process.
    """
    bound_model = model.bind_tools([arithmetic])

    def assistant(state: AgentState):
        messages = [SystemMessage(content=CORE_SYSTEM_PROMPT), *state["messages"]]
        return {"messages": [bound_model.invoke(messages)]}

    async def async_assistant(state: AgentState):
        messages = [SystemMessage(content=CORE_SYSTEM_PROMPT), *state["messages"]]
        return {"messages": [await bound_model.ainvoke(messages)]}

    builder = StateGraph(AgentState)
    builder.add_node("assistant", RunnableLambda(assistant, afunc=async_assistant))
    builder.add_node("tools", ToolNode([arithmetic], handle_tool_errors=True))
    builder.add_edge(START, "assistant")
    builder.add_conditional_edges(
        "assistant", tools_condition, {"tools": "tools", END: END}
    )
    builder.add_edge("tools", "assistant")
    return builder.compile(
        checkpointer=checkpointer if checkpointer is not None else InMemorySaver()
    )
