from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from src.research import ClarifyWithUser, ResearchQuestion


class Scope(TypedDict, total=False):
    conversation: list
    question: str
    brief: str


def scoping(run, library=False):
    context = (
        "The local project guide is selected and available. Never ask which guide. "
        if library
        else ""
    )

    async def clarify(state):
        run.emit("Checking the question")
        turns = state["conversation"]
        if library:
            from src.config import PROJECT_ROOT

            guide = PROJECT_ROOT / "mcp_servers/library/guide.txt"
            if guide.is_file():
                turns = [
                    {"available_guide": guide.read_text(encoding="utf8")[:3000]},
                    *turns,
                ]
        result = await run.ask(
            ClarifyWithUser,
            context
            + "If you can give even a general explanation set need_clarification=false and question=''. Ask only when the subject is unknown. Resolve follow-ups from history.",
            turns,
        )
        return {
            "question": result.question.strip() if result.need_clarification else ""
        }

    async def brief(state):
        result = await run.ask(
            ResearchQuestion,
            "Turn the latest request into one standalone research brief. Retain explicit constraints and avoid inventing requirements.",
            state["conversation"],
        )
        return result.model_dump()

    g = StateGraph(Scope)
    g.add_node("clarify", clarify)
    g.add_node("brief", brief)
    g.add_edge(START, "clarify")
    g.add_conditional_edges("clarify", lambda s: END if s["question"] else "brief")
    g.add_edge("brief", END)
    return g.compile()
